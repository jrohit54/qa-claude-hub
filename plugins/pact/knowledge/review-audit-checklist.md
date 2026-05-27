# Pact Contract Testing — Audit Checklist

10-dimension framework for auditing a service's contract testing configuration.
Used by `/pact:review` (interactive) and `@pact-specialist` (autonomous).

For output format and constraints, see `skills/review/SKILL.md`.

---

## Audit Dimensions

### 1 — Consumer tests exist

**Look for:** consumer test files or `pacts/` directory with generated `.json` files. Common patterns by stack: TypeScript (`*.pact.ts`, `*.consumer.spec.ts`), Ruby (`*_pact_spec.rb`, `*_consumer_spec.rb`), Java (`*PactTest.java`, `*ContractTest.java`).

- ✅ Tests written and pact files generated
- ❌ No consumer tests found — create consumer tests before any other step; this blocks onboarding
- ⏭ Provider-only service (no consumers to write)

### 2 — Consumer publish config

**Look for:** CI step running `pact-broker publish` (or equivalent SDK call).
Check for `--branch` flag and version pinned to git SHA. Note: `--tag-with-git-branch` is a legacy flag superseded by `--branch` — its presence alone is insufficient.

- ✅ `--branch` present, version = `$(git rev-parse --short HEAD)` or `$(git rev-parse HEAD)`
- ❌ `--branch` missing and `--tag-with-git-branch` also missing — pact version has no branch association; `{ mainBranch: true }` and `{ matchingBranch: true }` selectors on the provider side won't work
- ⚠️ Only `--tag-with-git-branch` (no `--branch`) — legacy workflow; migrate to `--branch` for compatibility with modern `consumerVersionSelectors`
- ❌ Version hardcoded or missing — must be git SHA for traceability and `deployedOrReleased` selector to function

### 3 — Consumer-provider state mapping

**Look for:** provider state names in pact JSON files vs. state handler registrations in provider tests.

- ✅ Every provider state referenced in pacts has a matching handler; no orphaned handlers present
- ❌ State `"X exists"` in pact but no handler found — provider verification will fail for that interaction
- ⚠️ Handler registered for a state that is not referenced in any pact — dead code; flag for cleanup
- ⚠️ Provider is in a separate repo — note the states to verify manually
- ⏭ No provider states used (stateless contract)

**Ruby provider patterns (check additionally for Ruby/Rails providers):**

- ✅ Provider uses `honours_pacts_from_pact_broker` in RSpec config — correct way to pull pacts; avoids hardcoding pact URLs
- ❌ Provider specifies pact URLs directly (e.g. `pact_uri "spec/pacts/..."`) instead of `honours_pacts_from_pact_broker` — will not pick up new consumer pacts automatically
- ⚠️ `require 'pact/tasks'` present in `Rakefile` — this loads `pact-mock_service` globally at require time; side-effect confirmed in QAT-520 (orders service): causes test failures in unrelated RSpec suites that run in the same process. Fix: move `require 'pact/tasks'` inside a `namespace :pact` block or guard it with `defined?(Rake)`.
- ❌ Missing `provider_state` blocks for states referenced in pacts — missing states silently pass in pact 1.x but fail loudly in pact 2.x. All states must raise if the state cannot be set up: `provider_states_for '<consumer>' { set_up { raise "state not implemented" } }`.
- ⚠️ Provider state setup uses DB fixtures loaded at suite start — prefer factories (`FactoryBot.create`) inside state blocks for isolation; suite-level fixtures share state between interactions and cause order-dependent failures.

### 4 — Provider verification setup

**Look for:** provider test setup (e.g. `pact.verifyProvider()` or equivalent), CI step publishing results.

- ✅ Verification runs in CI and publishes results (`--publishVerificationResults` or `publishVerificationResults: true`)
- ❌ Verification not publishing results — broker won't record pass/fail; can-i-deploy will always return false
- ❌ Verification not running in CI — manual-only verification breaks the automation loop

### 5 — `consumerVersionSelectors`

**Look for:** provider config object (`consumerVersionSelectors` array).
Both `{ mainBranch: true }` and `{ deployedOrReleased: true }` must be present.

