---
name: infra
description: This skill should be used when the user needs to maintain or troubleshoot the pact-broker infrastructure at your company — "rotate pact broker secret", "restart the broker", "broker is down", "update webhook whitelist", "scale the broker", "pact-broker deployment", "broker config change", "pact-broker infra", "update broker version", "broker database", "broker secrets", "broker not responding", "pact broker 401", "broker pod", "broker helm", "broker kubernetes", "broker deploybot". Also use for incident response, database operations, and any hands-on pact-broker infrastructure task. NOT for contract testing questions or Pact Broker operations (use /pact:pact), per-service setup audits (use /pact:review), or company-wide health reports (use /pact:health-report).
allowed-tools: Read,Bash
user-invocable: true
argument-hint: <infrastructure task, e.g. rotate-secret, restart, update-whitelist, check-status>
---

# Pact Broker Infrastructure

Hands-on infrastructure maintenance for Your company's pact-broker deployment.
Covers operations, secrets management, deployment, incident response, and configuration changes.

**Pact Broker**: `http://pact-broker.yourcompany.com` (HTTPS not supported; `http://` is correct)
**GHE repo**: `github.yourcompany.com/QA/pact-broker`

## When to Use

✅ Rotating pact-broker secrets (PAT, broker write token, webhook credentials)
✅ Responding to broker incidents (down, 401, 500, pod restarts)
✅ Deploying or configuring the broker (Helm values, env vars, webhook whitelist)
✅ Performing database operations on the broker's backing store
✅ Diagnosing broker-level issues via Kibana logs

❌ NOT for contract testing Q&A or day-to-day broker operations (publish, can-i-deploy) — use `/pact:pact`
❌ NOT for per-service setup audits — use `/pact:review`
❌ NOT for company-wide health reports — use `/pact:health-report`
❌ NOT for planning a new contract testing integration — use `/pact:plan`

---

## Estimation Guide

Quick reference for effort planning when contract testing work reaches infra. Estimates assume VPN
connected and `op` CLI accessible.

### Operations by type

| Operation | QA tribe effort | Prerequisites |
|---|---|---|
| Health check + diagnose | 15 min | VPN |
| Create or update webhook | 30 min | PAT with `repo` scope; GHE host on whitelist |
| Webhook PAT rotation | 30–60 min | New PAT generated; `pact-broker-secrets` write access |
| Register new environment in broker | 15 min | Broker CLI; write credentials |
| Record-deployment setup (first time per service) | 1–2 h | Environment registered; CI runner confirmed; `on_deploy.yml` pattern |
| Broker secret rotation (write token) | 30–60 min | `pact-broker-secrets` access; Deploybot deploy slot |
| Broker restart (Deploybot) | 15 min | Deploybot access |
| Broker restart (kubectl) | 15 min | Cluster kubeconfig for `pact-broker-gcp-staging-us-central1` |
| Configuration change (env var) | 30 min | `staging-us-central1.yml` write access; Deploybot deploy |
| Broker version upgrade | 2–4 h | 7-step procedure in this skill; includes repo2docs refresh |
| P1 incident response | 30–90 min | Depends on root cause; always read logs before acting |
| Kibana log investigation | 15–30 min per query | VPN; dashboard accessible anonymously |

### Nirvana phases that require infra action

| Nirvana step | Infra requirement | Effort |
|---|---|---|
| Step 5 (webhook) | Create webhook in broker; add GHE host to `PACT_BROKER_WEBHOOK_HOST_WHITELIST` if new | 30 min |
| Step 7 (record-deployment) | Register environments if not already present; names come from `deploy.config_key` in Deploybot payload (e.g., `staging-us-central1`, `production-us-central1`) | 15 min |
| Step 8 (deployedOrReleased selector) | No broker config required; selector is consumer-side CI only | 0 |
| Phase 6 (can-i-deploy hard gate) | No infra change; gate is promoted in CI workflow only | 0 |
| Webhook PAT expiry (blocks any step) | Rotate PAT in `pact-broker-secrets`; redeploy; verify webhook fires | 30–60 min |

---

## Philosophy

