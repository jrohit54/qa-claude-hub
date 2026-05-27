# Ticket Templates — Pact Integration Planning

Templates for Jira tickets per Nirvana step. Fill in `<consumer>`, `<provider>`, `<team>`, and
`<endpoint-list>` for each integration pair before creating.

> All tickets use project: `QAT`. Component: `Contract Testing`.
> Always include the future-ownership annotation at the bottom of every description.

---

## Step 1 — Consumer Tests

**Title:** `Write consumer pact tests: <consumer> → <provider>`

**Description:**
Write Pact consumer tests covering the interactions between `<consumer>` and `<provider>`.

Endpoints to cover:
- `<METHOD> <path> — <purpose>`

Acceptance criteria:
- Consumer pact tests exist in the `<consumer>` repo
- Tests run locally without errors
- Pact files are generated in `target/pacts/` (Java) or equivalent
- Each interaction uses type matchers (not exact value matching) for response fields

Tech stack: `<stack>` — see `/pact:scaffold` for language-specific setup.

> Owner today: QA tribe. Future state: `<consumer team>`.

---

## Step 2a — Publish Pacts

**Title:** `Publish pacts to broker with branch + SHA: <consumer>`

**Description:**
Add a CI step to `<consumer>` that publishes generated pact files to the Pact Broker after
every test run.

Requirements:
- `--branch` flag set (not just `--tag-with-git-branch`, which is legacy)
- Version pinned to full git SHA (`--consumer-app-version=$(git rev-parse HEAD)`)
- `PACT_BROKER_BASE_URL=http://pact-broker.yourcompany.com`
- Credentials from repository secrets (`PACT_BROKER_USERNAME`, `PACT_BROKER_PASSWORD`)
- Fork PR setting enabled in repo settings (Actions > Fork pull request workflows > send secrets)

Acceptance criteria:
- After a CI run, pacts appear in the broker UI for `<consumer>`
- Pact version has a branch association (visible in broker)

> Owner today: QA tribe. Future state: `<consumer team>`.

---

## Step 2b — can-i-deploy (Non-Blocking)

**Title:** `Add can-i-deploy gate (non-blocking) to <consumer> CI`

**Description:**
Add a `can-i-deploy` step to `<consumer>` CI pipeline. Run it after pacts are published.

Requirements:
- `--pacticipant <consumer-pacticipant-name>`
- `--version $(git rev-parse HEAD)` (or `$GITHUB_SHA`)
- `--to-environment staging-us-central1` (value comes from `deploy.config_key` in Deploybot payload; use `production-us-central1`, `production-eu-west-1`, or `production-europe-west1` for production depending on the service region)
- `--retry-while-unknown 30 --retry-interval 10` (gives webhook time to trigger)
- `continue-on-error: true` at this stage (promoted to blocking in a later ticket)

Note: `can-i-deploy` will pass with a warning when no `deployedOrReleased` version is recorded.
This is expected until `record-deployment` is in place.

Acceptance criteria:
- `can-i-deploy` runs in CI after publish
- CI passes even when verification result is `unknown` (non-blocking)
- The step output is visible in CI logs

> Owner today: QA tribe. Future state: `<consumer team>`.

---

## Step 3a — Provider State Handlers

**Title:** `Add provider state handlers for <consumer> interactions: <provider>`

**Description:**
Implement provider state handlers in `<provider>` for every interaction state referenced in
the `<consumer>` pact file.

States to implement (from the generated pact file):
- `"<state description>"` — what the handler must set up in the DB or mock layer

How to find the states: download the pact from the broker:
`GET http://pact-broker.yourcompany.com/pacts/provider/<provider>/consumer/<consumer>/latest`

Acceptance criteria:
- Every state referenced in the consumer pact has a handler
- Provider verification runs locally with `0 failures` for these interactions
- No orphaned handlers (handlers registered for states not referenced in any pact)

> Owner today: QA tribe. Future state: `<provider team>`.

---

## Step 3b — Provider Verification in CI

**Title:** `Run and publish provider verification results in CI: <provider>`

**Description:**
Ensure provider verification runs in CI and publishes results back to the Pact Broker.

Requirements:
- `publishVerificationResults=true` when `CI=true` (never publish from local runs)
- `PACT_URL` input supported: when set, verify only that pact (webhook-triggered targeted run)
- `workflow_dispatch` inputs expose `PACT_URL` and `PROVIDER_VERSION`
- `continue-on-error` must NOT be set (verification must block on failure)
- Verification results always published (`if: always()`)
- Correct Pact JVM 4.x auth property names: `pactbroker.auth.username` / `pactbroker.auth.password`

Acceptance criteria:
- After CI runs, verification results appear in the broker UI for `<provider>`
- The matrix shows a green/red result for the `<consumer>` → `<provider>` pair

> Owner today: QA tribe. Future state: `<provider team>`.

---

## Step 4 — Webhook Registration

**Title:** `Register webhook: <consumer> → <provider> at Pact Broker`

