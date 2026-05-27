# Kibana — Pact Broker Log Queries

**Dashboard**: `https://stable-kibana-unified.us-central1.logging.stable.gcp.yourcompanydev.com/app/dashboards#/view/pact-broker-operational`

**Index**: `us-*:filebeat-pact-broker--*`

**Log level**: `:debug` (set permanently via `PACT_BROKER_LOG_LEVEL=debug` in staging-us-central1.yml as of 2026-04-23). SQL logging remains silent (`sql_log_level=none` default since v2.99+).

**Access**: Anonymous session — no credentials required.

## Operational Dashboard

The **Pact Broker - Operational** dashboard (ID: `pact-broker-operational`) provides 19 panels across 6 sections. Open it from the Kibana Dashboards list or via the URL above.

| Section | Panels | Key fields used |
|---------|--------|----------------|
| Health Bar | Errors (24h), Warnings (24h), Restarts (7d), Verif Passed, Verif Failed, Needs Verification | `level`, `message`, `payload.success` |
| Contract Flow | Publications, Verifications pass/fail, Changed Contracts | `message`, `payload.success` |
| Service Activity | Top Consumers, Top Providers, Publications by Branch | `payload.consumer_name`, `payload.provider_name`, `payload.branch` |
| Webhooks + CID | Webhook Triggers by Event, Can-i-Deploy Calls, WIP Verifications | `payload.triggered_webhooks.event_name`, `payload.wip` |
| Incidents | Errors over time, Failed Verifications table, Recent Errors table | `level`, `payload.success` |

Dashboard auto-refreshes every 5 minutes and defaults to the last 7 days.

## Available Fields (confirmed from index mapping)

| Field | Type | Source event |
|-------|------|-------------|
| `@timestamp` | date | All events |
| `level` | keyword | All events (`debug`, `info`, `warn`, `error`) |
| `message` | text | All events — use `match_phrase` only, no terms agg |
| `name` | keyword | All events (Ruby service class, e.g. `PactBroker::Contracts::Service`) |
| `payload.pacticipant_name` | keyword | `Publishing contracts` — consumer name |
| `payload.provider_names` | keyword | `Publishing contracts` — array of target providers |
| `payload.branch` | keyword | `Publishing contracts` — publishing branch |
| `payload.consumer_name` | keyword | `Creating new pact publication` — consumer per pair |
| `payload.provider_name` | keyword | `Creating new pact publication` — provider per pair |
| `payload.pact_version_sha` | keyword | `Creating new pact publication` |
| `payload.consumer_version_number` | keyword | `Creating new pact publication` |
| `payload.success` | boolean | `Creating verification` — true=passed, false=failed |
| `payload.wip` | boolean | `Creating verification` — true=WIP pact |
| `payload.providerApplicationVersion` | keyword | `Creating verification` |
| `payload.triggered_webhooks.event_name` | keyword | `Triggered webhooks` |
| `payload.triggered_webhooks.webhook_uuid` | keyword | `Triggered webhooks` |
| `payload.triggered_webhooks.webhook_description` | keyword | `Triggered webhooks` |

**Important**: `message` is a `text` field with no `.keyword` sub-field. Never use it as a terms aggregation target. Use `match_phrase` queries as filters only.

## What the broker logs at each level

### `:info` events (always present)

| Event | Message pattern | Payload fields |
|-------|----------------|---------------|
| Pact published | `Publishing contracts` | `pacticipant_name`, `provider_names`, `branch` |
| Pact publication record | `Creating new pact publication` | `consumer_name`, `provider_name`, `pact_version_sha` |
| Verification recorded | `Creating verification <N> for pact_version_sha=...` | `success`, `wip`, `providerApplicationVersion` |
| Webhook triggered | `Triggered webhooks for <event_name>` | `triggered_webhooks.*` |
| Webhook executing | `Executing webhook for consumer= provider= uuid=...` | |
| Webhook scheduled | `Scheduling job for webhook with uuid ...` | |
| Matrix queried (can-i-deploy) | `Querying matrix` | |
| Broker restarted | `Connected to database pact_broker_stg` | |

### `:debug` additions (active in staging)

| Event | Message pattern | Use |
|-------|----------------|-----|
| Webhook context | `Webhook context {"event_name":"...","consumer_version_branch":"..."}` | Shows which branch triggered the webhook |
| Webhook response | `Webhook <uuid> response headers={...}` | Full response headers including OAuth scopes |
| No webhook for event | `No enabled webhooks found for event <event_name>` | Events fired internally with no webhook configured |
| Data migrations | `Running data migration <name>` | Visible on broker restart |

**Known events with no webhook configured (staging)**:
- `provider_verification_succeeded`
- `provider_verification_failed`
- `provider_verification_published`
- `contract_requiring_verification_published`