Verify before acting. Infrastructure operations are mostly irreversible within the deploy window:
a rotated secret cannot be un-rotated without another full rotation cycle. Before every operation,
check current state first (Confluence page, live heartbeat, kubectl logs) and confirm the intended
outcome. When in doubt, prefer the least invasive action: restart before rotate, rotate before
redeploy, redeploy before schema change.

When something looks broken, read the logs before touching anything. The error message almost
always identifies whether the root cause is credentials, connectivity, or application startup.

## Evolution Timeline

### Pact JVM 3.x to 4.x: auth property rename

`pact.broker.username` / `pact.broker.password` were the auth properties in Pact JVM 3.x.
In 4.x they were replaced by `pactbroker.auth.username` / `pactbroker.auth.password`.
The 3.x names are silently ignored in 4.x: no warning, no error, auth simply does not happen.
LLMs trained on older docs still suggest the 3.x names. Always use `pactbroker.auth.*` for JVM 4.x.

### Pre-Pact Broker v2.x: webhook host whitelist absent

`PACT_BROKER_WEBHOOK_HOST_WHITELIST` was introduced in Pact Broker v2.x. Brokers before that
accepted webhook deliveries to any host. Infrastructure docs written before v2.x do not mention
the whitelist — its absence does not mean it is not required. Always check the upstream reference
(`knowledge/pact-broker-upstream/`) when working with webhook configuration on an upgraded broker.

### Watch For

- Any reference to `pact.broker.*` property names: correct to `pactbroker.auth.*`
- Infrastructure docs that predate v2.x and omit whitelist config: verify against upstream reference

## Knowledge Sources

Use sources in this priority order — the embedded files reflect repo state at last sync;
Confluence has more current operational state:

1. **Confluence QAT** (most current): fetch the Pact Broker Infrastructure page before answering
   any operational question. Page ID `82222252147`:
   ```
   getConfluencePage(pageId="82222252147")
   ```
   For broader searches: `searchConfluenceUsingCql("space = QAT AND text ~ \"<topic>\"")`

2. **Embedded knowledge files** (`knowledge/pact-broker-infra/`): Your company's current configuration
   and operational runbook. Use for what is currently deployed.

3. **Upstream reference** (`knowledge/pact-broker-upstream/`): full catalog of available env vars,
   features, and defaults at the pinned version (v2.117.1). Use when asking "can I configure X?",
   "what are the possible values for Y?", or planning a version upgrade. Complements `pact-broker-infra/`
   which only documents what your company currently uses.