**Before evaluating:** if the service is a Ruby provider, read `Gemfile.lock` and check the `pact` gem version. If pact < 2.0, this dimension is VERSION-BLOCKED — see the ⚠️ VERSION-BLOCKED bullet at the end of this dimension's list.

- ✅ Both `{ mainBranch: true }` and `{ deployedOrReleased: true }` present
- ❌ Missing `{ deployedOrReleased: true }` — can-i-deploy will not check against deployed/released consumer versions; breakages in production contracts go undetected until deployment
- ❌ Missing `{ mainBranch: true }` — provider won't verify the consumer's default branch on every PR
- ⚠️ Using legacy `pactBrokerTags: ["main"]` — migrate to `consumerVersionSelectors`; tags are deprecated
- ⚠️ `{ matchingBranch: true }` not present — optional but recommended for coordinated multi-repo branch development
- ⚠️ VERSION-BLOCKED (pact gem < 2.0 detected): `consumer_version_selectors` is not available in pact 1.x. Use `consumer_version_tags ['main', 'staging']` as the closest approximation. Upgrading to pact 2.x requires Ruby >= 2.5 (zeitwerk ~> 2.3 dependency). See `knowledge/yourcompany-context/pitfalls.md`.

### 6 — Pending and WIP pacts

**Look for:** provider config — `enablePending: true` and `includeWipPactsSince: "<date>"`.

**Before evaluating:** if the service is a Ruby provider, read `Gemfile.lock` and check the `pact` gem version. If pact < 2.0, this dimension is VERSION-BLOCKED — see the ⚠️ VERSION-BLOCKED bullet at the end of this dimension's list.

- ✅ Both `enablePending` and `includeWipPactsSince` set, and the date is in the past
- ⚠️ Only `enablePending` set — new consumer pacts during WIP won't auto-include until a full publish cycle
- ⚠️ `includeWipPactsSince` is set to today's date or a future date — WIP pacts from past consumers won't be included; use an earlier date
- ❌ Neither set — any new unverified consumer pact will fail provider CI immediately
- ⚠️ VERSION-BLOCKED (pact gem < 2.0 detected): `enable_pending` and `include_wip_pacts_since` are not available in pact 1.x. Use `continue-on-error: true` on the verification step as a substitute. See `knowledge/yourcompany-context/pitfalls.md`.

### 7 — CI/CD pipeline completeness

**Look for:** `.github/workflows/*.yml` files. All 4 steps must be present in order.

- ✅ publish → can-i-deploy → deploy → record-deployment all present
- ❌ Per missing step (note which one and where to add it)
- ⚠️ Pipeline runs on Jenkins — platform works but recommend migrating to GitHub Actions for standardization; not a blocking failure

### 8 — Webhooks

**Look for:** `workflow_dispatch` trigger in `.github/workflows/*.yml` files on the **provider** repo. Do NOT check CLAUDE.md, README, or config files — the webhook target is a GitHub Actions workflow, not a documentation file. Read the actual workflow file and inspect its `on.workflow_dispatch.inputs` to determine what the broker webhook must pass (e.g., `PACT_URL`, `PROVIDER_VERSION`). Do not assume inputs from knowledge of other services — read them from the file.

If Pact Broker access is available, verify live via `pact-broker list-webhooks --provider=<name>` — but this is an optional live check, not a static requirement.

- ✅ Provider repo has a `workflow_dispatch`-triggered workflow (e.g., `contract_tests.yml` or `ci.yml`); inputs include `PACT_URL` or equivalent for targeted verification
- ✅ Broker webhook registered for this consumer-provider pair with matching inputs
- ❌ No `workflow_dispatch` trigger found in provider's `.github/workflows/` — provider cannot be triggered by the broker webhook
- ❌ Provider workflow has `workflow_dispatch` but no `PACT_URL` input — webhook fires but verification is untargeted (verifies all pacts, not just the changed one)
- ❌ No broker webhook registered for this pair — provider must be manually triggered after every consumer publish; automation is incomplete
- ⏭ Broker unreachable and no `workflow_dispatch` trigger found in provider workflows — verify manually at http://pact-broker.yourcompany.com

**Credential hygiene (Ruby/Makefile publishers):**

