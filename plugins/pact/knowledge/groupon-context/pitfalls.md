# Contract Testing — Known Pitfalls

> Team-shareable: no personal paths or credentials.
> Read this before writing or debugging contract tests.

---

## Quick-Reference Lookup Table

Scan this table first. Match your error pattern, apply the fix. Full explanations follow below.

| Error pattern | Root cause | Fix | Stacks | Last verified |
|---------------|-----------|-----|--------|--------------|
| `InvalidAuthenticationSpecifiedException: Either username or token must be set` | `@PactBrokerAuth` with empty credentials throws before tests run | Remove `@PactBrokerAuth`; set `pactbroker.auth.*` conditionally | Java | 2026-03 |
| `pact.broker.username` or `pact.broker.password` silently ignored | Wrong property names in Pact JVM 4.x (3.x names) | Use `pactbroker.auth.username` / `pactbroker.auth.password` | Java | 2026-03 |
| `publish_verification_results true` in pact_helper.rb has no effect | pact 1.x + rspec 2.99: `PactBrokerFormatter` block skipped | Publish via curl POST to `pb:publish-verification-results` HAL link | Ruby | 2026-04-24 |
| `enable_pending` not recognized | pact 1.x does not support this option | Use `continue-on-error: true` on verification step | Ruby | 2026-04-24 |
| `consumer_version_selectors` not recognized | pact 1.x does not support this option | Use `consumer_version_tags ['main', 'staging']` | Ruby | 2026-04-24 |
| `can-i-deploy` passes silently with no deployed versions | `deployedOrReleased` selector absent; broker has nothing to compare | Add `{ deployedOrReleased: true }` + run `record-deployment` | All | 2026-03 |
| Webhook fires; status shows success; but no provider verification in broker | Global TEST webhook `_mhkYvACOI6JaGQEc_xZtQ` fired | Check webhook UUID; confirm per-pair webhook is active | All | 2026-04-24 |
| Webhook fires; provider CI never triggered (401) | PAT expired | Rotate PAT; see webhooks.md | All | 2026-04-15 |
| Webhook fires; provider CI never triggered (422) | Payload format mismatch | Fix webhook body JSON format; see webhooks.md | All | 2026-04-15 |
| `NullPointerException: accept language is required` (TPIS) | Missing required header in consumer pact interaction | Add `Accept-Language` header to interaction | Java | 2026-03-25 |
| Consumer pact expects 201 but provider returns 200 | Developer assumed REST convention; Rails defaults to 200 | Fix pact to match actual status code; never change production endpoint | Ruby | 2026-04-24 |
| `--tag-with-git-branch` present but `mainBranch: true` selector fails | Legacy tag flag does not set `--branch` | Add explicit `--branch` alongside `--tag` | All | 2026-04-24 |
| Short SHA from Deploybot not found in broker | Broker stores 40-char SHA; `record-deployment` gets 7-char | Resolve with `git rev-parse <short_sha>` before passing | All | 2026-04 |
| `PACT_BROKER_BASE_URL` missing `http://` causes all CLI requests to fail | Protocol prefix required | Always use `http://pact-broker.yourcompany.com` | All | 2026-03 |
| `require 'pact/tasks'` causes failures in unrelated RSpec suites | Loads `pact-mock_service` globally at require time | Move require inside `namespace :pact` block or guard with `defined?(Rake)` | Ruby | 2026-04-24 |
| `deploy.kube_cluster` causes environment collisions in broker | `kube_cluster` is not unique per deploy target | Use `deploy.config_key` (e.g., `staging-us-central1`) | All | 2026-04 |
| GHE webhook URL uses `api.github.yourcompany.com` — rejected by broker whitelist | GHE API base differs from github.com | Use `github.yourcompany.com/api/v3/` format | All | 2026-04-25 |

---

## Pact Broker Authentication

### Pact Broker is publicly readable — credentials only required for writes

`pact-broker.yourcompany.com` allows unauthenticated read access. VPN is required for connectivity, but no username/password is needed to:
- Fetch pacts (consumer pact files)
- Read verification results
- Query the broker API (pacticipants, pacts, can-i-deploy)

