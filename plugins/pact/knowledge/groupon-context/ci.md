# Contract Testing — CI Configuration Reference

> Created: 2026-04-15. Updated: 2026-04-24 (added orders service — GAPI consumer pacts added in QAT-516; orders GHA verification workflow added in QAT-521/522).
> Source: direct inspection of workflow files and source code across all services.
> Branches inspected: master (all services) + QAT-74/feat-gapi-provider-state-handlers (VIS) + QAT-520/feat-orders-provider-pact-tests (orders)

---

## Overview

```
Consumer CI                                 Provider CI
─────────────────────────────────────────   ────────────────────────────────────────
GAPI  ci.yml                                TPIS  ci.yml
  └─ contract_tests_consumer.yml               └─ contract_tests.yml  [PR #2455]
       ├─ build + run pact tests                    ├─ make contract-test-build
       ├─ publish pacts to broker                   ├─ make contract-test-run
       └─ can-i-deploy (non-blocking ⚠️)            └─ publishes via publishResults
                                                    (continue-on-error ⚠️ QAT-378)
BRS   ci.yml                               VIS   ci.yml
  ├─ contract_tests.yml                       └─ contract_tests.yml
  │    ├─ run pact tests                           ├─ fetch_contracts.sh
  │    └─ publish pacts to broker                  ├─ docker compose run contract-test
  └─ contract_can_i_deploy.yml (BLOCKING ✅)       └─ publish_verification_results.sh
```

---

## Service Matrix

