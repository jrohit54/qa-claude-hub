---
title: Pact Nirvana Checklist — YourCompany Reference
---

# Pact Nirvana at your company

Pact Nirvana is the state where contract testing is fully automated and provides
a reliable deployment safety net. Each step builds on the previous one.

The checklist below tracks what you need to reach full maturity.
Use it after `/pact:scaffold` to audit what's been set up vs what still needs to be done.

## The 8 Steps

### Step 1: Consumer tests written and passing

**What it means:** The consuming service has Pact consumer tests that generate pact JSON files.

**How to verify:**
```bash
# Java/Maven — run and check for generated pact files
mvn test -Dtest='*Pact*'
ls -la target/pacts/

# Ruby
bundle exec rspec spec/pact/
ls -la spec/pacts/
```

**Done when:** Pact files exist in `target/pacts/` (Java) or `spec/pacts/` (Ruby) after running tests.

**Common failure:** `No pact files found` — usually means the test class name doesn't match the pattern, or the tests are erroring before generating the file.

---

### Step 2: Pacts published to the broker with branch and SHA version

**What it means:** Pact files reach the Pact Broker, tagged with the git branch and identified by the commit SHA.

**Why both matter:**
- Branch allows provider to select pacts for the consumer's main branch (`{ main_branch: true }` selector).
- SHA version is what `can-i-deploy` and `record-deployment` track through environments.

**How to verify:** Check http://pact-broker.yourcompany.com — your service appears under the consumer tab with a version that looks like a SHA.

**Legacy flag to avoid:** `--tag-with-git-branch` — this is superseded by `--branch`. Using only the tag means `{ mainBranch: true }` selector on the provider side won't work.

**Done when:** Your service appears in the broker with a SHA version and a branch association.

---

### Step 3: Provider verification runs and results are published

**What it means:** The providing service fetches consumer pacts and verifies them. Results (pass/fail) are published back to the broker.

**Why it matters:** Without published results, `can-i-deploy` always returns false for the consumer — even if the contract is satisfied.

**How to verify:**
- Check the Pact Broker matrix: http://pact-broker.yourcompany.com/matrix
- Find your consumer/provider pair — it should show a green or red result, not "unverified".

**Done when:** The matrix shows a verification result (pass or fail) for your consumer-provider pair.

---

### Step 4: `consumerVersionSelectors` includes both `mainBranch` and `deployedOrReleased`

**What it means:** The provider's verification configuration selects the right consumer pacts to verify.

**Why both selectors matter:**
- `{ main_branch: true }` — verifies the consumer's latest main branch pact on every provider push. Catches breaking changes before they're deployed.
- `{ deployedOrReleased: true }` — verifies versions currently deployed to any environment. Catches breakages to what's live in production.

**Missing `deployedOrReleased`:** `can-i-deploy` silently passes (not fails) when no deployed version exists yet, then starts blocking once `record-deployment` records the first version. This is counter-intuitive — add the selector now so it works correctly from the first deployment.

**Done when:** Both selectors are in the provider's verification configuration.

---

### Step 5: Pending and WIP pacts enabled on the provider

**What it means:**
- **Pending pacts:** New consumer pacts don't fail provider CI until the provider has verified them once. Prevents consumer team from breaking provider's pipeline with a new contract.
- **WIP (Work In Progress) pacts:** Provider automatically picks up pacts it hasn't seen before and attempts to verify them.

**How to verify:** Check the provider's verification test configuration — `enablePending: true` and `includeWipPactsSince` set to a past date.

**Done when:** Both are configured.

---

### Step 6: Webhook configured (consumer publish triggers provider verification)

**What it means:** When the consumer publishes a new pact, the Pact Broker automatically triggers the provider's contract tests via a webhook.

**Why it matters:** Without a webhook, the provider only verifies pacts when their own CI runs. New consumer pacts sit unverified until the next provider push — which could be days. Consumers are blocked from deploying.

**Webhook pattern at your company:**
```
Consumer publishes pact → Pact Broker fires webhook →
  POST .../repos/{org}/{provider-repo}/actions/workflows/contract_tests.yml/dispatches
  body: { ref: "master", inputs: { PACT_URL: "${pactbroker.pactUrl}", PROVIDER_VERSION: "..." } }
```

**How to verify:** After publishing a pact, check the Pact Broker webhook log. A 204 response = working. A 401 = expired PAT. A 422 = malformed payload.

**Done when:** Webhook fires with 204 and provider CI runs targeted verification.

---

### Step 7: `can-i-deploy` gate is blocking in consumer CI

**What it means:** Before deploying, the consumer's CI checks whether the provider has verified the contract for the current version. If not, deployment is blocked.

**Why it matters:** This is the core safety net. Without a blocking gate, broken contracts reach production. The entire contract testing setup is only as strong as the can-i-deploy gate.

**YourCompany reference:** BRS is the reference implementation — `can-i-deploy` runs with `--retry-while-unknown=30` and no `continue-on-error`. This is the target for all consumer services.

**Done when:** `can-i-deploy` is in CI, blocking deployment, with no `continue-on-error: true`.

---

### Step 8: `record-deployment` runs after every deployment to every environment

**What it means:** After each successful deployment, the CI records which version is deployed to which environment in the Pact Broker.

**Why it matters:** Without recording deployments:
- The `{ deployedOrReleased: true }` selector has no data to work with.
- `can-i-deploy` with `--to-environment` cannot verify against deployed versions.
- The safety net has a blind spot for production.

**Important:** Use the `deploy.config_key` environment identifier — not `deploy.kube_cluster`. Services may share a cluster but should have separate environment entries.

**How to verify:** http://pact-broker.yourcompany.com/environments — your service version appears under the target environment.

**Done when:** Every deployment pipeline (staging, production) ends with `record-deployment`.

---

## Quick Audit Table

Use this table to check the current state of a service:

| Step | Check | Tool |
|------|-------|------|
| 1. Consumer tests | `ls target/pacts/*.json` or `ls spec/pacts/*.json` | Local run |
| 2. Published with branch + SHA | Broker UI → consumer tab | http://pact-broker.yourcompany.com |
| 3. Verification results published | Broker matrix → green/red (not "unverified") | /matrix |
| 4. Both selectors in provider config | Read verification test source | Code review |
| 5. Pending + WIP enabled | Read provider config | Code review |
| 6. Webhook firing 204 | Broker webhook log | Broker UI |
| 7. can-i-deploy blocking | Check CI workflow for `continue-on-error` | CI config |
| 8. record-deployment running | Check deploy workflow | CI config |

**All 8 steps = Pact Nirvana.** BRS is the current reference implementation — use it as the target.

---

## YourCompany Reference Services

| Service | Alias | Role | Nirvana Status |
|---------|-------|------|----------------|
| api-lazlo-sox | GAPI | Consumer | Steps 1-5 done; step 7 non-blocking (QAT-378) |
| third-party-inventory-service | TPIS | Provider | Steps 1-5 done; step 7 continue-on-error (QAT-378) |
| voucher-inventory-service | VIS | Provider | Steps 1-7 done; step 8 active |
| breakage-reduction-service | BRS | Consumer + reference | All 8 steps complete |

**BRS is Pact Nirvana.** When in doubt, look at BRS's CI workflow as the reference.