Authentication (`PACT_BROKER_USERNAME` + `PACT_BROKER_PASSWORD`) is only required for write operations:
- Publishing pacts (consumer CI)
- Publishing verification results (provider CI)

---

### `@PactBrokerAuth` with empty credentials throws before any test runs

If `@PactBrokerAuth` is present in a test class annotation but the credentials resolve to empty strings (e.g. fork PRs where secrets are not passed), Pact JVM throws during test discovery — before any HTTP request is made:

```
IllegalArgumentException: Invalid pact authentication specified. Either username or token must be set.
  at PactBrokerLoader.newPactBrokerClient(PactBrokerLoader.kt:247)
```

The error looks like an auth/connectivity problem but is actually triggered by annotation validation in the test runner. The broker is never contacted.

**Fix:** do not use `@PactBrokerAuth` when the broker is publicly readable. For publishing results, set `pactbroker.auth.username` / `pactbroker.auth.password` system properties conditionally (only when credentials are available). These are the correct Pact JVM 4.x property names; `pact.broker.username` / `pact.broker.password` are silently ignored. See `PactVerificationConfig.java` in TPIS for the reference implementation.

---

### Pact JVM 4.x system property names for broker basic-auth

The correct property names for basic-auth in Pact JVM 4.x are:

| Purpose | Property name |
|---------|--------------|
| Broker username | `pactbroker.auth.username` |
| Broker password | `pactbroker.auth.password` |
| Broker token (bearer) | `pactbroker.auth.token` |

These apply to both fetching pacts and publishing verification results.

**Wrong names that are silently ignored:**

| Wrong | Correct |
|-------|---------|
| `pact.broker.username` | `pactbroker.auth.username` |
| `pact.broker.password` | `pactbroker.auth.password` |
| `PACT_BROKER_USERNAME` (as system property) | `pactbroker.auth.username` |

The env vars `PACT_BROKER_USERNAME` / `PACT_BROKER_PASSWORD` are read directly by the Pact CLI (consumer side) but are NOT automatically picked up as system properties by Pact JVM (provider side). They must be explicitly mapped to `pactbroker.auth.*` in the test setup code.

```java
// Correct — in PactVerificationConfig or equivalent setup
if (isNotBlank(System.getenv("PACT_BROKER_USERNAME"))) {
    System.setProperty("pactbroker.auth.username", System.getenv("PACT_BROKER_USERNAME"));
}
if (isNotBlank(System.getenv("PACT_BROKER_PASSWORD"))) {
    System.setProperty("pactbroker.auth.password", System.getenv("PACT_BROKER_PASSWORD"));
}
```

---

## Pact Configuration

### `PACT_BROKER_BASE_URL` must include the `http://` protocol prefix

Use the full URL: `http://pact-broker.yourcompany.com` (or the alias `http://pact-broker.yourcompany.com`)

Omitting the protocol prefix causes the Pact CLI to fail all requests. All official Pact Broker docs and YourCompany CI examples use the full URL with protocol.

---

### `publish_verification_results` is a silent no-op on pact 1.x + rspec 2.99

When running provider verification with pact 1.x (any version through 1.67.5) and rspec 2.99,
`publish_verification_results true` in `pact_helper.rb` is silently ignored. No error or warning
is raised. The broker receives no verification result.

**Mechanism:** `pact-support` wraps `PactBrokerFormatter` registration inside
`Pact::RSpec.with_rspec_3 { ... }`, which checks
`RSpec::Core::Formatters.respond_to?(:register)`. In rspec 2.99, `.register` was not yet
added to `Formatters`, so the check returns `false`, the block is skipped, and `PublishAll`
is never called.

**Affected stacks:** Any Ruby service pinned to rspec 2.x or 2.99 — typically Rails 3.2 apps
that cannot upgrade to rspec-rails 3.x without also upgrading Rails (e.g. orders).

**Not fixable by upgrading pact 1.x:** The no-op is caused by rspec, not pact. Even pact 1.67.5
(the latest 1.x release) exhibits the same behaviour. Upgrading within 1.x does not help.