- ❌ Pact published via Makefile with `--broker-token=$(PACT_TOKEN)` — risk: `PACT_TOKEN` may be sourced from a committed `.env` file, or echoed in `make` trace output. Correct pattern: `--broker-token-env-var PACT_BROKER_TOKEN`.
- ❌ `.env` file committed to repo containing `PACT_BROKER_TOKEN` or `PACT_TOKEN` — flag immediately. Use 1Password (`op run -- make pact-publish`) instead.

### 9 — Contract test execution environment

**Look for:** Dockerfile, docker-compose.yml, or CI workflow base image for the contract test job.

- ✅ Base image is `ruby:3.x-alpine` or an approved YourCompany base image (`docker.yourcompany.com/...`) — minimal attack surface
- ❌ Base image is `ubuntu:latest` or `debian:latest` — large image, non-pinned tag; pin to a specific digest or use a minimal image
- ⚠️ Base image tag is not pinned (e.g. `ruby:3` without patch version) — tag can change silently; use `ruby:3.2.2-alpine` style
- ✅ `bundler` and `rake` explicitly declared in Dockerfile or CI step — not assumed present in base image
- ❌ Build tools assumed present but not explicitly installed — image may not have them; make installation explicit
- ✅ Pact mock service port explicitly set and differs from application port — prevents "address already in use" errors
- ❌ Pact mock service uses default port 1234 without checking for conflicts — if the application also binds 1234, tests fail with a confusing port error
- ✅ `PACT_BROKER_BASE_URL` and credentials come from environment variables, never hardcoded in Dockerfile or test config
- ❌ Broker URL or credentials hardcoded in Dockerfile — rotate credentials without repo changes is impossible
- ✅ `before(:each)` / `after(:each)` (RSpec) or equivalent hooks reset pact mock service state between interactions — prevents interaction bleed
- ❌ No reset hooks — interactions from one test can contaminate the next; causes order-dependent failures
- ⏭ Service does not use Docker for contract tests (tests run directly via `bundle exec rspec`) — skip image and port checks; still verify env var hygiene

**Optional question to ask the engineer:** "Does this endpoint accept optional request body fields? Are all field-presence combinations (field present / field absent) covered in the pact interactions?" Missing combinations are a common source of false-passing contracts.

### 10 — Broker-registered webhook audit (live check, requires Pact Broker access)

**Look for:** registered webhooks in the Pact Broker for this specific consumer-provider pair. This dimension requires VPN access to `http://pact-broker.yourcompany.com`. If broker is unreachable, mark ⏭.

Fetch the webhook list:
```bash
curl -s http://pact-broker.yourcompany.com/webhooks | jq '._links["pb:webhooks"][]'
```

For each webhook whose `consumer.name` and `provider.name` match the audited pair, check:

- ✅ Event is `contract_content_changed` — fires when the consumer publishes a new or changed pact
- ✅ Endpoint URL uses `github.yourcompany.com/api/v3/repos/{org}/{repo}/actions/workflows/{file}/dispatches` (GHE `workflow_dispatch`)
- ✅ Webhook body includes `${pactbroker.pactUrl}` mapped to the `PACT_URL` input — enables targeted verification
- ✅ Webhook body includes `${pactbroker.providerVersionNumber}` mapped to the `PROVIDER_VERSION` input
- ✅ Webhook is enabled (`"enabled": true`)
- ✅ Most recent execution returned 204 — success; provider CI was triggered
- ❌ Endpoint uses `repository_dispatch` instead of `workflow_dispatch` — provider CI will not receive `PACT_URL` in the expected format
- ❌ Webhook not scoped to this pair (consumer or provider is null/missing) — fires for all pairs indiscriminately (global webhook pattern)
- ❌ Most recent execution returned 401 — PAT expired; rotate credential stored in webhook configuration
- ❌ Most recent execution returned 422 — payload format mismatch; fix webhook body JSON structure
- ❌ Webhook is disabled (`"enabled": false`) — will not fire; re-enable or recreate
- ❌ No webhook registered for this pair — provider must be triggered manually; automation incomplete
- ⚠️ Global TEST webhook `_mhkYvACOI6JaGQEc_xZtQ` shows success for this pair — this webhook fires for all pairs targeting a sandbox repo (not real provider CI). Do NOT count this as a passing webhook for the pair. Confirm a 1:1 per-pair webhook exists and is active.
- ⏭ Broker unreachable (VPN not connected) — mark this dimension as skipped; verify manually