| Service | Role | Language | Workflow file(s) | Webhook receives | can-i-deploy | PACT_URL support |
|---------|------|----------|-----------------|-----------------|--------------|-----------------|
| GAPI (api-lazlo-sox) | Consumer | Java 11 | `contract_tests_consumer.yml` | No (consumer) | ⚠️ non-blocking | No |
| TPIS (third-party-inventory-service) | Provider | Java 21 | `ci.yml` (inline) | ✅ (`ci.yml` via `workflow_dispatch`) | No gate on provider | ✅ via `PactVerificationConfig.java` |
| VIS (voucher-inventory-service) | Provider | Ruby/Rails | `contract_tests.yml` | ✅ (after PR #2182 merges) | No gate on provider | ✅ via `fetch_contracts.sh` (PR #2182) |
| BRS (breakage-reduction-service) | Consumer | Node.js | `contract_tests.yml` + `contract_can_i_deploy.yml` | No (consumer) | ✅ blocking | No |
| orders | Provider | Ruby 2.4.6 / Rails 3.2 | `pact-verify.yml` (PR #2628) | ⏳ (webhook pending — B4) | No gate on provider | ✅ via `inputs.pact_url` (PR #2628) |

---

## GitHub Repository Requirements

Any repo that runs contract tests via GitHub Actions **and** receives PRs from forks must have the following setting enabled:

**Repository Settings > Actions > General > Fork pull request workflows**
Check: **"Send secrets and variables to workflows from fork pull requests"**

### Why this is required

Contract test workflows authenticate against the Pact Broker using `PACT_BROKER_USERNAME` and `PACT_BROKER_PASSWORD` (repository secrets). GitHub does not pass secrets to fork PR workflows by default. Without this setting, every fork PR fails immediately with:

```
IllegalArgumentException: Invalid pact authentication specified. Either username or token must be set.
```

This is a misleading failure: it looks like a broker connectivity or auth problem, but the root cause is a missing repo setting.

### Why it is safe to enable

All forks in our GHE are internal. Access to the GitHub Enterprise instance requires VPN and SSO authentication, so there is no risk of an external contributor exfiltrating secrets via a fork PR.

### Status per repo

| Repo | Setting enabled |
|------|----------------|
| sox-inscope/tpis | Pending (QAT-488: requested from Vaibhav Arora) |
| sox-inscope/api-lazlo-sox | To verify when fork PRs are used |
| sox-inscope/voucher-inventory-service | To verify when fork PRs are used |
| sox-inscope/breakage-reduction-service | To verify when fork PRs are used |

---

## 1. GAPI — api-lazlo-sox (Consumer)

### Workflow structure

```
ci.yml
  on: push/master, pull_request_target, merge_group
  jobs:
    contract-tests  →  uses: contract_tests_consumer.yml
                         with: sha: ${{ github.event.pull_request.head.sha || github.sha }}
```

### contract_tests_consumer.yml

**Triggers:**
```yaml
on:
  workflow_call:
    inputs:
      sha: { type: string, required: false }
  workflow_dispatch:
```

**Steps:**
1. Checkout at `inputs.sha || github.sha`
2. `make contract-test-build-image` — builds Docker image from `service-clients/Dockerfile.contract-test`
3. `make contract-test-inventory` — runs `mvn clean test -Pcontract-test` (generates pacts in `/pacts`)
4. `make contract-test-orders` — runs `mvn clean test -Pcontract-test` for orders-client (added QAT-516)
5. Pull `pactfoundation/pact-cli` image
6. Publish pacts using `pact-cli publish --auto-detect-version-properties --tag ${GITHUB_REF_NAME}`

Note: `--tag ${GITHUB_REF_NAME}` was added in QAT-517 alongside `--auto-detect-version-properties`.
`--auto-detect-version-properties` sets `--branch` (for pact 2.x selectors); `--tag` is needed additionally
for pact 1.x providers (like orders) that use `consumer_version_tags` instead of `consumer_version_selectors`.

**can-i-deploy:**
- Job: `can-i-deploy-to-production` (depends on `contract-tests-consumer`)
- `continue-on-error: true` — non-blocking
- Environments: `production-eu-west-1`, `production-us-central1`
- `--retry-while-unknown 30 --retry-interval 10`
- On failure: posts a warning to GitHub step summary (does not block merge)

**Env vars:**
- `PACT_BROKER_BASE_URL: http://pact-broker.yourcompany.com/`

**Pact test files:**
- `service-clients/inventory-client/src/contractTest/java/com/yourcompany/api/lazlo/client/inventory/contract/`
  - `InventoryProductsConsumerPactTest.java`, `InventoryReservationsConsumerPactTest.java`
  - `InventoryUnitsConsumerPactTest.java`, `InventoryUnitUpdateConsumerPactTest.java`
  - `ThirdPartyInventoryProductsConsumerPactTest.java`, `ThirdPartyInventoryReservationsConsumerPactTest.java`
  - `ThirdPartyInventoryUnitsConsumerPactTest.java`, `ThirdPartyInventoryUnitUpdateConsumerPactTest.java`
- `service-clients/orders-client/src/contractTest/java/com/yourcompany/api/lazlo/client/orders/contract/`
  - `OrdersConsumerPactTest.java` (QAT-516) — 5 interactions: createOrder (POST), listOrders (GET /tps), updateOrder gift, listGifts, completeHostedPayment

**Pacticipant name:** `gapi-api-lazlo`

**Pact file:** `pacts/gapi-api-lazlo-orders.json` — generated locally; published to broker by CI; not committed to git

**record-deployment:** `on_deploy.yml` — triggered by Deploybot (`workflow_dispatch`)

**Gaps:**
- can-i-deploy is non-blocking; becomes a hard gate in Phase 6 (QAT-378)
- No `PACT_URL` input (consumer side — not needed for publishing, only for targeted replay)

---

## 2. TPIS — third-party-inventory-service (Provider)

### Workflow structure

```
ci.yml
  on: push/master, pull_request, merge_group, workflow_call, workflow_dispatch
  inputs (workflow_dispatch):
    PROVIDER_VERSION: string (optional)
    PACT_URL: string (optional)   ← webhook input
  jobs:
    contract_tests  (inline, no separate file)
      continue-on-error: true    ← NON-BLOCKING
```

**Note:** TPIS has no dedicated `contract_tests.yml`. Provider verification runs inline in `ci.yml`.

### ci.yml (contract test steps)

**Triggers:**
```yaml
on:
  push:
    branches: [ master ]
  pull_request:
  merge_group:
  workflow_call:
  workflow_dispatch:
    inputs:
      PROVIDER_VERSION: { type: string, required: false }
      PACT_URL: { type: string, required: false }
```

**Steps:**
1. Checkout
2. Install make, set up Docker Compose
3. `make contract-test-build` — builds `Dockerfile.contract-tests`
4. `make contract-test-run` (`continue-on-error: true`) — runs `docker compose run contract-tests`
   - Env: `PACT_BROKER_BASE_URL`, `PACT_BROKER_USERNAME`, `PACT_BROKER_PASSWORD`, `PROVIDER_VERSION`, `CI=true`
   - **`PACT_URL` is passed via docker-compose env** (see docker-compose.yml)

**Docker image command (`.ci/Dockerfile.contract-tests`):**
```bash
mvn -pl tpis -am -Pcontract-tests -Dcontract.tests=true -Ddvc.skip=true \
    -Drevision=${REVISION} -Dpact.verifier.publishResults=${CI:-false} \
    -DskipITs=true clean test
```

**`docker-compose.yml` — contract-tests service:**
```yaml
environment:
  - PACT_BROKER_BASE_URL
  - PACT_BROKER_USERNAME
  - PACT_BROKER_PASSWORD
  - CI
  - PROVIDER_VERSION
  - GIT_COMMIT
  - GIT_BRANCH
  - PACT_URL     # passed through for webhook-triggered runs
```

**PACT_URL support — PactVerificationConfig.java:**
```java
final String pactUrl = System.getenv("PACT_URL");
if (isNotBlank(pactUrl)) {
    setIfAbsent("pact.filter.pacturl", pactUrl);
}
```

This limits verification to the single pact URL when provided (webhook-triggered targeted verification).

**Pending/WIP pacts:**
```java
setIfAbsent("pactbroker.enablePending", "true");
setIfAbsent("pactbroker.includeWipPactsSince", defaultWipSince()); // 1 month ago
```

**Consumer version selectors:**
```java
final String defaultSelectors = "[{\"mainBranch\":true},{\"matchingBranch\":true},{\"deployedOrReleased\":true}]";
```

**Provider test files:**
- `tpis/src/test/java/com/yourcompany/spaceman/tpis/contracts/`
  - `GapiReservationProviderPactIT.java` — verifies pacts from `gapi-api-lazlo`
  - `BrsProviderPactIT.java` — verifies pacts from `breakage-reduction-service`
  - `PactVerificationConfig.java` — shared runtime configuration

**Pacticipant name:** `third-party-inventory-service`

**record-deployment:** `on_deploy.yml` — triggered by Deploybot (`workflow_dispatch`)

**Gaps:**
- `continue-on-error: true` on contract test step — provider verification is non-blocking
- No dedicated `contract_tests.yml` — harder to invoke provider verification in isolation without running the full CI
- `workflow_call` exposes no inputs — external callers cannot pass `PACT_URL` via `workflow_call`; must use `workflow_dispatch`

---

## 3. VIS — voucher-inventory-service (Provider)

### Workflow structure

```
ci.yml
  on: push/master, pull_request_target, merge_group
  jobs:
    contract_tests  →  uses: contract_tests.yml
                         secrets: inherit
```

### contract_tests.yml

> Two versions below: **master** (current production) and **QAT-74 branch** (PR #2182, pending merge).

**Triggers (master):**
```yaml
on:
  workflow_call:   # no inputs
  workflow_dispatch:
    inputs:
      provider_version: { type: string, required: true }
```

**Triggers (QAT-74 branch — PR #2182):**
```yaml
on:
  workflow_call:
    inputs:
      provider_version: { type: string, required: false }
      pact_url: { type: string, required: false }   # NEW
  workflow_dispatch:
    inputs:
      provider_version: { type: string, required: true }
      pact_url: { type: string, required: false }   # NEW
```

**Env vars (QAT-74):**
```yaml
env:
  PROVIDER_NAME: voucher-inventory-service
  PROVIDER_VERSION: ${{ inputs.provider_version || github.sha }}
  PACT_BROKER_BASE_URL: http://pact-broker.yourcompany.com
  PACT_PROVIDER_VERSION_BRANCH: ${{ github.head_ref || github.ref_name }}  # NEW
  PACT_URL: ${{ inputs.pact_url }}                                          # NEW
```

**Steps:**
1. Docker Compose setup
2. Install jq
3. Checkout
4. `script/pact/fetch_contracts.sh`
5. `docker compose up -d redis db`
6. `docker compose run --rm -e PACT_PROVIDER_VERSION_BRANCH contract-test`
7. `script/pact/publish_verification_results.sh` (always runs)
8. `docker compose down -v`

**PACT_URL support — fetch_contracts.sh:**
```bash
if [ -n "$PACT_URL" ]; then
  # Webhook-triggered: fetch single pact
  PACT_CONTENT=$(curl -s "${PACT_URL}")
  CONSUMER_NAME=$(echo "$PACT_CONTENT" | jq -r '.consumer.name')
  FILENAME="${CONSUMER_NAME}-${PROVIDER_NAME_FROM_PACT}.json"
  echo "$PACT_CONTENT" > "${PACTS_DIR}/${FILENAME}"
else
  # Default: fetch all latest pacts for provider
  LATEST_PACTS_URL="${PACT_BROKER_BASE_URL}/pacts/provider/${PROVIDER_NAME}/latest"
  ...
fi
```

**Pact configuration (Ruby):**
- `spec/contracts/pact_helper.rb`
- Provider states: `provider_states_for_brs.rb`, `provider_states_for_gapi.rb`
- Verification delegates to shell scripts (not RSpec definitions directly)

**Pacticipant name:** `voucher-inventory-service`

**record-deployment:** `on_deploy.yml` — triggered by `deployment_status: success` event (not Deploybot)

**Gaps:**
- `pact_url` and `provider_version` not exposed via `workflow_call` on master — cannot be passed when called from webhook. Fixed in PR #2182.
- `workflow_call` in `ci.yml` does not pass inputs — after #2182 merges, `ci.yml` must also be updated to pass `pact_url` from the event context if the workflow is being called by a webhook. Currently, `ci.yml` calls `contract_tests.yml` with no inputs: `uses: ./.github/workflows/contract_tests.yml`. This means even after #2182 merges, webhooks must use `workflow_dispatch` (not `workflow_call`) to pass `pact_url`.

---

## 4. BRS — breakage-reduction-service (Consumer)

### Workflow structure

```
ci.yml
  on: push/master, pull_request, merge_group
  jobs:
    contract_tests      →  uses: contract_tests.yml
    contract_can_i_deploy  →  needs: contract_tests
                               uses: contract_can_i_deploy.yml
```

### contract_tests.yml

**Triggers:**
```yaml
on:
  workflow_call:
  workflow_dispatch:
```

No inputs defined.

**Env vars:**
```yaml
env:
  PACT_BROKER_BASE_URL: http://pact-broker.yourcompany.com/
```

**Steps:**
1. Checkout
2. Node.js 18.x setup + `npm ci`
3. `npm run test:pact` → `mocha 'test/**/*.pact.js'`
4. Pull `pact-cli` image
5. `pact-cli publish /pacts --consumer-app-version=$GITHUB_SHA --branch=$GITHUB_REF_NAME`

**Pact test files:**
- `test/contract/vis.pact.js` — consumer: `breakage-reduction-service`, provider: `voucher-inventory-service`
- `test/contract/tpis.pact.js` — consumer: `breakage-reduction-service`, provider: `third-party-inventory-service`

### contract_can_i_deploy.yml

**Triggers:**
```yaml
on:
  workflow_call:
  workflow_dispatch:
```

**Env vars:**
```yaml
env:
  PACT_BROKER_BASE_URL: http://pact-broker.yourcompany.com/
  PACTICIPANT: breakage-reduction-service
```

**Steps:**
```bash
pact-broker can-i-deploy \
  --pacticipant breakage-reduction-service \
  --version $GITHUB_SHA \
  --to-environment ${{ matrix.environment }} \
  --retry-while-unknown 30 \
  --retry-interval 10
```

**Environments (matrix):** `production-eu-west-1`, `production-us-central1`

**Status:** BLOCKING — no `continue-on-error`. A failed can-i-deploy fails the PR.

**Pacticipant name:** `breakage-reduction-service`

**record-deployment:** `on_deploy.yml` — triggered by `deployment_status: success` event

**Gaps:**
- `contract_can_i_deploy.yml` and `contract_tests.yml` have no inputs — cannot pass `retry-while-unknown` override or custom environments without editing the file.

---

## 5. orders (Provider — GAPI consumer)

> **Status:** PRs in review. `pact-verify.yml` not yet on master. Webhook not yet created.
> Branches: `QAT-520/feat-orders-provider-pact-tests` (orders repo), `QAT-516/feat-orders-consumer-pact-tests` (GAPI fork)

### Workflow structure (PR #2628)

```
pact-verify.yml
  on: workflow_dispatch
    inputs:
      pact_url: string (optional — from broker webhook)
```

**Triggers:**
```yaml
on:
  workflow_dispatch:
    inputs:
      pact_url:
        description: >
          Specific pact URL to verify (from broker webhook).
          Omit to verify the latest master pact.
        required: false
        type: string
```

**Steps:**
1. Checkout with `fetch-depth: 0`
2. Resolve effective pact URL (uses `inputs.pact_url` or falls back to `…/latest/master`)
3. `docker build -t orders-test .` — build Ruby 2.4.6 test image
4. `docker-compose -f docker-compose.jenkins.yml run services ./.ci/prepare_test.sh bundle exec ruby script/pact/run_provider_verification.rb` (`continue-on-error: true`)
5. Publish verification result via curl POST to `pb:publish-verification-results` HAL link (`if: always()`)
6. `docker-compose down --volumes`

**Why Docker Compose and not native Ruby setup:**
orders uses Ruby 2.4.6, which is unavailable via standard GHA setup-ruby action. The existing Dockerfile base image (`docker-dev.yourcompanydev.com/sox-inscope/orders:onbuild-ruby-2.4.6`) already has the correct Ruby version and bundled gems.

**Why `continue-on-error: true`:**
pact 1.x has no `enable_pending` support (requires pact 2.x, which requires Ruby >= 2.5). `continue-on-error: true` is the closest substitute: CI does not fail, but the verification result (FAIL) is still published to the broker.

**Why curl POST for results:**
`publish_verification_results true` in `pact_helper.rb` is a silent no-op with pact 1.x + rspec 2.99. Results are published via curl POST to the `pb:publish-verification-results` HAL link. See `pitfalls.md`.

**Provider test files:**
- `spec/contracts/pact_helper.rb` — provider config: `consumer_version_tags ['master']`
- `spec/contracts/provider_states_for_gapi.rb` — 5 provider states for gapi-api-lazlo
- `script/pact/run_provider_verification.rb` — custom runner (pact 1.x + rspec 2.99 compat shim)

**Pacticipant name:** `orders`

**Pact 1.x constraints (Ruby 2.4.6 / pact 1.32.0):**

| Feature | pact 2.x | orders pact 1.x substitute |
|---------|----------|---------------------------|
| `consumer_version_selectors` | ✅ | `consumer_version_tags ['master']` |
| `enable_pending` | ✅ | `continue-on-error: true` on verification step |
| Native result publishing | ✅ | curl POST to `pb:publish-verification-results` |

**record-deployment:** Not yet configured (QAT-524)

**Distance from ideal CI:**

| Check | Status | Notes |
|-------|--------|-------|
| Dedicated `pact-verify.yml` | ⏳ | PR #2628 — not on master yet |
| `workflow_dispatch` with `pact_url` input | ⏳ | PR #2628 |
| Provider verification runs in CI | ⏳ | PR #2628 (via Docker Compose) |
| `continue-on-error: true` (pact 1.x substitute for pending) | ✅ | On verification step |
| Results published to broker | ⏳ | Via curl HAL POST (PR #2628) |
| `consumer_version_tags ['master']` | ⏳ | PR #2628 (enabled after QAT-517 merged) |
| Webhook configured (GAPI → orders) | ❌ | B4 — pending PR merges + valid PAT |
| `record-deployment` | ❌ | QAT-524 |
| `can-i-deploy` on orders (provider side) | ❌ | QAT-523 |

---

## 7. can-i-deploy Status per Service

| Service | Role | can-i-deploy present | Blocking | Environments checked |
|---------|------|---------------------|----------|---------------------|
| GAPI | Consumer | ✅ (in `contract_tests_consumer.yml`) | ❌ non-blocking (`continue-on-error: true`) | `production-eu-west-1`, `production-us-central1` |
| BRS | Consumer | ✅ (in `contract_can_i_deploy.yml`) | ✅ blocking | `production-eu-west-1`, `production-us-central1` |
| TPIS | Provider | No (providers don't run can-i-deploy) | n/a | n/a |
| VIS | Provider | No (providers don't run can-i-deploy) | n/a | n/a |

> Providers do not run can-i-deploy — that check belongs to the consumer. The provider verifies pacts and publishes results; consumers then call can-i-deploy to determine if they can deploy based on those results.

---

## 8. Deployment Recording Status

| Service | Trigger | How | Status |
|---------|---------|-----|--------|
| GAPI | Deploybot → `workflow_dispatch` on `on_deploy.yml` | `pact-broker-actions/record-deployment` | ⚠️ PR #2594 open |
| TPIS | Deploybot → `workflow_dispatch` on `on_deploy.yml` | `pact-broker-actions/record-deployment` | ✅ Merged (PR #2446) |
| VIS | `deployment_status: success` on `on_deploy.yml` | `pact-broker-actions/record-deployment` | ✅ Active |
| BRS | `deployment_status: success` on `on_deploy.yml` | `pact-broker-actions/record-deployment` | ✅ Active |

Note: GAPI and TPIS use Deploybot (Jenkins-based deploy triggers `workflow_dispatch`). VIS and BRS use the GitHub native `deployment_status` event.

### record-deployment Implementation Checklist

Use this checklist when adding `record-deployment` to a new service.

**Pre-conditions (verify before starting):**
- [ ] `pact-broker-actions` repository is accessible: `github.yourcompany.com/QA/pact-broker-actions`
- [ ] Service is registered as a pacticipant in the broker (has published at least one pact)
- [ ] Target environment name is registered in the broker (e.g., `staging-us-central1`, `production-eu-west-1`) — verify with `curl -s http://pact-broker.yourcompany.com/environments | jq`
- [ ] Pact Broker write credentials are available as GHA secrets (`PACT_BROKER_USERNAME`, `PACT_BROKER_PASSWORD`)

**Trigger pattern — choose based on deployment method:**

| Deploy method | Trigger | File to create |
|---|---|---|
| Deploybot (Jenkins CI webhook → GHA `workflow_dispatch`) | `on: workflow_dispatch` | `on_deploy.yml` |
| GitHub native (GitHub Deployments API) | `on: deployment_status: success` | `on_deploy.yml` |

**Step sequencing (important: record-deployment runs AFTER deploy, never before):**
```yaml
# For Deploybot pattern:
on:
  workflow_dispatch:
    inputs:
      environment:
        description: "Pact environment (e.g. staging-us-central1)"
        required: true
      version:
        description: "Git SHA of the version being deployed"
        required: true

jobs:
  record-deployment:
    runs-on: ubuntu-latest   # NOT ubuntu-latest — use YourCompany runner label
    steps:
      - uses: actions/checkout@v4
        with:
          fetch-depth: 0   # Required: resolve short SHAs to full SHA
      - name: Resolve full SHA
        env:
          INPUT_VERSION: ${{ github.event.inputs.version }}
        run: echo "FULL_SHA=$(git rev-parse "$INPUT_VERSION")" >> $GITHUB_ENV
      - uses: QA/pact-broker-actions/record-deployment@main
        with:
          pacticipant: <service-pact-name>
          version: ${{ env.FULL_SHA }}
          environment: ${{ github.event.inputs.environment }}
          broker_base_url: http://pact-broker.yourcompany.com
          broker_username: ${{ secrets.PACT_BROKER_USERNAME }}
          broker_password: ${{ secrets.PACT_BROKER_PASSWORD }}
```

**Critical parameters:**
- `environment`: use `deploy.config_key` from Deploybot payload (e.g., `staging-us-central1`), NOT `deploy.kube_cluster` — `kube_cluster` is not unique per deploy target and causes environment collisions
- `version`: must be the full 40-character git SHA. If Deploybot sends a short SHA (7 chars), resolve it with `git rev-parse <short_sha>` (requires `fetch-depth: 0`)
- Runner label: use `ubuntu-latest` (YourCompany-managed runner set), not `ubuntu-latest` (not available in YourCompany GHE for this workflow type)

**Verification after wiring:**
```bash
# Check that deployment appears in broker
curl -s http://pact-broker.yourcompany.com/environments | jq '.[]'
# Then trigger can-i-deploy to confirm deployedOrReleased selector has data:
pact-broker can-i-deploy --pacticipant <name> --version <sha> --to-environment <env>
```

---

## 9. PACT_URL Support Summary

PACT_URL enables targeted verification: when a webhook fires, the broker sends the URL of the specific changed pact. The provider CI downloads and verifies only that pact instead of all pacts.

| Service | PACT_URL support | How | Status |
|---------|-----------------|-----|--------|
| TPIS | ✅ | `PactVerificationConfig.java` → `pact.filter.pacturl` system property | Production-ready on master |
| VIS | ✅ | `fetch_contracts.sh` → single pact download if `$PACT_URL` set | Ready on PR #2182 branch; pending merge |
| orders | ✅ | `inputs.pact_url` in `pact-verify.yml` → `$PACT_URL` env → `run_provider_verification.rb` | PR #2628; pending merge |
| GAPI | n/a | Consumer — publishes pacts, does not verify | — |
| BRS | n/a | Consumer — publishes pacts, does not verify | — |

---

## 10. Ideal CI Structure

### Consumer ideal (GAPI, BRS)

```
ci.yml
  on: push/master, pull_request, merge_group
  jobs:
    contract_tests
      uses: contract_tests_consumer.yml (or contract_tests.yml)
      with: sha / version inputs

contract_tests_consumer.yml (or contract_tests.yml)
  on:
    workflow_call:
      inputs: sha, version
    workflow_dispatch:
      inputs: sha, version
  jobs:
    run_tests:     build image, run pact tests
    publish:       pact-cli publish --auto-detect-version-properties
    can_i_deploy:  pact-broker can-i-deploy --retry-while-unknown 30
                   (BLOCKING — no continue-on-error)
```

Key requirements:
- `can-i-deploy` must be **blocking** — no `continue-on-error`
- `--retry-while-unknown` gives time for the provider webhook to run and publish verification
- Pacts published with `--auto-detect-version-properties` (reads `GITHUB_SHA`, `GITHUB_REF`, etc.)
- No `PACT_URL` needed on the consumer side

### Provider ideal (TPIS, VIS)

```
ci.yml
  on: push/master, pull_request, merge_group
      workflow_call: inputs: PROVIDER_VERSION, PACT_URL
      workflow_dispatch: inputs: PROVIDER_VERSION, PACT_URL
  jobs:
    contract_tests:
      uses: contract_tests.yml
      with: PROVIDER_VERSION, PACT_URL

contract_tests.yml
  on:
    workflow_call:
      inputs: PROVIDER_VERSION, PACT_URL     ← webhook can call this directly
    workflow_dispatch:
      inputs: PROVIDER_VERSION, PACT_URL     ← manual and webhook fallback
  jobs:
    contract_tests:
      run: verify pacts (docker compose / Makefile)
      env: PACT_URL, PROVIDER_VERSION, GIT_BRANCH, CI=true
      publish: results to broker (always runs)
      BLOCKING — no continue-on-error
```

Key requirements:
- `PACT_URL` supported: when set, verify only that pact (targeted); when empty, verify all
- `workflow_call` exposes inputs so Pact Broker webhooks can target `contract_tests.yml` directly
- `continue-on-error` must be **removed** (Phase 6 requirement)
- Results always published back to broker (`if: always()`)

### Ideal webhook (per consumer-provider pair)

```
One webhook per pair (1:1 pattern):
  consumer: <specific consumer pacticipant>
  provider: <specific provider pacticipant>
  event: contract_content_changed
  method: POST
  url: .../repos/{org}/{repo}/actions/workflows/contract_tests.yml/dispatches
  headers:
    content-type: application/json
    authorization: Bearer <machine-user PAT — documented in pact-broker-secrets>
  body:
    ref: master
    inputs:
      PACT_URL: ${pactbroker.pactUrl}
      PROVIDER_VERSION: ${pactbroker.providerVersionNumber}
```

Why `contract_tests.yml` (not `ci.yml`): the webhook should only trigger contract verification, not the full build pipeline. Targeting `contract_tests.yml` directly is faster and isolated.

---

## 11. Distance from Ideal CI — Per Service

> Green = done. Orange = in progress or pending merge. Red = missing/broken.

### GAPI (Consumer)

| Check | Status | Notes |
|-------|--------|-------|
| Dedicated `contract_tests_consumer.yml` | ✅ | Exists and used |
| `workflow_call` inputs exposed | ✅ | `sha` input |
| Pact tests run in CI | ✅ | `make contract-test-inventory` |
| Pacts published to broker | ✅ | `pact-cli publish --auto-detect-version-properties` |
| `can-i-deploy` present | ✅ | In `contract_tests_consumer.yml` |
| `can-i-deploy` blocking | ❌ | `continue-on-error: true` — QAT-378 |
| `record-deployment` | ⏳ | PR #2594 open |

### BRS (Consumer)

| Check | Status | Notes |
|-------|--------|-------|
| Dedicated `contract_tests.yml` | ✅ | Exists and used |
| Pact tests run in CI | ✅ | `npm run test:pact` |
| Pacts published to broker | ✅ | `pact-cli publish` |
| `can-i-deploy` present | ✅ | Dedicated `contract_can_i_deploy.yml` |
| `can-i-deploy` blocking | ✅ | No `continue-on-error` |
| `record-deployment` | ✅ | `on_deploy.yml` via `deployment_status` |

### TPIS (Provider)

| Check | Status | Notes |
|-------|--------|-------|
| Dedicated `contract_tests.yml` | ⏳ | **PR #2455 open** (QAT-485) |
| `workflow_call` with `PACT_URL` input | ⏳ | **PR #2455** — not on master yet |
| Provider verification runs in CI | ✅ | `make contract-test-run` |
| Verification BLOCKING (no `continue-on-error`) | ❌ | Still `continue-on-error: true` — QAT-378 |
| `PACT_URL` supported at Java layer | ✅ | `PactVerificationConfig.java` → `pact.filter.pacturl` |
| Results published to broker | ✅ | `-Dpact.verifier.publishResults=${CI:-false}` |
| `record-deployment` | ✅ | PR #2446 merged |

### VIS (Provider)

| Check | Status | Notes |
|-------|--------|-------|
| Dedicated `contract_tests.yml` | ✅ | Exists on master |
| `workflow_call` with `pact_url` input | ⏳ | PR #2182 (QAT-74) — not on master yet |
| Provider verification runs in CI | ✅ | `docker compose run contract-test` |
| Verification blocking | ✅ | No `continue-on-error` on VIS |
| `PACT_URL` supported at script layer | ⏳ | `fetch_contracts.sh` — ready in PR #2182 |
| Results published to broker | ✅ | `publish_verification_results.sh` |
| `record-deployment` | ✅ | `on_deploy.yml` via `deployment_status` |

---

## 12. Open Gaps Tracker

| # | Gap | Service | Jira | PR | Priority |
|---|-----|---------|------|----|----------|
| 1 | `can-i-deploy` non-blocking on GAPI | Consumer | QAT-378 | — | 🔴 blocks Phase 6 |
| 2 | `continue-on-error: true` on TPIS provider test | Provider | QAT-378 | — | 🔴 blocks Phase 6 |
| 3 | TPIS has no `contract_tests.yml` / `workflow_call` exposes no inputs | Provider | QAT-485 | #2455 (draft) | 🟡 needed before Phase 6 |
| 4 | VIS `pact_url` not on master | Provider | QAT-74 | #2182 (open) | 🟡 needed for targeted verification |
| 5 | GAPI `record-deployment` not merged | Consumer | QAT-387 | #2594 (open) | 🟡 needed before Phase 6 |
| 6 | Webhook PATs undocumented, no machine user | Infra | QAT-484 | — | 🟡 risk of silent expiry |
| 7 | DjSyI fires VIS twice when BRS changes (N:1 overlap) | Webhook | — | — | 🟢 resolve when DjSyI is retired |
| 8 | GAPI→VIS has no dedicated 1:1 webhook | Webhook | — | — | 🟢 after QAT-484 + #2182 |
| 9 | Fork PR workflows do not receive secrets (auth fails on contract tests) | Infra | QAT-488 | — | 🟡 blocks contract tests on fork PRs |
| 10 | orders `pact-verify.yml` not on master; no webhook | Provider | QAT-521/522/525 | #2628 (draft) | 🔴 blocking verification for GAPI↔orders |
| 11 | orders `record-deployment` not configured | Provider | QAT-524 | — | 🟡 needed for `deployedOrReleased` selector |
| 12 | orders `can-i-deploy` not configured | Provider (consumer of it) | QAT-523 | — | 🟡 needed for Nirvana |
| 13 | GAPI orders consumer tests not on master (GAPI fork PR #2605 open) | Consumer | QAT-516/517 | #2605 (draft) | 🔴 blocks orders verification |