**Upgrade to pact 2.x is blocked by Ruby version:** pact 2.x requires `rspec ~> 3.0` AND
`zeitwerk ~> 2.3`. Zeitwerk requires Ruby >= 2.5, so Ruby 2.4.6 services cannot use pact 2.x.
The `ffi = 1.9.18` lock is NOT the blocker — pact 2.x uses `pact-ffi` (a Rust FFI bridge),
not the `ffi` gem.

**Fix:** Publish via a `curl` POST to the broker's `pb:publish-verification-results` HAL link.
No pact-cli Docker image or Ruby 3.x container required:

```bash
# Run verification; capture exit code
bundle exec ruby script/pact/run_provider_verification.rb
PACT_SUCCESS=$?

# Fetch the publish URL from the pact HAL links
RESULT_URL=$(curl -su "$PACT_BROKER_USERNAME:$PACT_BROKER_PASSWORD" \
  "$PACT_URL" | jq -r '._links["pb:publish-verification-results"].href')

# POST result — always, including on verification failure
SUCCESS_BOOL=$([ $PACT_SUCCESS -eq 0 ] && echo true || echo false)
curl -su "$PACT_BROKER_USERNAME:$PACT_BROKER_PASSWORD" \
  -X POST "$RESULT_URL" \
  -H 'Content-Type: application/json' \
  -d "{\"success\": $SUCCESS_BOOL, \"providerApplicationVersion\": \"$GIT_COMMIT\"}"
```

In GHA, the publish step must use `if: always()` so a verification failure is recorded in
the broker rather than silently missing.

**Concrete example (orders, 2026-04-24):** `publish_verification_results ENV['CI'] == 'true'`
is present in `spec/contracts/pact_helper.rb` but never fires. Verification results are
published via curl POST in the GHA workflow (QAT-535).

---

### `enable_pending` and WIP pacts are unavailable on pact 1.x — use `continue-on-error` as a substitute

`enable_pending: true`, `include_wip_pacts_since`, and `consumer_version_selectors` are all
pact 2.x options. They do not exist in pact 1.x. A Ruby 2.4 service locked to pact 1.x has
no native way to prevent provider CI from failing when a new consumer pact is published with
unverified interactions.

**What the broker does without `enable_pending`:** The pact broker still tracks pending state
internally — a pact is marked pending until the provider verifies it successfully at least
once. But without `enable_pending: true` on the client, the provider ignores that state
entirely. Every verification failure breaks CI, whether the interaction is new or not.

**Why upgrade is blocked:** `enable_pending` requires pact 2.x. Pact 2.x depends on
`zeitwerk ~> 2.3` (Ruby >= 2.5) and `rspec ~> 3.0`. Ruby 2.4 services cannot satisfy either.

**pact-cli Docker is not a workaround:** The Rust-based pact-cli binary supports
`--enable-pending`, but it cannot run Ruby provider state handlers. Provider states defined
in `spec/contracts/provider_states_for_gapi.rb` are Ruby code that must execute inside the
Rails process. Delegating verification to pact-cli would require rewriting all states as
external HTTP stubs — a full reimplementation.

**Recommended substitute:** Use `continue-on-error: true` on the GHA verification step.
This prevents CI failures while still recording the verification result in the broker:

```yaml
- name: Run provider verification
  id: verify
  continue-on-error: true
  run: bundle exec ruby script/pact/run_provider_verification.rb

- name: Publish verification result
  if: always()
  env:
    PACT_SUCCESS: ${{ steps.verify.outcome == 'success' && 'true' || 'false' }}
  run: |
    RESULT_URL=$(curl -su "$PACT_BROKER_USERNAME:$PACT_BROKER_PASSWORD" \
      "$PACT_URL" | jq -r '._links["pb:publish-verification-results"].href')
    curl -su "$PACT_BROKER_USERNAME:$PACT_BROKER_PASSWORD" \
      -X POST "$RESULT_URL" \
      -H 'Content-Type: application/json' \
      -d "{\"success\": $PACT_SUCCESS, \"providerApplicationVersion\": \"$GIT_COMMIT\"}"
```

Risks: `continue-on-error` is a blunt instrument — it suppresses ALL verification failures,
not just pending interactions. A genuine regression introduced by the consumer would also pass
CI silently. The real gate is `can-i-deploy` (configured separately). Remove
`continue-on-error` only when: (a) all interactions pass, AND (b) `can-i-deploy` is blocking.

