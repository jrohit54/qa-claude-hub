---
name: scaffold
description: This skill should be used when the user asks to "add contract tests", "set up pact", "generate pact boilerplate", "scaffold contract testing", "create pact tests", "get started with contract testing", "implement consumer pact tests", "implement provider pact verification", "onboard to contract testing", "what do I need to add pact to my service", or "how do I write a pact test". NOT for auditing existing setup (use /pact:review), NOT for broker operations like publish/can-i-deploy/record-deployment (use /pact:pact), NOT for broker infrastructure changes (use /pact:infra).
allowed-tools: Read, Write, Bash, Glob, Grep
user-invocable: true
---

# Pact Scaffold — Zero to Contract Testing Nirvana

Guides a Backend engineer from zero Pact knowledge to working contract tests, generated directly into their service repo, with a clear path to full Pact Nirvana.

**Type: Guided.** Follow phases in order. Always start with Phase 0 (orientation) — engineers without Pact context need it even when they think they don't. Validate at each phase before moving forward.

---

## Philosophy: Meet the Engineer Where They Are, Aim for Nirvana

Most Backend engineers arrive here knowing they need contract tests but not knowing what that means or where to start. This skill does three things:

1. **Explains** concepts with concrete YourCompany examples before writing a line of code
2. **Generates** working test files tailored to the service, stack, and role
3. **Validates** each step before moving forward — no invisible failures, no "trust me it worked"

**The target state is Pact Nirvana:** consumer tests → publish → webhook → provider verify → can-i-deploy → deploy → record-deployment. This skill generates the foundations and tracks progress toward every step.

Every phase ends with a validation command and a clear signal: proceed or fix.

---

## When to Use

✅ Starting contract testing for a service with no existing Pact setup
✅ Adding consumer tests to a service that only has provider verification
✅ Adding provider verification to a service that only has consumer tests
✅ Generating a working test file to extend with real interactions

❌ NOT for auditing an existing setup — use `/pact:review`
❌ NOT for broker operations (publish, can-i-deploy, record-deployment) — use `/pact:pact`
❌ NOT for broker infrastructure changes — use `/pact:infra`

---

## Phase 0: Orient — Consumer, Provider, and Pact Nirvana

Before writing any code, orient the engineer. Do not skip this even if they "already know" — the concrete YourCompany examples prevent common mistakes.

### Consumer vs Provider

At YourCompany, **GAPI** calls **TPIS** to check product availability.

- **GAPI is the consumer**: it calls TPIS's API. If TPIS changes its response format, GAPI breaks.
- **TPIS is the provider**: it owns the API. It must not change its contract in ways that break GAPI.

A **consumer pact test** captures exactly what GAPI expects from TPIS — the request shape, response fields, and status codes — as a JSON file called a "pact". If TPIS ever changes its response in a way that breaks GAPI's expectations, the contract test fails before deployment, not in production.

**To decide your role — ask:**
- Does your service **call** another service? You are a **consumer**. You write consumer tests.
- Does your service **receive** calls from other services? You are a **provider**. You write provider verification tests.
- Most services at your company are **both** — GAPI is a consumer (calls TPIS, VIS) and will eventually be a provider too.

### What is Pact Nirvana?

Pact Nirvana is the fully automated state where the contract is enforced end-to-end:

| Step | What happens | Who does it |
|------|-------------|-------------|
| 1 | Consumer writes tests → pact file generated | Consumer engineer |
| 2 | Pact published to broker with branch + SHA version | Consumer CI |
| 3 | Webhook fires → provider CI runs targeted verification | Automated |
| 4 | Provider verifies pact + publishes results | Provider CI |
| 5 | can-i-deploy gate blocks deployment if contract broken | Consumer CI |
| 6 | record-deployment records which version is deployed where | Both CI pipelines |
| 7 | consumerVersionSelectors cover main branch + deployed versions | Provider config |
| 8 | Pending + WIP pacts enabled — new pacts don't block provider CI | Provider config |