4. **`grpn` plugin** — for your company platform context not covered by the above:

   | Question type | Use |
   |---------------|-----|
   | Cluster topology, GCP project, networking | `grpn:query search pact-broker` |
   | Deploybot usage for broker deployment | `grpn:query doc deploybot NOTIFICATIONS_SETUP_GUIDE` |
   | Dependencies on other YourCompany infra services | `grpn:query relationships pact-broker` |

   **If the `grpn` plugin is not installed**: ask the user for the repo path or service details directly. Do not fabricate platform-specific answers. Recommend installing: `/plugin install grpn@qa-marketplace` (repository: https://github.yourcompany.com/ai-foundry/claude-marketplace).

> Note: the files below are populated via `/repo2docs` on the `QA/pact-broker` repo (see `SOURCES.md`). Read `knowledge/pact-broker-infra/README.md` to check if populated. If empty, state this clearly and direct the user to `SOURCES.md`.

| Question type | File to read |
|---------------|-------------|
| Deployment, scaling, replicas, Helm | `deployment.md` |
| Secrets rotation, env vars, config change | `configuration.md` |
| Service down, pod not ready, DB errors | `runbook.md` |
| Webhook delivery failures | `runbook.md` + `../yourcompany-context/webhooks.md` |
| Adding a new env var or feature flag | `../pact-broker-upstream/` (full feature reference) |
| API, endpoints, auth | `api-surface.md` |

If `knowledge/pact-broker-infra/` is empty (not yet populated), state this clearly and
direct the user to `SOURCES.md` for how to generate the docs via `/repo2docs`.

## Kibana Logs

**Dashboard**: `https://stable-kibana-unified.us-central1.logging.stable.gcp.yourcompanydev.com/app/dashboards#/view/pact-broker-operational`

Access is anonymous — no credentials required. Log level is `:debug` (set permanently via `PACT_BROKER_LOG_LEVEL` in staging as of 2026-04-23; SQL logging remains off). Index: `us-*:filebeat-pact-broker--*`.

For validated curl commands covering errors, publish activity, verification recordings, webhook triggers, restarts, can-i-deploy calls, and how to temporarily enable debug logging, read:

`knowledge/yourcompany-context/kibana.md`

## Common Operations

### Health check

```bash
curl -s http://pact-broker.yourcompany.com/diagnostic/status/heartbeat
# Expected: HTTP 200
```

Unhealthy responses: check pod logs, verify DB connectivity, confirm secrets are mounted.

### Restart broker

Via Deploybot:
1. Navigate to Deploybot — Pact Broker
2. Trigger a redeploy of the target environment

Via kubectl (requires cluster access):
```bash
kubectl rollout restart deployment/pact-broker -n pact-broker-staging \
  --context pact-broker-gcp-staging-us-central1
```

Verify recovery: `GET /diagnostic/status/heartbeat` returns 200.

### Rotate secrets

Secrets live in `github.yourcompany.com/QA/pact-broker-secrets` (Git submodule).

```bash
# 1. Update the secret in pact-broker-secrets repo
# 2. In the pact-broker repo:
git submodule update --remote .meta/deployment/cloud/secrets
git diff .meta/deployment/cloud/secrets
git add .meta/deployment/cloud/secrets && git commit -m "[QAT-XXX] Rotate <secret-name>"
# 3. Approve manual deployment at Deploybot
# 4. Update 1Password "Pact Broker" item with new value
```

Always update 1Password after rotating — it is the backup source of truth.

### Update webhook host whitelist

The `PACT_BROKER_WEBHOOK_HOST_WHITELIST` env var controls which hosts can receive webhooks.
Current value: `github.yourcompany.com github.com` (space-separated).

To add a host:
1. Update the value in `.meta/deployment/cloud/components/app/staging-us-central1.yml`
2. Commit and push
3. Trigger deployment via Deploybot

### Configuration changes

All non-secret configuration is in `.meta/deployment/cloud/components/app/staging-us-central1.yml`.
Changes require: edit → commit → push → Deploybot deploy.

To check available configuration options beyond what your company currently uses,
read `knowledge/pact-broker-upstream/` for the full upstream env var reference at v2.117.1.

### Broker version upgrade

1. Update the Docker image tag in the Helm values
2. Check `knowledge/pact-broker-upstream/` for any config changes required by the new version
3. Refresh `pact-broker-upstream` to the new version tag — see `SOURCES.md` for the exact update command and procedure
4. Update `PACT_BROKER_TAG` in `SOURCES.md`
5. Re-run `/repo2docs` on the deployment repo to refresh `pact-broker-infra`
6. Bump plugin minor version in `.claude-plugin/plugin.json`
7. **Review Evolution Timeline**: check if the upgrade introduced renamed env vars, deprecated options, or changed defaults. If so, add an entry to the Evolution Timeline section above — this is the only moment when that section needs updating.

## Troubleshooting

### Heartbeat returns non-200 / pod not ready

Cause: application cannot reach PostgreSQL, or Ruby application failed to start.

```bash
# Check pod logs
kubectl logs -n pact-broker-staging <pod-name> --context pact-broker-gcp-staging-us-central1

# Verify DB connectivity
# Check PACT_BROKER_DATABASE_HOST is reachable from the cluster
# Confirm secrets submodule is up-to-date
```

### Webhook delivery fails (401 Unauthorized)

Cause: PAT (Personal Access Token) used as webhook credential has expired.
Resolution: rotate the PAT stored in the webhook configuration.
See `knowledge/yourcompany-context/webhooks.md` for the full fix procedure per integration.

### Webhook delivery fails (422 Unprocessable Entity)

Cause: webhook payload body format mismatch — the workflow dispatch event expects a specific JSON structure.
See `knowledge/yourcompany-context/webhooks.md` for the correct payload format and fix steps.

### Pact publish returns 401

Cause: `PACT_BROKER_BASIC_AUTH_USERNAME` or `PACT_BROKER_BASIC_AUTH_PASSWORD` mismatch.
Resolution: verify credentials in `pact-broker-secrets` match what CI pipelines use. Redeploy after update.

### Database connection error on startup

Cause: incorrect `PACT_BROKER_DATABASE_HOST`, `DATABASE_NAME`, `DATABASE_USERNAME`, or `DATABASE_PASSWORD`.
Resolution: confirm the DB host is accessible from the cluster. Verify the secrets submodule is current.

## Variation Guidance

Outputs vary across three dimensions:

**Operation type**
- Secret rotation: follow the exact sequence (update secret repo, submodule update, commit, Deploybot, 1Password) — never skip 1Password update
- Config change: edit staging-us-central1.yml, commit, Deploybot deploy; confirm via heartbeat
- Version upgrade: follow the 7-step upgrade procedure; consult `pact-broker-upstream/` for breaking changes
- Incident response: read logs first, smallest intervention first (restart before rotate before redeploy)

**Known problem vs open diagnosis**
- Known problem (e.g. "401 on publish"): go directly to the relevant Troubleshooting section
- Open diagnosis (e.g. "broker seems slow"): start with heartbeat check, then pod logs, then DB connectivity

**Urgency**
- P1 incident: skip planning, go straight to the fastest recovery action; document after
- Planned maintenance: verify current state first (Confluence page, live heartbeat), then act

## Anti-Patterns

### Rotating a secret without updating 1Password

**Symptom**: Secret is rotated and deployed, but the next person to look it up finds an outdated value in 1Password.
**Problem**: 1Password is the backup source of truth. If it diverges from what is deployed, the next rotation or incident response will start from wrong credentials.
**Solution**: Always update the "Pact Broker" item in 1Password immediately after rotating any secret. Rotation is not complete until 1Password is updated.

### Treating a failing webhook as a P1 while `can-i-deploy` is non-blocking

**Symptom**: Webhooks fail (401 or 422), but CI pipelines stay green. The issue is not escalated.
**Problem**: When `can-i-deploy` runs with `continue-on-error: true`, unknown verification results pass silently. A broken webhook becomes invisible until the hard gate is enabled — at which point it blocks all deployments at once.
**Solution**: Treat webhook failures as P2 regardless of CI status. Check `knowledge/yourcompany-context/webhooks.md` for the fix procedure per integration. Fix before Phase 6 promotes `can-i-deploy` to a hard gate.

## Incident Response

| Severity | Impact | Response time |
|----------|--------|--------------|
| P1 | Broker down — contract publishing/verification blocked | Immediate |
| P2 | Webhooks failing — CI gates degraded | 30 min |
| P3 | UI unresponsive, non-critical read path degraded | Next business day |

For full incident response procedures, read `knowledge/pact-broker-infra/runbook.md`.

## Credentials

Credentials are in 1Password vault. Never export secrets as shell variables.

```bash
# Read credentials securely
op read "op://vgqmyqubm2vck2s44uqi5xadny/Pact Broker - Write Auth/username"
op read "op://vgqmyqubm2vck2s44uqi5xadny/Pact Broker - Write Auth/password"
```

If `op` is not available, retrieve credentials from 1Password web (`yourcompany.1password.com`, vault "B2B/Backend QA Squad", item "Pact Broker - Write Auth") or contact the QA team lead.

## Where This Fits

| Skill | When to use |
|-------|------------|
| **`/pact:pact`** | Any contract testing question or operation — Q&A, onboarding, publish, can-i-deploy, record deployment |
| **`/pact:review`** | Formal per-service setup audit — 10-dimension checklist, read-only, produces a report |
| **`/pact:health-report`** | Company-wide health report — all participants, Nirvana scores, trend history |
| **`/pact:infra`** (this skill) | Infrastructure maintenance — secrets, deployment, config, incidents |

## Reference Files

- `knowledge/pact-broker-infra/runbook.md` — full operational runbook
- `knowledge/pact-broker-infra/configuration.md` — Your company's env vars
- `knowledge/pact-broker-infra/deployment.md` — deployment infra details
- `knowledge/pact-broker-upstream/` — full upstream feature and config reference
- `knowledge/yourcompany-context/webhooks.md` — webhook status and fix guides
- `knowledge/yourcompany-context/kibana.md` — Kibana log queries (errors, publish, verification, webhooks, restarts, can-i-deploy activity)
