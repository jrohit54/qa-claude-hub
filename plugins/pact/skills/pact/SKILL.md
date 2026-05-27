---
name: pact
description: This skill should be used when the user asks about contract testing concepts ("what is can-i-deploy", "explain pending pacts", "how does pact nirvana work", "what are WIP pacts", "how do version selectors work"), needs onboarding guidance ("how do I add contract tests to service X", "which services have contract tests"), or needs to run broker operations ("publish pacts", "can i deploy", "record deployment", "provider verification", "pact webhook"). NOT for setup audits (use /pact:review), health reports (use /pact:health-report), or broker infra (use /pact:infra).
allowed-tools: Read,Bash
user-invocable: true
argument-hint: <question or operation, e.g. "what is can-i-deploy", publish, record-deployment>
---

# Pact — Contract Testing for your company

Developer entry point for contract testing at your company. Answers questions, explains
concepts, and runs day-to-day Pact Broker operations.

## When to Use

✅ Answering Pact concepts ("what is can-i-deploy", "explain pending pacts", "how do version selectors work")
✅ Running broker operations: publish pacts, can-i-deploy, record-deployment, manage webhooks
✅ Onboarding guidance ("how do I add contract tests to service X", "which services have contract tests")
✅ Debugging CI failures related to pact publishing, verification, or broker connectivity

❌ NOT for setup audits of an existing service — use `/pact:review`
❌ NOT for company-wide health reports — use `/pact:health-report`
❌ NOT for broker infrastructure changes (Kubernetes, secrets, Helm) — use `/pact:infra`
❌ NOT for planning a new integration from scratch — use `/pact:plan`

---

## Philosophy

Contract testing is a collaboration protocol between teams, not just a technical test suite.
Every question has two axes: **which side** (consumer writes pacts; provider verifies them)
and **which phase** (writing the test, running the pipeline, debugging a failure).
Establish both before answering — the right guidance for a consumer publishing issue is
completely different from a provider verification failure.

The broker is the source of truth for compatibility. When in doubt, check the matrix at
`http://pact-broker.yourcompany.com` before reasoning from code.

## Knowledge Priority

This skill covers **Pact mechanics and YourCompany-specific contract testing patterns**.
For YourCompany platform knowledge (service architecture, APIs, deployment pipelines), delegate to the `grpn` plugin — it maintains an up-to-date knowledge base from the `architecture` repository and is always more current than any embedded snapshot.

### Pact knowledge — use embedded sources (in order)

1. **YourCompany context** (`knowledge/yourcompany-context/`) — always check first for your company-specific answers
2. **Pact-broker infra** (`knowledge/pact-broker-infra/`) — Your company's current broker configuration, deployment, and operational flows (what is deployed)
3. **Upstream feature reference** (`knowledge/pact-broker-upstream/`) — full catalog of available env vars and features at the pinned version (what is possible to configure); use when `pact-broker-infra/` doesn't cover an option
4. **context7** — for Pact concepts from docs.pact.io (version selectors, Pact Nirvana, WIP/pending pacts, consumer test best practices)
5. **Atlassian MCP** — for active Jira tickets (`QAT` project) or specific Confluence pages

### Platform knowledge — delegate to `grpn`

Use the `grpn` plugin skills when the question requires YourCompany platform context:

| Question type | Use |
|---------------|-----|
| What does service X do? Where is its repo? | `grpn:query` — `search <service>` or `service <name>` |
| What endpoints does service X expose? | `grpn:api` — `service <name>` or `endpoint <name> <path>` |
| How does service X deploy? (Deploybot, Mergebot, pipelines) | `grpn:query` — `doc <service> deployment` |
| What is the architecture between service X and Y? | `grpn:query` — `relationships <service>` |
| Deploybot webhook setup, payload format, `workflow_dispatch` | `grpn:query` — `doc deploybot NOTIFICATIONS_SETUP_GUIDE` |
| Mergebot configuration or behavior | `grpn:query` — `doc mergebot` or `search mergebot` |
| Confluence docs about a service or process | `grpn:confluence` |
| Active Jira work, epics, sprint status | `grpn:jira` |
| Service health, incidents, reliability | `grpn:health <service>` or `grpn:incidents <service>` |