**All 8 = Nirvana. BRS (breakage-reduction-service) is the reference implementation at your company.**

After orientating the engineer, ask:
> "Quick check before we start: is your service calling another service (consumer), being called by another service (provider), or both?"

---

## Phase 1: Stack Detection and Service Discovery

> **Tip:** If you haven't run `/pact:assess` yet, consider running it first — it identifies which Nirvana steps are achievable on your stack before you start generating files. This prevents scaffolding for steps that your pact library version cannot support. `/pact:assess` is read-only and takes 2-3 minutes.

### 1.1 — Detect stack automatically

Run from the root of the engineer's repo:

```bash
SKILL_BASE_DIR=$(ls -d ~/.claude/plugins/cache/*/pact/*/skills/scaffold 2>/dev/null | sort -V | tail -1)
bash "${SKILL_BASE_DIR}/scripts/detect-stack.sh"
```

The script outputs: `STACK`, `FRAMEWORK`, `TEST_DIR`, `HAS_PACT`, `JAVA_BASE_PACKAGE`, `EXISTING_PACT_FILES`.

If detection fails (STACK=unknown), ask the engineer directly.

### 1.1b — Interpret detection results

After running the detector, interpret the output before proceeding:

| Output | Meaning | Action |
|--------|---------|--------|
| `HAS_PACT=false` | No Pact dependency found | Generate full setup from scratch |
| `HAS_PACT=true` + `EXISTING_PACT_FILES=` | Dependency present but no test files | Generate test files only |
| `HAS_PACT=true` + `EXISTING_PACT_FILES=...` | Partial setup exists | Read existing files first; generate only what's missing; never overwrite working tests |
| `JAVA_BASE_PACKAGE=com.yourcompany.spaceman` | Detected 3-segment prefix | Use as the `{YOUR_PACKAGE}` base when generating tests |

If `EXISTING_PACT_FILES` is not empty, read the listed files before generating anything:
```bash
# Read each existing file to understand current state
```
Then summarize for the engineer: what's already there, what role it plays (consumer/provider), and what's missing.

### 1.2 — Gather service information

Ask the following. Ask all at once — don't spread across multiple messages:

1. **Service name**: "What is your service's name as it should appear in the Pact Broker? (e.g. `third-party-inventory-service` or `tpis`)"
   - This is the identifier used in can-i-deploy, webhooks, and the broker UI. Use the canonical service name, not an alias.

2. **Role**: "Is this service a consumer (it calls another service), a provider (it receives calls), or both?"

3. **If consumer**: "Which service(s) do you call? And which endpoints do you use? List as: `METHOD /path/to/endpoint` — one per line."

4. **If provider**: "Which services call you? (Check with the QA team if unsure — they have the integration map.)"

5. **Java only**: "What is your Java package for test files? (e.g. `com.yourcompany.tpis`)" — if not auto-detected.

---

## Phase 2: Generate Test Files

Based on the detected stack and gathered info, read the appropriate template and write the filled-in file.

### Template locations (read with the Read tool)

- Java consumer: `{SKILL_BASE_DIR}/assets/java/ConsumerPactTest.java`
- Java provider: `{SKILL_BASE_DIR}/assets/java/ProviderPactVerificationTest.java`
- Ruby consumer: `{SKILL_BASE_DIR}/assets/ruby/consumer_pact_spec.rb`
- Ruby provider: `{SKILL_BASE_DIR}/assets/ruby/pact_helper.rb`
- Node.js consumer: `{SKILL_BASE_DIR}/assets/nodejs/consumer.pact.spec.ts`
- Node.js provider: `{SKILL_BASE_DIR}/assets/nodejs/provider.pact.spec.ts`
- CI consumer: `{SKILL_BASE_DIR}/assets/ci/consumer-contract-tests.yml`
- CI provider: `{SKILL_BASE_DIR}/assets/ci/provider-contract-tests.yml`
- Java dependencies: `{SKILL_BASE_DIR}/assets/java/pom-dependencies.xml`
- Node.js dependencies: `{SKILL_BASE_DIR}/assets/nodejs/package-dependencies.json`