**Concrete example (orders, 2026-04-24):** POST /v2/users/:id/orders returns 200 but the
GAPI pact expects 201. With no `enable_pending`, this failure would block every deploy once
`can-i-deploy` becomes a hard gate. Mitigation: `continue-on-error: true` on verification
while teams align on the status code. Tracked in QAT-520.

---

### `--tag-with-git-branch` is legacy — use `--branch`

`--tag-with-git-branch` is a deprecated flag from the old tagging-based deployment tracking.
The modern equivalent is `--branch`, which wires into the broker's branch-based Pact Flow.

Marking `--tag-with-git-branch` as a ✅ requirement in a setup audit is a bug — it indicates
the old pattern, not the modern one. (Fixed in `pact:review` skill, PR #30 on QA/claude-hub.)

---

### `--auto-detect-version-properties` sets `--branch` but NOT `--tag` — pact 1.x providers need both

`--auto-detect-version-properties` (pact-cli GitHub Actions mode) automatically sets:
- `--consumer-app-version` from `GITHUB_SHA`
- `--branch` from `GITHUB_HEAD_REF` or `GITHUB_REF_NAME`
- Build URL from `GITHUB_SERVER_URL`, `GITHUB_REPOSITORY`, `GITHUB_RUN_ID`

It does NOT set `--tag`. This is irrelevant for pact 2.x providers, which use `consumer_version_selectors` and the `mainBranch: true` selector (which reads `--branch`). But for pact 1.x providers (Ruby < 2.5) that cannot use `consumer_version_selectors`, the only available mechanism is `consumer_version_tags` — which requires the consumer to have published with `--tag <branch>`.

**Symptom:** Provider uses `consumer_version_tags ['master']` but verification still fetches pacts from all branches, including WIP branches, because the consumer never published with a tag.

**Fix:** Add `--tag ${GITHUB_REF_NAME}` explicitly alongside `--auto-detect-version-properties`:

```yaml
- name: Publish pacts
  run: |
    docker run --rm \
      -e GITHUB_REF_NAME \
      ... (other env vars) \
      pactfoundation/pact-cli:latest \
      publish /pacts \
      --auto-detect-version-properties \
      --tag ${GITHUB_REF_NAME}
```

Both flags coexist without conflict: `--branch` feeds pact-broker 2.x features, `--tag` feeds pact 1.x `consumer_version_tags`.

**Concrete example (GAPI, 2026-04-24):** GAPI published with `--auto-detect-version-properties` only. After `--tag ${GITHUB_REF_NAME}` was added (QAT-517), the orders `consumer_version_tags ['master']` could filter to master-only pacts.

---

### Consumer pact status codes should match actual API behavior, not REST conventions

A common mistake when writing consumer pact tests: developers write interactions based on what they think the API should return (REST convention) rather than what it actually returns.

**Symptom:** Provider verification fails with a status code mismatch even though the interaction has been working in production. Example: pact expects 201, controller returns 200.

**Why it happens:** The developer writing the consumer test assumed "POST creates a resource → should return 201 Created" without verifying against the real endpoint. The provider's framework or base controller defaults to a different code (e.g., Rails' `render_response` defaults to 200).

**Impact:** Provider verification fails on every run until someone investigates. If `enable_pending` is not available (pact 1.x), this blocks CI even for interactions that have worked correctly in production for years.

**Fix:** Always verify the actual HTTP status returned by the real endpoint before writing the pact interaction. Use the real endpoint or server logs, not REST theory.

**Important distinction:** Changing the provider's status code to match "what REST says it should be" is dangerous for existing APIs. A 200 → 201 change in a production endpoint can silently break consumers that pattern-match on the status code. Fix the pact to match reality, not the other way around.

**Concrete example (GAPI → orders, 2026-04-24):** `OrdersConsumerPactTest.java` was written with `.status(201)` for POST /v2/users/:id/orders. The `orders` controller has always returned 200 (base_controller.rb defaults to `options[:status] || 200`). The pact was updated to `.status(200)` in QAT-516. Changing the production endpoint was rejected as too risky.

---

### `deployedOrReleased` absent → `can-i-deploy` passes silently (not fails)