**If the `grpn` plugin is not installed**: ask the user for the service details or repo path directly. Do not fabricate platform-specific answers. Recommend installing: `/plugin install grpn@qa-marketplace` (repository: https://github.yourcompany.com/ai-foundry/claude-marketplace).

## Common Question Patterns

### "What is X?" / "Explain X"

For Pact concepts (Pact Nirvana, can-i-deploy, pending pacts, WIP pacts, version selectors):
use context7 to fetch the relevant docs.pact.io page. Then layer YourCompany-specific context
from `knowledge/yourcompany-context/architecture.md`.

### "How does YourCompany use X?"

Read `knowledge/yourcompany-context/architecture.md` for the integration map and service roles.
Read `knowledge/yourcompany-context/ci.md` for the CI pattern.

### "Why is X configured this way?"

Check `knowledge/yourcompany-context/pitfalls.md` — many decisions are documented there with the
reason. If not found, check Confluence via Atlassian MCP:
`searchConfluenceUsingCql("space = QAT AND text ~ \"<topic>\"")`

### "How do I onboard service X to contract testing?"

1. Use `grpn:query service <name>` to get the service's repo, tech stack, and deployment model
2. Use `grpn:api service <name>` to understand the API contracts being tested
3. Check `knowledge/yourcompany-context/architecture.md` for the current integration map and where the service fits as consumer or provider
4. Read `knowledge/yourcompany-context/nirvana-flow.md` to show the user the full journey and which step they are starting from
5. Use context7 to fetch the Pact Nirvana guide from docs.pact.io
6. Reference Your company's nirvana guide: `https://github.com/PauloGoncalvesBH/contract-test-nirvana`
7. Direct the user to `/pact:review` for a formal setup audit after initial setup

### "What is the full Pact flow?" / "Show me the Nirvana journey" / "What does the end state look like?"

Read `knowledge/yourcompany-context/nirvana-flow.md` and output the relevant ASCII section
(consumer journey, provider journey, or both). Reference the Mermaid visual at
`assets/nirvana-flow.mmd` — renders on GitHub or at https://mermaid.live.

### "How do I implement record-deployment for service X?"

1. Use `grpn:query doc <service> deployment` to understand the deployment pipeline (Deploybot, Mergebot, GHA direct, etc.)
2. If Deploybot: use `grpn:query doc deploybot NOTIFICATIONS_SETUP_GUIDE` for the webhook configuration guide
3. Check `knowledge/pact-broker-actions/record-deployment/action.yml` for the composite GHA action
4. Check `knowledge/yourcompany-context/ci.md` for how existing services implement it at your company

### "What is the deployment pipeline for service X?" / "How does service X deploy?"

Delegate entirely to `grpn`: `grpn:query doc <service> deployment`. This skill does not maintain deployment pipeline docs for individual services.

### "Which env var controls X?" / "What pact-broker features exist?"

Check `knowledge/pact-broker-upstream/` for the full upstream configuration reference.
Check `knowledge/pact-broker-infra/configuration.md` for what your company actually configures.

## YourCompany Architecture Quick Reference

Read `knowledge/yourcompany-context/architecture.md` for the full picture. Key services:

| Service | Alias | Role | Pact Version |
|---------|-------|------|--------------|
| api-lazlo-sox | GAPI | Consumer → VIS, TPIS | V3 |
| third-party-inventory-service | TPIS | Provider ← GAPI, BRS | ~V4 |
| voucher-inventory-service | VIS | Provider ← GAPI, BRS | ~V1 |
| breakage-reduction-service | BRS | Consumer → VIS, TPIS | V2 |

**BRS is the reference implementation** for Pact Nirvana at your company.

## Key Pact Concepts (Quick Reference)

For detailed explanations use context7 (`resolve-library-id` for `pact.io` then `query-docs`):

| Concept | One-liner |
|---------|-----------|
| Pact Nirvana | Full maturity: consumer tests → publish → webhook → provider verify → can-i-deploy → deploy → record-deployment |
| can-i-deploy | Checks if a version is safe to deploy given all consumer/provider verifications |
| record-deployment | Tells the broker which version is deployed where — required for `deployedOrReleased` selector |
| pending pacts | New pacts from consumers don't fail provider CI until the provider has verified them once |
| WIP pacts | Provider verifies pacts it hasn't seen before, without failing CI |
| consumerVersionSelectors | Tells the provider which consumer versions to verify against |
| deployedOrReleased | Selector that checks against versions actually deployed to an environment |

---

## Operations

### Environment

- **Pact Broker**: http://pact-broker.yourcompany.com (web UI for matrix visualization; `http://` is correct — the broker does not support HTTPS)
- **Docker image**: docker.yourcompany.com/pactfoundation/pact-cli
- **Auth**: 1Password vault "B2B/Backend QA Squad" at `yourcompany.1password.com`
- **Internal docs**: https://yourcompany.atlassian.net/wiki/spaces/QAT/pages/82289262779/BE+Contract+testing+-+Index

**Credentials — 1Password (recommended):** requires `op` CLI authenticated to `yourcompany.1password.com`. Read values inline with:
```bash
op read "op://vgqmyqubm2vck2s44uqi5xadny/Pact Broker - Write Auth/username"
op read "op://vgqmyqubm2vck2s44uqi5xadny/Pact Broker - Write Auth/password"
```

**Credentials — manual:** set `PACT_BROKER_USERNAME` and `PACT_BROKER_PASSWORD` as environment variables before running. Get the values from the vault above or the QA team lead.

The commands below use the 1Password form. If not using `op`, replace the `$(op read ...)` subshells with your credentials directly.

### 1. Publish Pacts

```bash
docker run --rm \
  -v $(pwd)/pacts:/pacts \
  -e PACT_BROKER_BASE_URL=http://pact-broker.yourcompany.com \
  -e "PACT_BROKER_USERNAME=$(op read 'op://vgqmyqubm2vck2s44uqi5xadny/Pact Broker - Write Auth/username')" \
  -e "PACT_BROKER_PASSWORD=$(op read 'op://vgqmyqubm2vck2s44uqi5xadny/Pact Broker - Write Auth/password')" \
  docker.yourcompany.com/pactfoundation/pact-cli \
  pact-broker publish /pacts \
  --consumer-app-version=$(git rev-parse --short HEAD) \
  --branch=$(git branch --show-current)
```

### 2. Can I Deploy?

```bash
docker run --rm \
  -e PACT_BROKER_BASE_URL=http://pact-broker.yourcompany.com \
  -e "PACT_BROKER_USERNAME=$(op read 'op://vgqmyqubm2vck2s44uqi5xadny/Pact Broker - Write Auth/username')" \
  -e "PACT_BROKER_PASSWORD=$(op read 'op://vgqmyqubm2vck2s44uqi5xadny/Pact Broker - Write Auth/password')" \
  docker.yourcompany.com/pactfoundation/pact-cli \
  pact-broker can-i-deploy \
  --pacticipant="<SERVICE_NAME>" \
  --version=$(git rev-parse --short HEAD) \
  --to-environment=staging-us-central1  # use deploy.config_key from Deploybot payload (e.g., staging-us-central1, production-us-central1)
```

### 3. Record Deployment

```bash
docker run --rm \
  -e PACT_BROKER_BASE_URL=http://pact-broker.yourcompany.com \
  -e "PACT_BROKER_USERNAME=$(op read 'op://vgqmyqubm2vck2s44uqi5xadny/Pact Broker - Write Auth/username')" \
  -e "PACT_BROKER_PASSWORD=$(op read 'op://vgqmyqubm2vck2s44uqi5xadny/Pact Broker - Write Auth/password')" \
  docker.yourcompany.com/pactfoundation/pact-cli \
  pact-broker record-deployment \
  --pacticipant="<SERVICE_NAME>" \
  --version=$(git rev-parse --short HEAD) \
  --environment=staging-us-central1  # use deploy.config_key from Deploybot payload (e.g., staging-us-central1, production-us-central1)
```

### 4. List Pacts for Provider Verification

```bash
docker run --rm \
  -e PACT_BROKER_BASE_URL=http://pact-broker.yourcompany.com \
  -e "PACT_BROKER_USERNAME=$(op read 'op://vgqmyqubm2vck2s44uqi5xadny/Pact Broker - Write Auth/username')" \
  -e "PACT_BROKER_PASSWORD=$(op read 'op://vgqmyqubm2vck2s44uqi5xadny/Pact Broker - Write Auth/password')" \
  docker.yourcompany.com/pactfoundation/pact-cli \
  pact-broker list-latest-pact-versions \
  --provider="<PROVIDER_NAME>"
```

### 5. Create/Update Webhooks

```bash
docker run --rm \
  -e PACT_BROKER_BASE_URL=http://pact-broker.yourcompany.com \
  -e "PACT_BROKER_USERNAME=$(op read 'op://vgqmyqubm2vck2s44uqi5xadny/Pact Broker - Write Auth/username')" \
  -e "PACT_BROKER_PASSWORD=$(op read 'op://vgqmyqubm2vck2s44uqi5xadny/Pact Broker - Write Auth/password')" \
  docker.yourcompany.com/pactfoundation/pact-cli \
  pact-broker create-or-update-webhook <WEBHOOK_URL> \
  --description="<DESCRIPTION>" \
  --contract-content-changed \
  --provider="<PROVIDER_NAME>"
```

**GitHub Actions webhook trigger pattern (provider side):**

When the Pact Broker sends a webhook on `contract_content_changed`, the provider CI must be configured to receive it. Standard pattern:

```yaml
# .github/workflows/pact-provider-verification.yml
on:
  repository_dispatch:
    types: [pact_changed]

jobs:
  verify-pacts:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - name: Verify pacts triggered by consumer change
        run: bundle exec rake pact:verify
        env:
          PACT_BROKER_BASE_URL: http://pact-broker.yourcompany.com
          PACT_BROKER_USERNAME: ${{ secrets.PACT_BROKER_USERNAME }}
          PACT_BROKER_PASSWORD: ${{ secrets.PACT_BROKER_PASSWORD }}
          GIT_COMMIT: ${{ github.sha }}
          GIT_BRANCH: ${{ github.ref_name }}
```

The Pact Broker webhook URL for this workflow: `https://api.github.com/repos/<org>/<repo>/dispatches` with `Authorization: token <GitHub PAT>` and body `{"event_type": "pact_changed"}`.

## Anti-Patterns

### Wrong system property names for broker auth (Pact JVM 4.x)

**Symptom**: Provider tests cannot authenticate to the broker despite correct credentials in env vars.
**Problem**: `pact.broker.username` / `pact.broker.password` are silently ignored by Pact JVM 4.x. The correct names are `pactbroker.auth.username` / `pactbroker.auth.password`. No warning is raised — auth simply does not happen.
**Temporal note**: `pact.broker.*` was the convention in Pact JVM 3.x. It was replaced by `pactbroker.auth.*` in 4.x. LLMs trained on older docs still suggest the 3.x names.
**Solution**: Explicitly map env vars to the correct system properties in test setup. See `knowledge/yourcompany-context/pitfalls.md` for the reference implementation pattern.

### `deploy.kube_cluster` instead of `deploy.config_key` for Pact environment

**Symptom**: `record-deployment` records to the wrong environment in the broker, or multiple services collide on the same environment entry.
**Problem**: `deploy.kube_cluster` is not unique per deploy target. `deploy.config_key` (e.g. `staging-us-central1`) is the unique identifier. Using the wrong field causes environment collisions in the broker.
**Solution**: Always use `${{ fromJSON(inputs.deploybot).deploy.config_key }}` as the environment value. See `knowledge/yourcompany-context/pitfalls.md` for the full explanation.

### `deployedOrReleased` absent makes `can-i-deploy` silently pass

**Symptom**: `can-i-deploy` always returns success even when no deployment has been recorded.
**Problem**: Without `{ deployedOrReleased: true }` in `consumerVersionSelectors`, the broker has no deployed versions to compare against and returns success with a warning. The gate appears green, hiding that deployment tracking is not configured.
**Solution**: Ensure `{ deployedOrReleased: true }` is in the provider's `consumerVersionSelectors` and that `record-deployment` runs after every deploy.

### Makefile `--broker-token` exposes credentials in trace output

**Symptom**: Pact publishing works, but `make -n pact-publish` (or CI debug logging) prints the broker token value.

**Problem**: `--broker-token=$(PACT_TOKEN)` shell-expands the variable at invocation time, making the value visible in make trace output (`make --dry-run`), shell history, and CI debug logs. If `PACT_TOKEN` is sourced from a committed `.env` file, the credential is also in the repo.

**Temporal note**: The `--broker-token` flag itself is correct for authentication. The problem is using shell variable expansion vs. the env-var delegation flag.

**Solution**: Use `--broker-token-env-var PACT_BROKER_TOKEN` instead. This flag tells the pact-broker CLI to read the named environment variable at runtime — the token value never appears in make trace or shell history.

```makefile
# Wrong — token value visible in trace output
pact-publish:
	pact-broker publish spec/pacts \
	  --broker-token=$(PACT_TOKEN) \
	  --consumer-app-version=$(GIT_SHA)

# Correct — token read from env at runtime, never echoed
pact-publish:
	pact-broker publish spec/pacts \
	  --broker-token-env-var PACT_BROKER_TOKEN \
	  --consumer-app-version=$(GIT_SHA)
```

Run credentials via 1Password for local invocations: `op run --env-file=.env.pact -- make pact-publish`

### Manually created or edited pact files

**Symptom**: A `.json` file appears in `spec/pacts/`, `pacts/`, or `target/pacts/` in a PR diff without corresponding changes to consumer test files.

**Problem**: Pact files are generated artifacts — they represent what your consumer code *actually* calls at test execution time. Editing them manually decouples the contract from the test, making the contract a fiction. The provider then verifies interactions the consumer never actually exercises.

**How to detect in review**: If a PR modifies `spec/pacts/**/*.json` or `target/pacts/**/*.json` without modifying any consumer test file, flag it. The pact files must always be regenerated by running the consumer tests.

**Solution**: Delete the manual pact file. Run `bundle exec rspec spec/pact` (or equivalent for your stack) to regenerate it. Commit the generated file. If the pact file changed legitimately (consumer code changed), the test diff will make the reason visible.

**Prevention**: Add `spec/pacts/*.json` (or equivalent) to `.gitignore` if pacts are published to the broker on CI — there is then no reason to commit them. Only commit pact files if using a file-based workflow (no broker).

## Troubleshooting

| Problem | Cause | Solution |
|---------|-------|---------|
| `401 Unauthorized` | Wrong credentials | Check `op read` returns correct values; ensure 1Password is unlocked |
| `no pact files found` | Wrong mount path | Verify pact files exist at the path mounted with `-v` |
| `can-i-deploy` returns false | Missing verification | Provider needs to verify the latest consumer pact |
| `connection refused` to broker | VPN/network | Ensure connected to YourCompany network or VPN |
| Docker image pull fails | Auth to registry | Run `docker login docker.yourcompany.com` first |
| `op run` hangs | 1Password locked | Unlock 1Password desktop app on Windows |

## CI/CD

- **Standard pipeline**: GitHub Actions — all new contract test pipelines must use GHA
- **Jenkins**: flag as ⚠️ and recommend migration to GHA; not a blocking failure
- **Deployment tool details** (Deploybot, Mergebot, pipeline configs): delegate to `grpn:query doc <service> deployment` — do not guess or infer from incomplete context

Always ask: consumer or provider side? Consumer: focus on writing tests and publishing. Provider: focus on verification setup and can-i-deploy. Use context7 for latest Pact docs when needed.

## Variation Guidance

Outputs must vary based on three dimensions — do not give the same answer regardless of context:

**Consumer vs provider side**
- Consumer questions: DSL syntax, publish commands, `--branch` flag, version pinning, pact JSON structure
- Provider questions: verification setup, `consumerVersionSelectors`, pending/WIP config, `publishVerificationResults`, `can-i-deploy`
- Mixed (onboarding): cover both sides in sequence, consumer first

**Phase**
- Writing tests: focus on test structure, provider state naming, interaction design, DSL best practices
- Running the pipeline: focus on concrete commands, CI YAML, flag values, broker URLs
- Debugging a failure: start with `knowledge/yourcompany-context/pitfalls.md`, then broker matrix at http://pact-broker.yourcompany.com, then logs

**Q&A vs hands-on operation**
- Q&A ("what is X", "why does Y happen"): explain concept, add YourCompany-specific context from `knowledge/yourcompany-context/architecture.md`
- Hands-on ("publish pacts", "record deployment"): provide the full runnable command, no explanation unless asked

## Where This Fits

| Skill | When to use |
|-------|------------|
| **`/pact:pact`** (this skill) | Any contract testing question or operation — Q&A, concepts, onboarding, publish, can-i-deploy, record deployment, webhooks |
| **`/pact:review`** | Formal per-service setup audit — 10-dimension checklist, read-only, produces a report |
| **`/pact:health-report`** | Company-wide picture — all participants, verification status, Nirvana scores, trend history |
| **`/pact:infra`** | Pact-broker infrastructure — secrets rotation, deployment, config changes, incident response |

## Reference Files

- `knowledge/yourcompany-context/nirvana-flow.md` — full flow diagram (ASCII) + Nirvana step mapping; use when showing the journey or onboarding
- `knowledge/yourcompany-context/architecture.md` — YourCompany integration map, service roles, Nirvana checklist
- `knowledge/yourcompany-context/pitfalls.md` — known gotchas and why certain decisions were made
- `knowledge/yourcompany-context/webhooks.md` — webhook status per integration, fix guides
- `knowledge/yourcompany-context/ci.md` — CI pattern for record-deployment
- `knowledge/yourcompany-context/confluence-refs.md` — Confluence URLs by topic
- `knowledge/pact-broker-actions/record-deployment/action.yml` — GitHub Actions composite action for CI pipelines
- `knowledge/pact-broker-infra/` — YourCompany deployment docs
- `knowledge/pact-broker-upstream/` — upstream feature reference at v2.117.1
- `assets/nirvana-flow.mmd` — Mermaid source for the visual flow diagram (source of truth)

## Update Protocol

When the Pact Nirvana flow changes, follow the full procedure in `SOURCES.md` — it covers diagram regeneration, knowledge base updates, and Confluence sync in one place.