### Placeholder substitution

Before writing, replace ALL placeholders:

| Placeholder | Replace with |
|-------------|-------------|
| `{YOUR_PACKAGE}` | Java package (e.g. `com.yourcompany.tpis`) |
| `{CONSUMER_NAME}` | Canonical consumer service name (e.g. `api-lazlo-sox`) |
| `{PROVIDER_NAME}` | Canonical provider service name (e.g. `third-party-inventory-service`) |
| `{PROVIDER_NAME_SYMBOL}` | Ruby symbol form (e.g. `third_party_inventory_service`) |
| `{PROVIDER_NAME_SNAKE}` | snake_case form (e.g. `third_party_inventory_service`) — Ruby and Node.js |
| `{CONSUMER_NAME_SNAKE}` | snake_case form (e.g. `api_lazlo_sox`) — Ruby and Node.js |
| `{RESOURCE_NAME}` | The primary resource (e.g. `availability`, `product`) |
| `{RESOURCE_NAME_PASCAL}` | PascalCase (e.g. `Availability`) |
| `{RESOURCE_NAME_SNAKE}` | snake_case (e.g. `availability`) |
| `{RESOURCE_ID}` | Example ID value (e.g. `option-123`) |
| `{RESOURCE_PATH}` | URL path segment (e.g. `availability`) |
| `{MODULE}` | Maven module name (e.g. `tpis`) — Java only |
| `{MOCK_PORT}` | Free port number for Ruby mock (e.g. `1234`) — Ruby only |
| `{SERVICE_NAME}` | Service name in CI workflow env |
| `{PROVIDER_PORT}` | Port the provider app listens on during tests (e.g. `3000`) — Node.js only |

### Target file paths

**Java:**
- Consumer: `src/test/java/{package/path}/pact/{ConsumerName}Pact{ProviderName}Test.java`
- Provider: `src/test/java/{package/path}/pact/{ProviderName}PactVerificationTest.java`

**Ruby:**
- Consumer: `spec/pact/{consumer_name_snake}_pact_{provider_name_snake}_spec.rb`
- Provider: `spec/service_consumers/pact_helper.rb`

**Node.js / TypeScript:**
- Consumer: `src/pact/{consumer_name_snake}.pact.spec.ts`
- Provider: `src/pact/{provider_name_snake}.pact.provider.spec.ts`

**CI:**
- Both: `.github/workflows/contract_tests.yml`

Use the Write tool to create the files. If a file already exists at the target path, show the diff and ask before overwriting.

### After writing each file

Immediately show:
1. The full path where the file was written
2. A summary of the TODOs the engineer still needs to complete (extract from the template comments)
3. The command to run it

---

## Phase 3: Dependencies Check

Before running the tests, verify the Pact library is declared as a dependency.

**Java:** Search `pom.xml` for `au.com.dius.pact`:
```bash
grep -i "au.com.dius.pact" pom.xml || echo "NOT FOUND"
```

If missing, show the relevant snippet from `{SKILL_BASE_DIR}/assets/java/pom-dependencies.xml` and say:
> "Add the relevant dependencies to your pom.xml before running the tests. See above for the correct version and configuration."

**Ruby:** Search `Gemfile` for `pact`:
```bash
grep -i "pact" Gemfile || echo "NOT FOUND"
```

If missing:
> "Add `gem 'pact', '~> 1.64'` to your `Gemfile` group :test block, then run `bundle install`."

**Node.js:** Search `package.json` for `@pact-foundation/pact`:
```bash
grep -i "pact-foundation" package.json || echo "NOT FOUND"
```

If missing, show the relevant snippet from `{SKILL_BASE_DIR}/assets/nodejs/package-dependencies.json` and say:
> "Add `@pact-foundation/pact` to devDependencies and set `testTimeout: 30000` in your Jest config, then run `npm install`."

