# Pact Broker Webhooks — GitHub Actions Integration

> Researched and validated: 2026-04-15
> Environment: YourCompany GitHub Enterprise (github.yourcompany.com) + pact-broker.yourcompany.com
> See also: `ci.md` for CI configuration per service (workflows, PACT_URL support, can-i-deploy status)

---

## Overview

When a consumer publishes a changed pact, the pact-broker can trigger a webhook to run the provider's CI pipeline. This allows the `can-i-deploy` step on the consumer side to wait for a real verification result (via `--retry-while-unknown`) instead of failing immediately.

```text
Consumer CI
  └─ publish pact → pact-broker
       ├─ triggers webhook → Provider GHA (workflow_dispatch)
       │       └─ provider runs verification → publishes results to broker
       └─ can-i-deploy --retry-while-unknown (waits up to N seconds)
                └─ reads verification result → passes or fails
```

---

## How the Broker Fires a Webhook

When the Pact Broker detects a `contract_content_changed` event, it:

1. Identifies all webhooks configured for that consumer-provider pair
2. Substitutes `${pactbroker.*}` template variables in the request body with real values from the event context
3. Sends the resulting HTTP POST to GitHub

### Variable substitution

The key variable is `${pactbroker.pactUrl}`. It resolves to the immutable URL of the exact pact version that changed — not a "latest" pointer, but a permanent URL tied to that specific content hash.

**Before substitution (webhook configuration stored in the broker):**

```json
{
  "ref": "master",
  "inputs": {
    "PACT_URL": "${pactbroker.pactUrl}",
    "PROVIDER_VERSION": "${pactbroker.providerVersionNumber}"
  }
}
```

**After substitution (actual HTTP request the broker sends to GitHub):**

```text
POST https://github.yourcompany.com/api/v3/repos/sox-inscope/tpis/actions/workflows/ci.yml/dispatches
Content-Type: application/json
Authorization: Bearer ghp_...

{
  "ref": "master",
  "inputs": {
    "PACT_URL": "http://pact-broker.yourcompany.com/pacts/provider/third-party-inventory-service/consumer/breakage-reduction-service/pact-version/a3f9c1d2e5b8...",
    "PROVIDER_VERSION": "356bdec3c243400391f1692397103a39c07b135e"
  }
}
```

**GitHub response: `204 No Content` (empty body).** This is expected. The `workflow_dispatch` endpoint only confirms the trigger was accepted. It does not return the workflow run ID or any details about the run created.

### Targeted vs. full verification

Passing `PACT_URL` enables targeted verification on the provider side: the provider fetches and verifies only that one changed pact, not all pacts in the broker.

Without `PACT_URL`, the provider has no way to know which pact changed. It either runs a full verification of all pacts (slower, triggered on every consumer change regardless of origin) or fails silently if the script requires a URL to proceed.