When no `deployedOrReleased` version selector is configured, the Pact broker has no deployed
versions to compare against — so `can-i-deploy` returns success with a warning, not a failure.

This is counter-intuitive: a missing configuration makes the gate appear green, hiding the
fact that deployment tracking is not in place. A service that has never recorded a deployment
will always pass `can-i-deploy` until a `deployedOrReleased` selector is configured.

---

### Missing required headers in consumer pact → NPE in provider

If a provider method requires a header (e.g. via `@HeaderParam`), the consumer pact must
include that header in the interaction. If it's absent, the provider verification passes
locally (the mock doesn't enforce it) but fails in CI when the real implementation runs.

**Example (GAPI → TPIS, 2026-03-25):** `PricingClient.getDynamicPrices()` requires a
non-null `acceptLanguage` populated from `@HeaderParam("Accept-Language")`.
Missing it caused `NullPointerException: accept language is required` and a 400 response.

Pattern: when provider tests fail with NPE on a field that "should be there", check
whether the consumer pact includes the corresponding header.

---

## CI/CD

### Webhook 401/422 does not block pipelines while `can-i-deploy` is non-blocking

A failing webhook (401 expired PAT, 422 wrong body format) means the provider CI is never
triggered. The verification result stays `unknown` in the broker. But if `can-i-deploy` runs
with `continue-on-error: true`, it passes on `unknown` — the pipeline appears green.

This creates a silent failure mode: broken webhooks are invisible in CI output. The only way
to detect them is to query the broker directly (`/webhooks/{uuid}/execute`) or notice that
provider verifications stopped appearing in the broker UI.

**Concrete example (2026-04-15):** GAPI→TPIS webhook has been returning 401 (expired PAT)
for months. GAPI pipelines never flagged it because `can-i-deploy` is non-blocking. The
webhook was discovered broken only during a manual audit.

**Risk:** When Phase 6 promotes `can-i-deploy` to a hard gate, all currently broken
webhooks will immediately start blocking deploys. Fix all webhook issues before enabling
the hard gate. Tracked in QAT-484 (PAT rotation) and webhooks.md (fix list).

---

### Break-glass for `can-i-deploy` gate is not yet defined — must be agreed before Phase 6

`can-i-deploy` runs today with `continue-on-error: true` in the GAPI CI workflow, so it is
non-blocking. Deploybot does not see it as a failure.

When Phase 6 promotes it to a hard gate, there is no documented procedure for bypassing it
in an emergency. This was raised by @zblut in PR review (QAT-421):
https://github.yourcompany.com/sox-inscope/api-lazlo-sox/pull/2571#discussion_r1753795

Options agreed so far:
1. Re-add `continue-on-error: true` via a short-lived PR and revert after the emergency deploy.
2. Use the Pact Broker API or UI to manually mark a verification as passed (override feature).
3. Require explicit QA Tribe approval before disabling the gate.

**The break-glass procedure must be documented and team-aligned before `can-i-deploy` becomes
blocking.** Tracked in QAT-481.

---

### `deploy.config_key` — not `deploy.kube_cluster` — is the correct Pact environment value

In the Deploybot webhook payload, `deploy.config_key` is the unique target name
(e.g. `staging-us-central1`). `deploy.kube_cluster` is NOT unique per deploy target.

Using `kube_cluster` causes environment collisions in the Pact broker when multiple
services share a cluster. Validated in QAT-400. (This was suggested in PR review by
c-jmaciag — response documented in QAT-377.)

---

### Full SHA resolution in GHA: checkout without `ref` + `fetch-depth: 0`

When a `workflow_dispatch` receives a short SHA (7 chars), resolving it to the full
40-char SHA requires the full git history:

```yaml
- uses: actions/checkout@v4
  # no `ref:` — defaults to the triggering SHA
  with:
    fetch-depth: 0

- name: Resolve full SHA
  run: echo "FULL_SHA=$(git rev-parse ${{ github.event.inputs.short_sha }})" >> $GITHUB_ENV
```

Without `fetch-depth: 0`, git cannot resolve short SHAs that are not in the shallow clone.

---

### GHE org-to-org actions: no allowlist needed within the same instance

GitHub Enterprise (GHE) actions can call actions from any org within the same GHE instance
without any allowlisting. Allowlisting is only required for GitHub Cloud (SaaS, github.com).

`QA/pact-broker-actions` calling actions in `sox-inscope` repos works out of the box on
`github.yourcompany.com`. (CICD-5133 — ASN allowlist entry was created but is not needed
for GHE-to-GHE; only required if crossing to/from github.com.)

---

## Webhooks

### Global TEST webhook creates false-positive "success" status for all integrations

The Pact Broker has a global webhook `_mhkYvACOI6JaGQEc_xZtQ` with no consumer/provider
filter: it fires for every pact published by any service. Its target is `QA/gha-playground`
(a sandbox repo), not any real provider CI.

**Symptom:** A new integration shows "successful" webhook status in the broker UI
(`/pacts/provider/{p}/consumer/{c}/webhooks/status`) immediately after the first pact is
published, even though no dedicated webhook for that pair exists.

**Why it happens:** The global webhook fires on `contract_content_changed` and
`contract_published` for every pair. Its PAT (c-pgoncalves, valid until 2027-03-06)
returns 204 from gha-playground. The broker records this as success for the pair.

**How to confirm:** Check the `pb:webhook` link in each triggered webhook entry.
If it points to `_mhkYvACOI6JaGQEc_xZtQ`, the "success" is from the TEST webhook,
not from real provider CI. Real provider CI webhooks have 1:1 UUIDs listed in
`webhooks.md` (Ha8UTK7, XqmqAfAR, _xum9HvmH for GAPI→TPIS, BRS→TPIS, BRS→VIS).

**Risk:** Teams onboarding a new integration may see "success" in the webhook status
and conclude the provider CI is properly wired, when only the test webhook fired.

**Mitigation (applied 2026-04-24):**
- `_mhkYvACOI6JaGQEc_xZtQ` disabled via `PUT enabled: false`. No longer fires automatically.
  `/execute` still works for manual testing. Re-enable only when explicitly needed for a
  specific test run, then disable again.
- Always verify the webhook UUID in the status response, not just the HTTP status.
- Note: Option B (scope to non-existent consumer) is not supported — the broker validates
  that consumer names must match existing pacticipants.

**Observed:** 2026-04-24 for GAPI→orders pair (QAT-525). Status showed 2 successful
triggers; both were from `_mhkYvACOI6JaGQEc_xZtQ` targeting gha-playground.

---

### GHE API URL must use `github.yourcompany.com/api/v3/`, not `api.github.yourcompany.com/`

**Symptom:** Webhook creation fails with `{"errors": {"request.url": ["host must be in the whitelist \"github.yourcompany.com\", \"github.com\""]}}`.

**Why it happens:** The Pact Broker has a URL whitelist for webhook targets. The GHE API is accessible at `github.yourcompany.com/api/v3/` but developers familiar with GitHub.com expect the API base to be `api.github.yourcompany.com` (analogous to `api.github.com`). The `api.github.yourcompany.com` subdomain is not in the broker's whitelist.

**Correct URL format for GHE webhook targets:**
```
https://github.yourcompany.com/api/v3/repos/{org}/{repo}/actions/workflows/{workflow-file}/dispatches
```

**Incorrect (rejected by broker):**
```
https://api.github.yourcompany.com/repos/{org}/{repo}/actions/workflows/{workflow-file}/dispatches
```

All existing working webhooks (Ha8UTK7, XqmqAfAR, _xum9HvmH, DjSyI) use the `github.yourcompany.com/api/v3/` format. Check any existing webhook via `GET /webhooks/{uuid}` to confirm the pattern before creating new ones.

**Observed:** 2026-04-25 when creating the GAPI→orders webhook (QAT-525).

---

## Architecture

### `contract-testing/` subdirs are symlinks — commits go to the actual service repos

The contract-testing coordination hub contains symlinks to each service repo
(`api-lazlo-sox/`, `tpis/`, `vis/`, `brs/`). Any git operations (branch, commit, push)
must be done inside the actual service repo or they will appear to work but target the
wrong repo.

The coordination hub tracks only its own files (CONTEXT.md, ROADMAP.md, PROJECT_STATUS.md,
docs/). Never commit service code there.