For detailed setup, refer to `references/java-guide.md`, `references/ruby-guide.md`, or `references/nodejs-guide.md` as appropriate.

---

## Phase 4: Validate — Run Tests and Check Output

Guide the engineer to run the generated tests. Do not assume it worked — validate the output.

### Consumer validation

**Java:**
```bash
# Run from the project root — adjust -pl to your module
mvn test -Dtest='*Pact*' -pl {module}
```

**Ruby:**
```bash
bundle exec rspec spec/pact/
```

After the tests run, check that pact files were generated:

**Java:**
```bash
ls -la target/pacts/
cat target/pacts/{Consumer}-{Provider}.json
```

**Ruby:**
```bash
ls -la spec/pacts/
cat spec/pacts/{Consumer}-{Provider}.json
```

**Success:** pact file exists and contains `"interactions": [...]` with at least one interaction.

**If tests fail:** read the error carefully with the engineer. Common issues are in `references/java-guide.md#common-errors` and `references/ruby-guide.md#common-errors`. Do not proceed to the next phase until the tests pass and pact files are generated.

### Provider validation

**Java:**
```bash
# Set credentials first
export PACT_BROKER_USERNAME=$(op read "op://vgqmyqubm2vck2s44uqi5xadny/Pact Broker - Write Auth/username")
export PACT_BROKER_PASSWORD=$(op read "op://vgqmyqubm2vck2s44uqi5xadny/Pact Broker - Write Auth/password")
export GIT_COMMIT=$(git rev-parse HEAD)
export GIT_BRANCH=$(git branch --show-current)

# Run verification (note: publishResults disabled locally by the template)
mvn verify -Dtest='{ProviderName}PactVerificationTest' -pl {module}
```

**Ruby:**
```bash
export PACT_BROKER_USERNAME=...
export GIT_COMMIT=$(git rev-parse HEAD)
export GIT_BRANCH=$(git branch --show-current)
bundle exec rake pact:verify
```

**Success:** "X interactions, 0 failures" in the output.

**If @State errors appear:** "No state handler found for state: X" — the template includes the state pattern but the engineer needs to implement it. Show them the specific state name and the pattern from the template.

---

## Phase 5: CI Pipeline

### 5.0 — Discover existing CI configuration (before generating)

Read the repo's existing workflows before generating the CI file. This surfaces the runner label and Docker image the service already uses so the contract test CI matches the rest of the project.

```bash
# List existing workflows
ls .github/workflows/

# Find runner labels and Docker images already in use
grep -r "runs-on:" .github/workflows/
grep -r "docker.yourcompany.com" .github/workflows/
grep -r "container:" .github/workflows/
```

Use the **same runner label and Docker image** found in existing workflows. Do not use generic defaults if the repo already declares them. If no workflows exist yet, use `ubuntu-latest` and leave image TODOs for the engineer.

If `grpn` is available and no image is found, query deployment documentation:
```
grpn:query → node scripts/query-docs.mjs doc {service} deployment
```
This often surfaces the Docker image and runner used in the service's main CI.

If `grpn` is not installed, prompt the engineer to install it before continuing this phase:
```bash
# Add the marketplace first (one-time setup)
/plugin marketplace add https://github.yourcompany.com/ai-foundry/claude-marketplace.git
/plugin install grpn@qa-marketplace
```

### 5.1 — Generate and place the workflow file

Read the appropriate CI template from `{SKILL_BASE_DIR}/assets/ci/` and write the filled-in version to `.github/workflows/contract_tests.yml`. Fill in `{SERVICE_NAME}` and uncomment the correct `container:` block based on the stack and the image found in step 5.0.

Key things to cover after generating:

1. **Secrets setup**: "You need two repository secrets: `PACT_BROKER_USERNAME` and `PACT_BROKER_PASSWORD`. Get the values from 1Password (vault: B2B/Backend QA Squad). Add them at: repo Settings → Secrets and variables → Actions."