Both TPIS (`ci.yml`) and VIS (`contract_tests.yml` in PR #2182) support targeted verification. See the [Webhook Map](#webhook-map--consumer-provider-trigger-ci) for current PACT_URL coverage per webhook.

---

## GitHub Actions Trigger Methods

Two methods exist to trigger a GitHub Actions workflow via API. Only **workflow_dispatch** is recommended at your company.

### workflow_dispatch (recommended)

- **Endpoint**: `POST /repos/{owner}/{repo}/actions/workflows/{workflow-file}/dispatches`
- **Body**: `{"ref": "main", "inputs": {"PACT_URL": "...", ...}}`
- **Workflow requirement**: `on: workflow_dispatch` with named `inputs`
- **PAT scope required**: `workflow` (or `repo` which includes `workflow`)

### repository_dispatch (not recommended — avoid)

- **Endpoint**: `POST /repos/{owner}/{repo}/dispatches`
- **Body**: `{"event_type": "...", "client_payload": {...}}`
- **Workflow requirement**: `on: repository_dispatch` with matching `types`
- **PAT scope required**: `repo`

> **Warning**: Do not mix these two. Using a `workflow_dispatch` URL with a `repository_dispatch` body causes HTTP 422 — this is a known bug in the BRS webhooks (see Current Webhook Status below).

---

## Pact Broker Webhook Configuration

### Correct format (workflow_dispatch)

```json
{
  "description": "Trigger {provider} CI when {consumer} pact changes",
  "consumer": { "name": "{consumer-pacticipant-name}" },
  "provider": { "name": "{provider-pacticipant-name}" },
  "events": [
    { "name": "contract_content_changed" }
  ],
  "request": {
    "method": "POST",
    "url": "https://github.yourcompany.com/api/v3/repos/{org}/{repo}/actions/workflows/{workflow-filename}/dispatches",
    "headers": {
      "content-type": "application/json",
      "authorization": "Bearer {PAT}"
    },
    "body": {
      "ref": "{default-branch}",
      "inputs": {
        "PACT_URL": "${pactbroker.pactUrl}",
        "PROVIDER_VERSION": "${pactbroker.providerVersionNumber}"
      }
    }
  }
}
```

### Available pact-broker template variables

| Variable | Description |
|----------|-------------|
| `${pactbroker.pactUrl}` | Full URL of the specific pact version to verify |
| `${pactbroker.consumerName}` | Consumer pacticipant name |
| `${pactbroker.providerName}` | Provider pacticipant name |
| `${pactbroker.consumerVersionNumber}` | Consumer version (usually git sha) |
| `${pactbroker.providerVersionNumber}` | Provider version (latest deployed sha) |
| `${pactbroker.consumerVersionBranch}` | Consumer branch |
| `${pactbroker.providerVersionBranch}` | Provider branch |

### Webhook events

| Event | When it fires |
|-------|---------------|
| `contract_content_changed` | Pact content is different from the previous version |
| `contract_published` | Any pact publish, regardless of content change |
| `provider_verification_published` | After a provider publishes verification results |

> For triggering provider CI, use `contract_content_changed` to avoid unnecessary runs.

---

## PAT Requirements

The PAT used in the webhook `authorization` header must:

1. Belong to a user (or service account) with **Write access** to the provider repo
2. Have the **`workflow` scope** (triggers `workflow_dispatch`) — or `repo` scope which includes it
3. Be valid (not expired)

### Secrets storage (YourCompany)

The repo `QA/pact-broker-secrets` on `github.yourcompany.com` is the designated store for Pact Broker credentials. As of 2026-04-15, it contains only:

| Secret | Purpose |
|--------|---------|
| `PACT_BROKER_DATABASE_PASSWORD` | PostgreSQL connection |
| `PACT_BROKER_BASIC_AUTH_USERNAME` | HTTP basic auth to access the broker |
| `PACT_BROKER_BASIC_AUTH_PASSWORD` | HTTP basic auth to access the broker |

**Webhook PATs are not stored there.** This is a gap: the PATs configured in the broker's webhook `authorization` headers have no entry in `pact-broker-secrets`, no 1Password entry, and no documented owner. QAT-484 tracks the fix.

### PAT inventory (YourCompany)

> Validated 2026-04-15: both 1Password entries tested against GHE API — both expired (401).
> Webhooks DjSyI, XqmqAfAR, _xum9HvmH use valid tokens NOT documented in any known vault entry.

| Webhook | PAT owner | Token in webhook | 1Password entry | Notes |
|---------|-----------|-----------------|-----------------|-------|
| all→VIS (DjSyI) | unknown | ✅ valid (returns 204) | not found in any vault | Token not tracked anywhere |
| BRS→TPIS (XqmqAfAR) | unknown | ✅ valid (returns 204 — fixed 2026-04-15) | not found in any vault | Token not tracked anywhere |
| BRS→VIS (_xum9HvmH) | unknown | ✅ valid (returns 204 — fixed 2026-04-15) | not found in any vault | Token not tracked anywhere |
| GAPI→TPIS (Ha8UTK7) | "Pact Broker token (sox-inscope)" | ✅ valid (fixed 2026-04-25, expires 2027-01-20) | "Pact Broker token (sox-inscope)" in B2B/Backend QA Squad — ✅ VALID (expires 2027-01-20) | Fixed 2026-04-25 via PUT. /execute returns 204. |
| GAPI→orders (7h_eP6B) | c-pgoncalves | ✅ valid (PAT from "Pact Broker token (sox-inscope)", expires 2027-01-20) | "Pact Broker token (sox-inscope)" in B2B/Backend QA Squad | Created 2026-04-25. Returns 404 on /execute because pact-verify.yml not on master yet (PR #2628 pending). |
| gha-playground (_mhkYvAC) | c-pgoncalves | ✅ valid (returns 204) | Employee/Personal access token - Github.yourcompanydev | Valid until 2027-03-06 |

**1Password entries in B2B/Backend QA Squad vault:**

| Entry | Tested | Result |
|-------|--------|--------|
| Pact Broker token (sox-inscope) | 2026-04-25 vs `sox-inscope/orders` + `sox-inscope/tpis` | ✅ 200 — valid until 2027-01-20 (updated by Jacek Maciag ~Jan 2026) |
| Pact Broker token (redemption) | 2026-04-15 vs `sox-inscope/tpis` actions endpoint | ❌ 401 — expired (not retested) |

> **Action required (QAT-484):** Three webhooks use valid but completely undocumented tokens.
> Owner unknown — Pact Broker API redacts the authorization header. When those tokens expire,
> the webhooks will break silently with no way to identify or renew them.
> A dedicated machine user with documented credentials is the only sustainable fix.

> To create a PAT for a new webhook: navigate to Settings > Developer Settings > Personal Access Tokens on github.yourcompany.com. Required scopes: `workflow` + `repo`.

---

## Workflow File Requirements (Provider Side)

The provider repository must have a workflow that accepts `workflow_dispatch`:

```yaml
name: Contract Tests (Provider Verification)

on:
  workflow_dispatch:
    inputs:
      PACT_URL:
        description: "URL of the specific pact to verify (provided by pact-broker webhook)"
        required: false
        type: string
      PROVIDER_VERSION:
        description: "Provider version number for result publishing"
        required: false
        type: string
  push:
    branches: [master, main]
  pull_request:

jobs:
  contract-tests:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - name: Run provider verification
        env:
          PACT_URL: ${{ inputs.PACT_URL }}
          PROVIDER_VERSION: ${{ inputs.PROVIDER_VERSION || github.sha }}
          PACT_BROKER_BASE_URL: ${{ vars.PACT_BROKER_BASE_URL }}
          PACT_BROKER_USERNAME: ${{ secrets.PACT_BROKER_USERNAME }}
          PACT_BROKER_PASSWORD: ${{ secrets.PACT_BROKER_PASSWORD }}
        run: |
          # run provider verification here
          # publish results back to pact-broker
```

---

## Webhook Map — Consumer, Provider, Trigger, CI

> Validated 2026-04-25. All data from `/webhooks/{uuid}` API + provider workflow files.

| UUID | Scope | Consumer | Provider | Trigger event | CI repo | CI file | PACT_URL sent |
|------|-------|----------|----------|---------------|---------|---------|---------------|
| `Ha8UTK7` | 1:1 | gapi-api-lazlo | third-party-inventory-service | `contract_content_changed` | sox-inscope/tpis | `ci.yml` | ✅ yes |
| `DjSyI` | N:1 (all consumers) | (any) | voucher-inventory-service | `contract_content_changed` | sox-inscope/voucher-inventory-service | `contract_tests.yml` | ⏳ after #2182 merges |
| `XqmqAfAR` | 1:1 | breakage-reduction-service | third-party-inventory-service | `contract_content_changed` | sox-inscope/tpis | `ci.yml` | ✅ yes |
| `_xum9HvmH` | 1:1 | breakage-reduction-service | voucher-inventory-service | `contract_content_changed` | sox-inscope/voucher-inventory-service | `contract_tests.yml` | ⏳ after #2182 merges |
| `7h_eP6B` | 1:1 | gapi-api-lazlo | orders | `contract_content_changed` | sox-inscope/orders | `pact-verify.yml` | ✅ yes |
| `_mhkYvAC` | TEST | (test) | (test) | `contract_content_changed` | QA/gha-playground | `pact-webhook-test.yml` | ✅ yes | ⛔ DISABLED 2026-04-24 — was auto-firing for all pacts, masking integration gaps (pitfalls.md) |

**Missing webhook:** GAPI→VIS has no dedicated 1:1 webhook. Covered generically by `DjSyI` (N:1).

---

## Webhook Pattern Analysis: 1:1 vs N:1

### Current state

We currently use a **hybrid** pattern: three 1:1 webhooks and one N:1 (all consumers → VIS via `DjSyI`). This is inconsistent and creates problems.

### Why the hybrid happened

`DjSyI` was created first as a generic webhook before GAPI→VIS was a dedicated integration. When BRS→VIS was added later, a dedicated webhook was created (`_xum9HvmH`) but the generic `DjSyI` was kept. The result: VIS receives two webhook triggers for any BRS pact change (one from `_xum9HvmH`, one from `DjSyI`).

### N:1 (one webhook per provider)

**How it works:** one webhook covers all consumers for a given provider. Any consumer pact change triggers provider CI.

**Pros:**
- Fewer webhooks to maintain
- Simpler initial setup

**Cons:**
- Cannot target a specific pact via `PACT_URL` reliably (which consumer changed? the broker does not filter)
- Provider CI runs full verification suite for every consumer change — slower, noisier
- No consumer scoping in the webhook body: PACT_URL would only point to one pact but the run re-verifies all
- Harder to audit (which consumer triggered which run?)
- BRS and GAPI changes both fire the same `DjSyI` webhook — provider cannot distinguish origin

### 1:1 (one webhook per consumer-provider pair)

**How it works:** each webhook is scoped to a specific consumer + provider pair.

**Pros:**
- `PACT_URL` works precisely: the broker injects the URL of the exact changed pact
- Provider verifies only the changed pact (faster, targeted)
- Auditable: webhook description says exactly which pair it covers
- Isolated failure: a broken PAT on GAPI→TPIS does not affect BRS→TPIS
- Cleaner machine user PAT scoping when QAT-484 is done

**Cons:**
- More webhooks (4 instead of 2 for the current scope)
- Each needs a PAT with write access to the provider repo

### Recommendation: 1:1 per pair

The providers already support targeted verification:
- TPIS: `PactVerificationConfig.java` reads `PACT_URL` → sets `pact.filter.pacturl`
- VIS: `fetch_contracts.sh` reads `PACT_URL` → downloads single pact

With 4 integrations (GAPI→TPIS, GAPI→VIS, BRS→TPIS, BRS→VIS), we need 4 webhooks. Three already exist. The missing one is **GAPI→VIS** (currently covered generically by `DjSyI`).

### Target state (Nirvana)

| Pair | Dedicated webhook | Status |
|------|------------------|--------|
| GAPI→TPIS | `Ha8UTK7` | ✅ Fixed 2026-04-25 — token updated via PUT using "Pact Broker token (sox-inscope)" from 1P; returns 204 |
| GAPI→VIS | to be created | ❌ missing |
| GAPI→orders | `7h_eP6B` | ⚠️ created 2026-04-25; returns 404 until PR #2628 merges (`pact-verify.yml` not on master yet) |
| BRS→TPIS | `XqmqAfAR` | ✅ working |
| BRS→VIS | `_xum9HvmH` | ✅ working |

After reaching target state, `DjSyI` (N:1) should be **retired or repurposed** as a fallback/catch-all only. It should not coexist as the primary webhook for any pair that has a dedicated 1:1 webhook.

### Migration plan

1. **Now — blocked by QAT-484:** Fix Ha8UTK7 PAT (machine user)
2. **After PR #2182 merges:** PATCH `_xum9HvmH` and `DjSyI` to send `pact_url` (lowercase, matches VIS input name)
3. **After QAT-484 + #2182:** Create dedicated GAPI→VIS webhook (1:1) with machine user PAT
4. **After GAPI→VIS created:** Retire `DjSyI` or repurpose as fallback (disable consumer scope filter, leave disabled)

---

## Current Webhook Status (as of 2026-04-15)

> Validated via `/execute` endpoint. All 5 webhooks inspected for body format, workflow target, and HTTP response.
> XqmqAfAR and _xum9HvmH fixed via PUT on 2026-04-15.

| UUID | Consumer | Provider | Workflow triggered | HTTP | Notes |
|------|----------|----------|--------------------|------|-------|
| `Ha8UTK7o4LBPazp_EX22gQ` | GAPI | TPIS | `ci.yml` | ✅ 204 | Fixed 2026-04-25: token updated via PUT using "Pact Broker token (sox-inscope)" from 1P |
| `DjSyI-dYX1VeV28Z_-5FaQ` | (all) | VIS | `contract_tests.yml` | ✅ 204 | Sends `provider_version` (correct for VIS workflow). Missing `pact_url` — pending PR #2182 merge |
| `XqmqAfAR26fXQcbYTdUT_g` | BRS | TPIS | `ci.yml` | ✅ 204 | Fixed 2026-04-15: URL (`contract_tests.yml` → `ci.yml`) + body (`repository_dispatch` → `workflow_dispatch`) |
| `_xum9HvmH4n4d-HqAnIyCg` | BRS | VIS | `contract_tests.yml` | ✅ 204 | Fixed 2026-04-15: body (`repository_dispatch` → `workflow_dispatch`) |
| `_mhkYvACOI6JaGQEc_xZtQ` | (test) | (test) | `pact-webhook-test.yml` | ⛔ DISABLED | DISABLED 2026-04-24 — was auto-firing globally, masking integration gaps. Re-enable only for manual testing via /execute. |

### Why 401 does not block GAPI pipelines today

`can-i-deploy` for GAPI→TPIS is currently non-blocking (`continue-on-error: true` or equivalent).
When the webhook fails, TPIS CI never runs, the verification result stays `unknown`, and `can-i-deploy`
passes anyway. This will break as soon as Phase 6 (hard gate) is enabled — the 401 must be fixed before then.

### Coverage gaps (as of 2026-04-25)

| Integration | Dedicated webhook | Effective coverage |
|-------------|-------------------|--------------------|
| GAPI→TPIS | ✅ `Ha8UTK7` | ✅ fixed 2026-04-25 (204) |
| GAPI→VIS | ❌ none | ⚠️ covered by generic `DjSyI` — no `pact_url` until #2182 merges |
| GAPI→orders | ✅ `7h_eP6B` | ⚠️ created 2026-04-25; returns 404 until PR #2628 merges (`pact-verify.yml` not on master yet) |
| BRS→TPIS | ✅ `XqmqAfAR` | ✅ fixed 2026-04-15 |
| BRS→VIS | ✅ `_xum9HvmH` + `DjSyI` | ✅ `_xum9HvmH` fixed 2026-04-15; `DjSyI` generic (no `pact_url` until #2182 merges) |

### Root cause analysis (2026-04-15)

> Validated by inspecting actual webhook bodies via `/webhooks/{uuid}` API and checking
> provider workflow files in GHE. Previous analysis had incorrect root causes for XqmqAfAR and DjSyI.

| Webhook | HTTP | Root cause |
|---------|------|------------|
| Ha8UTK7 (GAPI→TPIS) | 401 | PAT expired. Body and URL are correct. |
| XqmqAfAR (BRS→TPIS) | 422 | Two bugs: (1) URL points to `contract_tests.yml` which does not exist in TPIS — only `ci.yml` exists; (2) body uses `repository_dispatch` format |
| _xum9HvmH (BRS→VIS) | 422 | Body uses `repository_dispatch` format. URL is correct (`contract_tests.yml` exists in VIS). Input key mismatch: VIS expects `provider_version`, body sends `sha` inside `client_payload`. |
| DjSyI (all→VIS) | 204 | Sends `provider_version` which VIS workflow accepts. But missing `PACT_URL` — VIS `contract_tests.yml` has no `PACT_URL` input, so targeted verification is impossible until the workflow is updated. |

### Fixes required

**Fix 1 — GAPI→TPIS (`Ha8UTK7`): renew PAT (blocked by QAT-484)**

Body and URL are correct. Only the `authorization` header is expired. The 1Password entry
"Pact Broker token (sox-inscope)" in `B2B/Backend QA Squad` is also expired. Owner unknown.

Resolution path: QAT-484 creates a machine user. Once that user has Write access to
`sox-inscope/tpis`, generate a PAT with `workflow` scope and PATCH the header:

```bash
PACT_USER=$(op read "op://vgqmyqubm2vck2s44uqi5xadny/Pact Broker - Write Auth/username" --account yourcompany.1password.com)
PACT_PASS=$(op read "op://vgqmyqubm2vck2s44uqi5xadny/Pact Broker - Write Auth/password" --account yourcompany.1password.com)
NEW_PAT="github_pat_..."  # new PAT from machine user

curl -s -u "$PACT_USER:$PACT_PASS" \
  -X PUT -H "Content-Type: application/json" \
  "http://pact-broker.yourcompany.com/webhooks/Ha8UTK7o4LBPazp_EX22gQ" \
  -d "{
    \"description\": \"Trigger third-party-inventory-service CI when gapi-api-lazlo pact changes\",
    \"consumer\": { \"name\": \"gapi-api-lazlo\" },
    \"provider\": { \"name\": \"third-party-inventory-service\" },
    \"enabled\": true,
    \"events\": [{ \"name\": \"contract_content_changed\" }],
    \"request\": {
      \"method\": \"POST\",
      \"url\": \"https://github.yourcompany.com/api/v3/repos/sox-inscope/tpis/actions/workflows/ci.yml/dispatches\",
      \"headers\": {
        \"content-type\": \"application/json\",
        \"authorization\": \"Bearer $NEW_PAT\"
      },
      \"body\": {
        \"ref\": \"master\",
        \"inputs\": {
          \"PACT_URL\": \"\${pactbroker.pactUrl}\",
          \"PROVIDER_VERSION\": \"\${pactbroker.providerVersionNumber}\"
        }
      }
    }
  }"
```

Note: Pact Broker returns 405 for PATCH — always use PUT with the full webhook body.

Test after: `curl -s -u "$PACT_USER:$PACT_PASS" -X POST "http://pact-broker.yourcompany.com/webhooks/Ha8UTK7o4LBPazp_EX22gQ/execute" | python3 -m json.tool`
Expected: `"status": 204`

---

**~~Fix 2 — BRS→TPIS (`XqmqAfAR`): fix workflow file + body format~~ — ✅ Done 2026-04-15**

Applied via PUT: URL changed from `contract_tests.yml` to `ci.yml` (file did not exist in TPIS); body changed from `repository_dispatch` to `workflow_dispatch` format. Verified: `/execute` returns 204.

Note: Pact Broker returns 405 for PATCH — use PUT with the full webhook body for any update.

---

**~~Fix 3 — BRS→VIS (`_xum9HvmH`): fix body format~~ — ✅ Done 2026-04-15**

Applied via PUT: body changed from `repository_dispatch` to `workflow_dispatch` format with `provider_version` (lowercase, as VIS workflow expects). Verified: `/execute` returns 204.

---

**Fix 4 — DjSyI webhook: send `pact_url` (after PR #2182 merges)**

The VIS `contract_tests.yml` workflow already supports `pact_url` (lowercase) input in branch
`QAT-74/feat-gapi-provider-state-handlers` (PR #2182). No code change needed in VIS.

After PR #2182 merges to master, apply via PUT (Pact Broker returns 405 for PATCH):

```bash
PACT_USER=$(op read "op://vgqmyqubm2vck2s44uqi5xadny/Pact Broker - Write Auth/username" --account yourcompany.1password.com)
PACT_PASS=$(op read "op://vgqmyqubm2vck2s44uqi5xadny/Pact Broker - Write Auth/password" --account yourcompany.1password.com)

curl -s -o /dev/null -w "%{http_code}" -u "$PACT_USER:$PACT_PASS" \
  -X PUT -H "Content-Type: application/json" \
  "http://pact-broker.yourcompany.com/webhooks/DjSyI-dYX1VeV28Z_-5FaQ" \
  -d '{
    "description": "Trigger voucher-inventory-service CI",
    "provider": { "name": "voucher-inventory-service" },
    "enabled": true,
    "events": [{ "name": "contract_content_changed" }],
    "request": {
      "method": "POST",
      "url": "https://github.yourcompany.com/api/v3/repos/sox-inscope/voucher-inventory-service/actions/workflows/contract_tests.yml/dispatches",
      "headers": {
        "content-type": "application/json",
        "accept": "application/vnd.github.everest-preview+json",
        "authorization": "**********"
      },
      "body": {
        "ref": "master",
        "inputs": {
          "provider_version": "${pactbroker.providerVersionNumber}",
          "pact_url": "${pactbroker.pactUrl}"
        }
      }
    }
  }'
```

Expected: `200`. Then verify: `curl -s -u "$PACT_USER:$PACT_PASS" -X POST "http://pact-broker.yourcompany.com/webhooks/DjSyI-dYX1VeV28Z_-5FaQ/execute" | python3 -m json.tool`

Note: input name is `pact_url` (lowercase) — matches the VIS workflow definition. The `authorization: "**********"` sentinel preserves the existing token. No consumer field: DjSyI covers all consumers (N:1 scope).

Also apply the same change to `_xum9HvmH` (BRS→VIS dedicated webhook):

```bash
curl -s -o /dev/null -w "%{http_code}" -u "$PACT_USER:$PACT_PASS" \
  -X PUT -H "Content-Type: application/json" \
  "http://pact-broker.yourcompany.com/webhooks/_xum9HvmH4n4d-HqAnIyCg" \
  -d '{
    "description": "Trigger voucher-inventory-service CI",
    "consumer": { "name": "breakage-reduction-service" },
    "provider": { "name": "voucher-inventory-service" },
    "enabled": true,
    "events": [{ "name": "contract_content_changed" }],
    "request": {
      "method": "POST",
      "url": "https://github.yourcompany.com/api/v3/repos/sox-inscope/voucher-inventory-service/actions/workflows/contract_tests.yml/dispatches",
      "headers": {
        "content-type": "application/json",
        "accept": "application/vnd.github.everest-preview+json",
        "authorization": "**********"
      },
      "body": {
        "ref": "master",
        "inputs": {
          "provider_version": "${pactbroker.providerVersionNumber}",
          "pact_url": "${pactbroker.pactUrl}"
        }
      }
    }
  }'
```

Expected: `200`. Then verify: `curl -s -u "$PACT_USER:$PACT_PASS" -X POST "http://pact-broker.yourcompany.com/webhooks/_xum9HvmH4n4d-HqAnIyCg/execute" | python3 -m json.tool`

**Fix 5 (optional) — create dedicated GAPI→VIS webhook**

After Fix 4, `DjSyI` covers GAPI→VIS generically. A dedicated webhook scoped to
`gapi-api-lazlo` → `voucher-inventory-service` would be more explicit and auditable.

---

**~~Fix 6 — create GAPI→orders webhook (QAT-525)~~ — ✅ Done 2026-04-25**

Webhook created: UUID `7h_eP6ByIV3JTYFVR4BJIQ`. PAT used: "Pact Broker token (sox-inscope)" from 1Password (valid until 2027-01-20).

`/execute` test result: GHA returned 404 (Not Found) — expected, because `pact-verify.yml` does not exist on master yet (PR #2628 still open). Auth passed (no 401/403). Once PR #2628 merges, the webhook will fire and trigger provider verification automatically on the next GAPI pact change.

**Note:** the broker whitelist requires `github.yourcompany.com` as the host. The URL `api.github.yourcompany.com` is NOT whitelisted. Always use `https://github.yourcompany.com/api/v3/repos/...` for GHE webhook URLs. See pitfalls.md ("GHE API URL format in webhook configuration").

Test after: `curl -s -u "$PACT_USER:$PACT_PASS" -X POST "http://pact-broker.yourcompany.com/webhooks/<UUID>/execute" | python3 -m json.tool`
Expected: `"status": 204`

---

## Simulating the Pact Broker Manually

The pact-broker webhook is just an HTTP POST to the GitHub API. You can reproduce it exactly with curl — the only thing the broker does before firing is substitute the `${pactbroker.*}` template variables.

```bash
GH_TOKEN=$(op read "op://Employee/Personal access token - Github.yourcompanydev/Secrets/GITHUB_PERSONAL_ACCESS_TOKEN" \
  --account yourcompany.1password.com)

curl -X POST \
  -H "Authorization: Bearer $GH_TOKEN" \
  -H "Content-Type: application/json" \
  "https://github.yourcompany.com/api/v3/repos/{org}/{repo}/actions/workflows/{workflow}.yml/dispatches" \
  -d '{
    "ref": "main",
    "inputs": {
      "PACT_URL": "http://pact-broker.yourcompany.com/pacts/provider/third-party-inventory-service/consumer/gapi-api-lazlo/latest",
      "PROVIDER_VERSION": "abc123deadbeef",
      "triggered_by": "manual-simulating-pact-broker"
    }
  }'
```

Expected response: **HTTP 204** (empty body). Any other code is an error.

### Template variable substitution

Before firing, the broker replaces these placeholders in the webhook body:

| Template variable | Example value substituted |
|---|---|
| `${pactbroker.pactUrl}` | `http://pact-broker.../pacts/provider/tpis/consumer/gapi-api-lazlo/pact-version/15ddd5...` |
| `${pactbroker.providerVersionNumber}` | `356bdec3c243400391f1692397103a39c07b135e` |
| `${pactbroker.consumerName}` | `gapi-api-lazlo` |
| `${pactbroker.consumerVersionNumber}` | `b8d08f73d...` |
| `${pactbroker.consumerVersionBranch}` | `master` |
| `${pactbroker.providerVersionBranch}` | `master` |

### Confirm the run was created

```bash
curl -s -H "Authorization: Bearer $GH_TOKEN" \
  "https://github.yourcompany.com/api/v3/repos/{org}/{repo}/actions/runs?per_page=3" | \
  python3 -c "
import sys, json
for r in json.load(sys.stdin)['workflow_runs']:
    print(r['run_number'], r['event'], r['status'], r['html_url'])
"
```

---

## Testing a Webhook

### Via pact-broker API (execute endpoint)

```bash
PACT_USER=$(op read "op://vgqmyqubm2vck2s44uqi5xadny/Pact Broker - Write Auth/username" --account yourcompany.1password.com)
PACT_PASS=$(op read "op://vgqmyqubm2vck2s44uqi5xadny/Pact Broker - Write Auth/password" --account yourcompany.1password.com)

curl -s -u "$PACT_USER:$PACT_PASS" -X POST \
  "http://pact-broker.yourcompany.com/webhooks/{uuid}/execute" | python3 -m json.tool
```

Look for `"success": true` and `"status": 204` in the response. The full request/response and logs are included.

### Via GitHub API (direct trigger)

```bash
GH_TOKEN=$(op read "op://Employee/Personal access token - Github.yourcompanydev/Secrets/GITHUB_PERSONAL_ACCESS_TOKEN" --account yourcompany.1password.com)

curl -s -o /dev/null -w "%{http_code}" \
  -X POST \
  -H "Authorization: token $GH_TOKEN" \
  -H "Content-Type: application/json" \
  "https://github.yourcompany.com/api/v3/repos/{org}/{repo}/actions/workflows/{workflow-file}/dispatches" \
  -d '{"ref": "main", "inputs": {"PACT_URL": "test-url", "PROVIDER_VERSION": "test-sha"}}'
```

Expected: `204`.

---

## QA/gha-playground — Sandbox Repository

Sandbox repository for the QA team to test GitHub Actions, webhook triggers, and CI experiments.

- **URL**: https://github.yourcompany.com/QA/gha-playground
- **Purpose**: Any QA team member can test GHA ideas without touching production repos
- **Workflow**: `.github/workflows/pact-webhook-test.yml` — accepts `workflow_dispatch` with `PACT_URL` and `PROVIDER_VERSION` inputs
- **Runner**: `ubuntu-latest` (YourCompany self-hosted — required for all GHA workflows in GHE)
- **PAT for webhook**: c-pgoncalves PAT (saved in 1Password "Employee/Personal access token - Github.yourcompanydev") — valid until 2027-03-06
- **Test webhook on broker**: `_mhkYvACOI6JaGQEc_xZtQ` (global — not scoped to any consumer/provider pair)

---

## Runner Label (YourCompany Standard)

All GHA workflows in GHE must use:

```yaml
runs-on: ubuntu-latest
```

Never use `ubuntu-latest` — it will queue indefinitely. Confirmed across all YourCompany repos (BRS, TPIS, GAPI, VIS, claude-hub).

---

## Step-by-Step: Add a Webhook for a New Provider

1. **Verify provider repo has `workflow_dispatch` workflow** with `PACT_URL` and `PROVIDER_VERSION` inputs.

2. **Get a valid PAT** with `workflow` scope and Write access to the provider repo. Store in 1Password.

3. **Create webhook on pact-broker**:

```bash
PACT_USER=$(op read "op://vgqmyqubm2vck2s44uqi5xadny/Pact Broker - Write Auth/username" --account yourcompany.1password.com)
PACT_PASS=$(op read "op://vgqmyqubm2vck2s44uqi5xadny/Pact Broker - Write Auth/password" --account yourcompany.1password.com)
GH_TOKEN="ghp_..."   # PAT with workflow scope

curl -s -u "$PACT_USER:$PACT_PASS" \
  -X POST -H "Content-Type: application/json" \
  "http://pact-broker.yourcompany.com/webhooks" \
  -d "{
    \"description\": \"Trigger {provider} CI when {consumer} pact changes\",
    \"consumer\": { \"name\": \"{consumer-name}\" },
    \"provider\": { \"name\": \"{provider-name}\" },
    \"events\": [{ \"name\": \"contract_content_changed\" }],
    \"request\": {
      \"method\": \"POST\",
      \"url\": \"https://github.yourcompany.com/api/v3/repos/{org}/{repo}/actions/workflows/{workflow}.yml/dispatches\",
      \"headers\": {
        \"content-type\": \"application/json\",
        \"authorization\": \"Bearer \$GH_TOKEN\"
      },
      \"body\": {
        \"ref\": \"master\",
        \"inputs\": {
          \"PACT_URL\": \"\\\${pactbroker.pactUrl}\",
          \"PROVIDER_VERSION\": \"\\\${pactbroker.providerVersionNumber}\"
        }
      }
    }
  }"
```

4. **Test the webhook**:

```bash
curl -s -u "$PACT_USER:$PACT_PASS" -X POST \
  "http://pact-broker.yourcompany.com/webhooks/{uuid}/execute" | python3 -m json.tool
```

5. **Confirm GHA run was created**:

```bash
GH_TOKEN="..."
curl -s -H "Authorization: token $GH_TOKEN" \
  "https://github.yourcompany.com/api/v3/repos/{org}/{repo}/actions/runs?per_page=3" | \
  python3 -c "import sys,json; [print(r['html_url'], r['status']) for r in json.load(sys.stdin)['workflow_runs']]"
```