**`contract_content_changed`** fires when pact content changes. A webhook IS configured for this event — look for `Triggered webhooks for contract_content_changed` to detect changed contracts.

**Not logged at any level**: record-deployment calls, can-i-deploy pass/fail result, consumer semver versions (only SHA available).

**Timestamp anomaly**: webhook debug response events show `@timestamp: 2027-*` (future date). This is a Fluentd parsing issue for that specific message pattern. Use the `timestamp` field for accurate time on those events.

## Session setup

Run once per shell before any query below:

```bash
KIBANA="https://stable-kibana-unified.us-central1.logging.stable.gcp.yourcompanydev.com"

curl -sk -c ~/.pact-kibana-session \
  "$KIBANA/internal/security/login" \
  -H "kbn-xsrf: true" -H "Content-Type: application/json" \
  -d '{"providerType":"anonymous","providerName":"anonymous1","currentURL":"/app/dashboards"}' > /dev/null

SEARCH="$KIBANA/api/console/proxy?path=%2Fus-*%3Afilebeat-pact-broker--%2A%2F_search&method=POST"
```

## Queries

### Errors and warnings

```bash
curl -sk -b ~/.pact-kibana-session "$SEARCH" \
  -H "kbn-xsrf: true" -H "Content-Type: application/json" \
  -d '{"size":20,"sort":[{"@timestamp":"desc"}],"query":{"bool":{"filter":[
    {"range":{"@timestamp":{"gte":"now-1h"}}},
    {"terms":{"level":["error","warn"]}}
  ]}},"_source":["@timestamp","level","message"]}' \
  | python3 -c "
import sys,json; d=json.load(sys.stdin)
print(f'Errors/warnings last 1h: {d[\"hits\"][\"total\"][\"value\"]}')
for h in d['hits']['hits']:
    s=h['_source']; print(f'  [{s[\"@timestamp\"][:19]}] [{s[\"level\"]}] {s[\"message\"][:120]}')
"
```

### Pact publish activity (with consumer and provider names)

```bash
curl -sk -b ~/.pact-kibana-session "$SEARCH" \
  -H "kbn-xsrf: true" -H "Content-Type: application/json" \
  -d '{"size":10,"sort":[{"@timestamp":"desc"}],"query":{"bool":{"filter":[
    {"range":{"@timestamp":{"gte":"now-24h"}}},
    {"match_phrase":{"message":"Publishing contracts"}}
  ]}},"_source":["@timestamp","payload.pacticipant_name","payload.provider_names","payload.branch"]}' \
  | python3 -c "
import sys,json; d=json.load(sys.stdin)
print(f'Publish events last 24h: {d[\"hits\"][\"total\"][\"value\"]}')
for h in d['hits']['hits']:
    s=h['_source']; p=s.get('payload',{})
    print(f'  [{s[\"@timestamp\"][:19]}] consumer={p.get(\"pacticipant_name\",\"?\")} providers={p.get(\"provider_names\",[])} branch={p.get(\"branch\",\"?\")}')
"
```

### Verification recordings (with pass/fail)

```bash
curl -sk -b ~/.pact-kibana-session "$SEARCH" \
  -H "kbn-xsrf: true" -H "Content-Type: application/json" \
  -d '{"size":10,"sort":[{"@timestamp":"desc"}],"query":{"bool":{"filter":[
    {"range":{"@timestamp":{"gte":"now-24h"}}},
    {"match_phrase":{"message":"Creating verification"}}
  ]}},"_source":["@timestamp","message","payload.success","payload.wip","payload.providerApplicationVersion"]}' \
  | python3 -c "
import sys,json; d=json.load(sys.stdin)
print(f'Verifications last 24h: {d[\"hits\"][\"total\"][\"value\"]}')
for h in d['hits']['hits']:
    s=h['_source']; p=s.get('payload',{})
    status='PASS' if p.get('success') else 'FAIL'
    wip=' [WIP]' if p.get('wip') else ''
    print(f'  [{s[\"@timestamp\"][:19]}] {status}{wip} {s[\"message\"]}')
"
```

### Failed verifications only

```bash
curl -sk -b ~/.pact-kibana-session "$SEARCH" \
  -H "kbn-xsrf: true" -H "Content-Type: application/json" \
  -d '{"size":10,"sort":[{"@timestamp":"desc"}],"query":{"bool":{"filter":[
    {"range":{"@timestamp":{"gte":"now-7d"}}},
    {"match_phrase":{"message":"Creating verification"}},
    {"term":{"payload.success":false}}
  ]}},"_source":["@timestamp","message","payload.pact_version_sha","payload.providerApplicationVersion","payload.wip"]}' \
  | python3 -c "
import sys,json; d=json.load(sys.stdin)
print(f'Failed verifications last 7d: {d[\"hits\"][\"total\"][\"value\"]}')
for h in d['hits']['hits']:
    s=h['_source']; p=s.get('payload',{})
    print(f'  [{s[\"@timestamp\"][:19]}] {s[\"message\"]}')
    print(f'    pact_sha={p.get(\"pact_version_sha\",\"?\")[:12]} provider_ver={p.get(\"providerApplicationVersion\",\"?\")[:12]} wip={p.get(\"wip\")}')
"
```