2. **Fork PR setting**: "One more setting needed for fork PRs — go to: Settings → Actions → General → Fork pull request workflows → enable 'Send secrets and variables to workflows from fork pull requests'. Without this, fork PRs fail with `Invalid pact authentication specified`."

3. **Call from ci.yml**: Show how to add the `workflow_call` invocation to the existing `ci.yml`.

4. **Provider webhook registration** (providers only): "The provider workflow supports being triggered by the Pact Broker via `workflow_dispatch`. After your first deployment, use `/pact:pact` to register the webhook — the broker will then auto-trigger verification whenever a consumer publishes a new pact. See `assets/ci/webhook-setup.sh` for the command."

5. **record-deployment location**: "Record-deployment runs after your deploy step, not here. When you have a deploy workflow, add it there using the `QA/pact-broker-actions/record-deployment@v1` action."

---

## Phase 6: Nirvana Audit

After phases 1-5 are complete, run a quick Nirvana audit using the checklist in `references/nirvana-checklist.md`. Show the engineer their current status:

```
Pact Nirvana Progress — {ServiceName}

✅ Step 1: Consumer tests written and passing
✅ Step 2: Published to broker with branch + SHA        (needs CI to confirm)
✅ Step 3: Verification results published               (needs CI to confirm)
✅ Step 4: consumerVersionSelectors: mainBranch + deployedOrReleased
✅ Step 5: Pending + WIP pacts enabled
⏳ Step 6: Webhook configured                           → ask QA team (/pact:pact)
⏳ Step 7: can-i-deploy blocking in CI                  → after first successful publish
⏳ Step 8: record-deployment in deploy workflow         → add after first deployment
```

Then say:
> "Steps 1-5 are done in your repo. Steps 6-8 complete the automation loop. Use `/pact:pact` to configure the webhook with the QA team. Once you've deployed once and recorded the deployment, can-i-deploy will have version data to work with."

---

## Anti-Patterns

### Using exact values instead of type matchers

**Symptom:** Consumer test uses `"id": "specific-value-123"` instead of a type matcher.

**Problem:** The contract becomes a test of the data, not the API shape. Any change to the test data (database refresh, test reset) breaks the pact file and forces a republish. The contract should describe what fields exist and their types, not specific values.

**Solution:** Use `stringType("id", "example-id")` in Java or `Pact::SomethingLike.new('example-id')` in Ruby. The "example" value is used to generate the mock response — it doesn't need to be a real ID.

---

### Missing required headers in consumer interactions

**Symptom:** Consumer test passes and generates a pact file. Provider verification fails at runtime with a NullPointerException or 422 error.

**Problem:** The provider endpoint requires headers (e.g. `Accept-Language`, `X-YourCompanyId`) that the consumer test didn't include. The pact file omits those headers, so the mock server doesn't require them, the test passes, but the real provider fails.

**Solution:** Look at the provider endpoint's `@HeaderParam` annotations (Java) or `request.headers[]` reads (Ruby). Include ALL required headers in the consumer interaction's `.with(headers: {...})`.

---

### Publishing verification results from a local run

**Symptom:** A developer runs the provider verification locally. The broker shows a "passing" verification from a non-CI environment. Subsequent CI runs fail and the state is confusing.

**Problem:** Local runs use a local environment setup that may differ from CI. Publishing results from local runs pollutes the broker's history and can falsely green-light deployments.

**Solution:** The generated templates disable `publishVerificationResults` when `CI` env var is not set. Never remove that check. Run locally to debug, let CI publish results.

---

### Skipping can-i-deploy because "we know the contract is fine"

**Symptom:** Developer removes or comments out the can-i-deploy step because it's blocking a deployment and "the contract hasn't changed."

**Problem:** The broker knows more than the developer does. A consumer on a different team may have published a pact you haven't verified yet. Bypassing can-i-deploy defeats the entire purpose of contract testing.