**Description:**
Register a dedicated webhook in the Pact Broker that triggers `<provider>` CI when
`<consumer>` publishes a new or changed pact.

Webhook config (1:1 pattern — one webhook per consumer-provider pair):
- Consumer: `<consumer-pacticipant-name>`
- Provider: `<provider-pacticipant-name>`
- Event: `contract_content_changed`
- Method: POST
- URL: `.../repos/{org}/{repo}/actions/workflows/contract_tests.yml/dispatches`
- Body: `{"ref": "master", "inputs": {"PACT_URL": "${pactbroker.pactUrl}", "PROVIDER_VERSION": "${pactbroker.providerVersionNumber}"}}`
- Auth: Bearer token (machine-user PAT from `pact-broker-secrets`)

Acceptance criteria:
- Webhook appears in broker UI
- Manual test via `/pact:infra` curl command returns 204
- After a consumer publishes a pact, provider CI is triggered within 1 minute

Note: webhook target should be `contract_tests.yml` directly, not `ci.yml` — triggering the
full CI for every consumer publish is wasteful and slow.

For the full webhook API reference and payload variable substitution syntax, read
`knowledge/pact-broker-upstream/api/WEBHOOKS.md`. For current status of existing webhooks
and the correct PAT scope, read `knowledge/yourcompany-context/webhooks.md`.

> Owner: QA tribe (always — requires Pact Broker write access and PAT management).

---

## Steps 5-6 — record-deployment

**Title:** `Wire record-deployment after deploy: <service>`

**Description:**
Add a `record-deployment` step to `<service>` deploy workflow. This records which version of
the service is deployed to each environment, enabling `deployedOrReleased` selector on the provider.

Two trigger patterns (use the one that matches the service):

**Pattern A — Deploybot (GAPI/TPIS style):**
```yaml
on:
  workflow_dispatch:
    inputs:
      version: { type: string, required: true }
      environment: { type: string, required: true }

jobs:
  record-deployment:
    uses: QA/pact-broker-actions/.github/workflows/record-deployment.yml@main
    with:
      service: <pacticipant-name>
      environment: ${{ inputs.environment }}
      version: ${{ inputs.version }}
    secrets: inherit
```

The Deploybot webhook calls `workflow_dispatch` on `on_deploy.yml` after a successful deploy.
Environment value: use `deploy.config_key` (e.g. `staging-us-central1`), NOT `deploy.kube_cluster`.

**Pattern B — GitHub native deployment event (VIS/BRS style):**
```yaml
on:
  deployment_status:
    types: [success]
```

Acceptance criteria:
- After a deploy to staging, the broker shows `<service> @ <sha>` as deployed to `staging-us-central1`
- `can-i-deploy --to-environment staging-us-central1` has real data to check against

> Owner today: QA tribe. Future state: each service team owns their own `on_deploy.yml`.

---

## Step 7 — consumerVersionSelectors + Pending/WIP

**Title:** `Configure deployedOrReleased selector and pending/WIP pacts: <provider>`

**Description:**
Update `<provider>` Pact verification config to include:

1. `consumerVersionSelectors`:
   - `{ "mainBranch": true }` — verifies the consumer's default branch
   - `{ "matchingBranch": true }` — for coordinated multi-repo branch development
   - `{ "deployedOrReleased": true }` — verifies versions actually deployed to an environment

2. `enablePending: true` — new consumer pacts do not fail provider CI until first verification

3. `includeWipPactsSince: "<date>"` — a past date; include consumer pacts the provider has never seen

Note on `deployedOrReleased`: this selector has no data until `record-deployment` is running for
the consumer. Until then, `can-i-deploy` passes with a warning (not a failure) on the consumer side.

Acceptance criteria:
- All three selectors are configured
- `enablePending: true` and `includeWipPactsSince` are set
- Provider CI still passes with `0 failures` after config change

> Owner today: QA tribe. Future state: `<provider team>`.

---

## Gate Promotion

**Title:** `Promote can-i-deploy to blocking gate: <consumer>`

**Description:**
Remove `continue-on-error: true` from the `can-i-deploy` step in `<consumer>` CI, making it
a hard gate that blocks merges when the contract is broken.

Prerequisites (all must be true before this ticket can be worked):
- [ ] Webhook stable (provider verification triggered on every consumer publish)
- [ ] Verification results appearing in broker consistently
- [ ] `record-deployment` wired for both `<consumer>` and `<provider>`
- [ ] `deployedOrReleased` selector configured on `<provider>`
- [ ] Break-glass procedure documented and team-aligned (ref: QAT-481)
- [ ] All existing broken webhooks resolved (ref: `knowledge/yourcompany-context/webhooks.md`)

Acceptance criteria:
- `continue-on-error` removed from `can-i-deploy` step
- A broken consumer pact causes CI to fail (not pass with warning)
- Team has a documented and tested break-glass procedure

> Owner: QA tribe.