### Changed contracts (content_changed webhook)

```bash
curl -sk -b ~/.pact-kibana-session "$SEARCH" \
  -H "kbn-xsrf: true" -H "Content-Type: application/json" \
  -d '{"size":10,"sort":[{"@timestamp":"desc"}],"query":{"bool":{"filter":[
    {"range":{"@timestamp":{"gte":"now-7d"}}},
    {"match_phrase":{"message":"Triggered webhooks for contract_content_changed"}}
  ]}},"_source":["@timestamp","message"]}' \
  | python3 -c "
import sys,json; d=json.load(sys.stdin)
print(f'Changed contracts last 7d: {d[\"hits\"][\"total\"][\"value\"]}')
for h in d['hits']['hits']:
    s=h['_source']; print(f'  [{s[\"@timestamp\"][:19]}] {s[\"message\"]}')
"
```

### Webhook activity (by event type)

```bash
curl -sk -b ~/.pact-kibana-session "$SEARCH" \
  -H "kbn-xsrf: true" -H "Content-Type: application/json" \
  -d '{"size":10,"sort":[{"@timestamp":"desc"}],"query":{"bool":{"filter":[
    {"range":{"@timestamp":{"gte":"now-24h"}}},
    {"match_phrase":{"message":"Triggered webhooks"}}
  ]}},"_source":["@timestamp","message","payload.triggered_webhooks"]}' \
  | python3 -c "
import sys,json; d=json.load(sys.stdin)
print(f'Webhook triggers last 24h: {d[\"hits\"][\"total\"][\"value\"]}')
for h in d['hits']['hits']:
    s=h['_source']
    wh=s.get('payload',{}).get('triggered_webhooks',[])
    events=[w.get('event_name','?') for w in (wh if isinstance(wh,list) else [wh])]
    print(f'  [{s[\"@timestamp\"][:19]}] {s[\"message\"]} events={events}')
"
```

### Broker restart events

```bash
curl -sk -b ~/.pact-kibana-session "$SEARCH" \
  -H "kbn-xsrf: true" -H "Content-Type: application/json" \
  -d '{"size":10,"sort":[{"@timestamp":"desc"}],"query":{"bool":{"filter":[
    {"range":{"@timestamp":{"gte":"now-7d"}}},
    {"match_phrase":{"message":"Connected to database"}}
  ]}},"_source":["@timestamp","message"]}' \
  | python3 -c "
import sys,json; d=json.load(sys.stdin)
print(f'Broker restarts last 7d: {d[\"hits\"][\"total\"][\"value\"]}')
for h in d['hits']['hits']:
    s=h['_source']; print(f'  [{s[\"@timestamp\"][:19]}] {s[\"message\"]}')
"
```

### Can-i-deploy activity (matrix queries)

```bash
curl -sk -b ~/.pact-kibana-session "$SEARCH" \
  -H "kbn-xsrf: true" -H "Content-Type: application/json" \
  -d '{"size":10,"sort":[{"@timestamp":"desc"}],"query":{"bool":{"filter":[
    {"range":{"@timestamp":{"gte":"now-1h"}}},
    {"match_phrase":{"message":"Querying matrix"}}
  ]}},"_source":["@timestamp","message"]}' \
  | python3 -c "
import sys,json; d=json.load(sys.stdin)
print(f'Matrix queries (can-i-deploy) last 1h: {d[\"hits\"][\"total\"][\"value\"]}')
for h in d['hits']['hits']:
    s=h['_source']; print(f'  [{s[\"@timestamp\"][:19]}] {s[\"message\"]}')
"
```

## Log level configuration

Log level is permanently set to `:debug` in staging (as of 2026-04-23). SQL logging is off by default (`sql_log_level=none`, v2.99+ default). Total debug event volume is low (~100-200 events/day at current adoption).

**`PACT_BROKER_HTTP_DEBUG_LOGGING_ENABLED`** (not currently set): logs full HTTP request/response including `Authorization` headers. Use only temporarily for incident investigation. Requires `PACT_BROKER_LOG_LEVEL=debug`. Security risk: PATs and Basic Auth credentials appear in plaintext in Kibana.

To enable temporarily:

1. Add `PACT_BROKER_HTTP_DEBUG_LOGGING_ENABLED: "true"` to `.meta/deployment/cloud/components/app/staging-us-central1.yml`
2. Commit, push, deploy via Deploybot
3. Investigate
4. Remove the env var and redeploy