**Solution:** If can-i-deploy is failing, diagnose it with `/pact:pact`. Do not bypass it. If there's a genuine emergency, use the break-glass procedure (ask QA team) — do not remove the step.

---

### Unexpected CI failures after scaffold-generated workflows

**Symptom:** The generated contract test CI fails with errors the scaffold didn't predict — wrong runner, Docker image pull failure, missing Artifactory auth, or network errors reaching internal services.

**Problem:** Scaffold templates use safe defaults (`ubuntu-latest`, generic image TODOs) because they don't know the service's specific CI setup at generation time. The service may need a specific runner, a team-specific Docker image, or network configuration that the template couldn't infer. Leaving the defaults in breaks the first CI run silently.

**Solution — use grpn to find the right values:**
```
# Find deployment documentation for this service
grpn:query → node scripts/query-docs.mjs doc {service} deployment

# Find what runner and images other services in the same team use
grpn:query → node scripts/query-docs.mjs team {team-name}
```
Look at similar services' CI workflows in the monorepo. The runner label and Docker image are almost always the same across services owned by the same team. Once the right values are found, update `runs-on:` and `container: image:` in the generated workflow.

---

## Variation Guidance

Adapt the output based on context:

- **Consumer only:** skip provider verification template, focus on consumer tests + publish CI step
- **Provider only:** skip consumer test template, focus on verification test + @State handlers + webhook setup
- **Both roles:** generate all files; explain they're independent — consumer tests live in one directory, provider verification in another
- **Already has partial Pact setup:** read existing files first, generate only what's missing, don't overwrite working tests
- **Dropwizard app (Java):** use `DropwizardAppExtension` in the provider target setup, not `HttpTestTarget` with a hardcoded port
- **Rails app (Ruby):** use `Rails.application` as the rack app in pact_helper.rb
- **Node.js / TypeScript:** remind the engineer to add `--runInBand` to the jest command — parallel workers bind to the same mock server port and fail intermittently; also remind them to set `testTimeout: 30000` in Jest config or individual tests will time out waiting for the mock server to start

---

## References

| Resource | When to read |
|----------|-------------|
| `references/nirvana-checklist.md` | Phase 6 audit — full 8-step checklist with verification commands |
| `references/java-guide.md` | Java/JVM setup: dependencies, JUnit coexistence, auth pitfalls, Dropwizard setup |
| `references/ruby-guide.md` | Ruby setup: Gemfile, Rake tasks, Rails app integration, provider states |
| `references/nodejs-guide.md` | Node.js/TypeScript setup: npm config, Jest timeout, app startup, state handlers |
| `assets/java/ConsumerPactTest.java` | Java consumer template |
| `assets/java/ProviderPactVerificationTest.java` | Java provider template |
| `assets/java/pom-dependencies.xml` | Maven dependency snippet |
| `assets/ruby/consumer_pact_spec.rb` | Ruby consumer template |
| `assets/ruby/pact_helper.rb` | Ruby provider template |
| `assets/nodejs/consumer.pact.spec.ts` | Node.js/TypeScript consumer template |
| `assets/nodejs/provider.pact.spec.ts` | Node.js/TypeScript provider template |
| `assets/nodejs/package-dependencies.json` | npm dependency snippet |
| `assets/ci/consumer-contract-tests.yml` | GHA workflow — consumer (all stacks) |
| `assets/ci/provider-contract-tests.yml` | GHA workflow — provider (webhook-ready) |
| `assets/ci/webhook-setup.sh` | Script to register Pact Broker webhook for providers |

## Related Skills

| Skill | When to use |
|-------|-------------|
| `/pact:pact` | Any contract testing question, concept explanation, or broker operation |
| `/pact:review` | Formal 10-dimension audit of an existing setup |
| `/pact:health-report` | Company-wide health across all participants |
| `/pact:infra` | Pact Broker infrastructure changes |
