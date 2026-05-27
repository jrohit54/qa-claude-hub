---
name: review
description: This skill should be used when the user asks to "review contract testing setup", "audit pact config", "check if contract tests are configured correctly", "contract test health check", "is this service ready for contract testing", "pact nirvana check", or "pact setup review" — produces a structured 10-dimension checklist report with Nirvana progress. NOT for company-wide health reports (use /pact:health-report), live broker operations (use /pact:pact), or broker infrastructure (use /pact:infra).
allowed-tools: Read
user-invocable: true
argument-hint: <service name or repo to audit, e.g. tpis, api-lazlo-sox>
---

# Pact Contract Testing — Setup Audit

Read-only audit of a service's contract testing configuration. Produces a structured ✅/❌/⚠️/⏭ checklist across 10 dimensions, suitable for pasting into Confluence or a PR comment. Dimensions 1-9 are static (file-based); Dimension 10 (broker-side webhook audit) requires VPN and is marked ⏭ if broker is unreachable.

## Philosophy

The goal is to find real gaps, not to approve. An audit that marks everything ✅ when evidence is
thin creates false confidence — worse than no audit at all. When data is missing or ambiguous,
mark ❌ or ⏭ with a clear reason and tell the user what to check manually.

**Rigid means**: cover all 10 dimensions in order, report only what you can directly read, do not
infer from patterns in other repos or prior context. If a file is inaccessible, that is a finding,
not a reason to skip the dimension.

## Prerequisites

| Requirement | How to verify | If missing |
|---|---|---|
| Target service/repo | User provides service name or repo path | Ask: "Which service or repo should I audit?" |
| Repo code access | Can read CI config and test files | Stop: "Need repo access to audit — provide the path or paste the relevant files" |
| Pact Broker access (optional) | VPN + http://pact-broker.yourcompany.com reachable | Skip dimension 10 (broker webhook audit); mark ⏭ with note |

**Resolving a service name to a repo path**: if the user provides only a service name (e.g. "audit TPIS"), use `grpn:query service <name>` to get the repo URL and local path before starting. This also provides architecture context (consumer/provider role, tech stack) useful for interpreting the audit dimensions.

**If the `grpn` plugin is not installed**: ask the user for the repo path or service details directly. Do not fabricate platform-specific answers. Recommend installing: `/plugin install grpn@qa-marketplace` (repository: https://github.yourcompany.com/ai-foundry/claude-marketplace).

## When to Use

✅ Formal audit of a single service's contract testing setup before onboarding
✅ Verifying a service's readiness after a library upgrade or CI restructure
✅ Troubleshooting a specific service's contract testing gaps dimension-by-dimension
✅ Generating a pasteable report for Confluence or a PR comment

❌ NOT for company-wide health reporting across all services — use `/pact:health-report`
❌ NOT for live broker operations (publish, can-i-deploy, record-deployment) — use `/pact:pact`
❌ NOT for broker infrastructure changes — use `/pact:infra`
❌ NOT for planning a new integration — use `/pact:plan`

---

## Goal

Produce a structured audit report that:
- Covers all 10 dimensions or explicitly skips them with a reason
- Gives each dimension a ✅ / ❌ / ⚠️ / ⏭ status
- Accompanies each ❌ with a specific, actionable remediation (file + line where possible)
- Is pasteable into Confluence or a PR comment without editing

**Aggregate verdict:** Any ❌ in Dimension 1 blocks onboarding — no other dimension matters until consumer tests exist. Any ❌ in Dimensions 2–10 is a remediation item but does not block existing operation.

## Audit Dimensions

Load `knowledge/review-audit-checklist.md` for the complete 10-dimension checklist.
This file is the single source of truth used by both this skill and the `@pact-specialist` agent.

## Output Format

Produce this markdown structure:

```markdown
## Contract Testing Audit — <service-name>

**Date:** YYYY-MM-DD
**Audited by:** Claude Code

| # | Dimension | Status | Notes |
|---|-----------|:------:|-------|
| 1 | Consumer tests | ✅ | Tests found in `src/pact/` |
| 2 | Consumer publish config | ❌ | Missing `--branch` flag in `.github/workflows/ci.yml` |
| 3 | Consumer-provider state mapping | ⚠️ | Provider in separate repo — verify manually |
| 4 | Provider verification | ✅ | Publishes results in CI |
| 5 | consumerVersionSelectors | ❌ | Missing `{ deployedOrReleased: true }` in `pact.config.ts` |
| 6 | Pending/WIP pacts | ✅ | Both flags set with past date |
| 7 | CI/CD pipeline | ⚠️ | Running on Jenkins — consider GHA migration |
| 8 | Webhooks (provider CI) | ✅ | Provider has `workflow_dispatch` trigger; `PACT_URL` input present |
| 9 | Execution environment | ⏭ | No Docker usage for contract tests |
| 10 | Broker webhook audit | ❌ | Webhook 401 — PAT expired; rotate credential |

**Verdict:** 2 blocking items — remediate before next onboarding.

### Remediation items
- [ ] **#2** Add `--branch=$(git branch --show-current)` to publish step in `.github/workflows/ci.yml:42`
- [ ] **#5** Add `{ deployedOrReleased: true }` to `consumerVersionSelectors` in `pact.config.ts:18`

### Pact Nirvana Progress

Map the 10 audit dimensions to the 8 Nirvana steps using the table in
`knowledge/yourcompany-context/nirvana-flow.md`. Derive each step's status from
the corresponding dimension result(s):

| Nirvana Step | Description | Status dimension(s) |
|:---:|---|---|
| 1 | Consumer tests exist | Dim 1 |
| 2 | Pacts published with branch + SHA | Dim 2 |
| 3 | Provider verifies in CI + publishes results | Dim 4 |
| 4 | Webhook triggers targeted verification | Dim 8 + Dim 10 |
| 5 | can-i-deploy gate in pipeline | Dim 7 (can-i-deploy step present?) |
| 6 | Deploy step in pipeline | Dim 7 (deploy step present?) |
| 7 | record-deployment wired after deploy | Dim 7 (record-deployment step present?) |
| 8 | deployedOrReleased + pending/WIP pacts | Dim 5 + Dim 6 |

Status rules: ✅ all source dimensions passed; ⚠️ any source dimension has ⚠️;
❌ any source dimension has ❌; ⏭ not applicable for this service's role.
Steps 5–7 share Dimension 7 — decompose using the specific pipeline steps found or
missing in the Dim 7 audit notes.

Output:

| Step | Description | Status | Notes |
|:----:|---|:------:|-------|
| 1 | Consumer tests exist | ✅ | |
| 2 | Publish with branch + SHA | ✅ | |
| 3 | Provider verifies in CI | ⚠️ | results not published |
| 4 | Webhook triggers verify | ❌ | no webhook configured |
| 5 | can-i-deploy gate | ❌ | step missing in pipeline |
| 6 | Deploy step | ❌ | step missing in pipeline |
| 7 | record-deployment | ❌ | step missing in pipeline |
| 8 | deployedOrReleased + pending/WIP | ❌ | Dim 5 + 6 both ❌ |

**Current position: Step 3 of 8.** Next action: add `publishVerificationResults: true`
to the provider config (Dim 4).
```

## Variation Guidance

Outputs vary based on the service's role and the audit context:

**Service role**
- Consumer-only: dimensions 1, 2, 3, 7 are the focus; dimensions 4, 5, 6 are ⏭ (provider-side, not applicable)
- Provider-only: dimensions 4, 5, 6, 7, 8 are the focus; dimensions 1, 2, 3 are ⏭ (no consumer tests to write)
- Bidirectional consumer+provider: all 10 dimensions apply; cover consumer-side (1-3) first, then provider-side (4-6), then pipeline (7-9), then broker audit (10)

**Audit context**
- New onboarding: a ❌ in dimension 1 blocks everything — stop and say so clearly; do not proceed to the other 8
- Existing service: any ❌ is a remediation item; dimensions 7-10 (pipeline, webhooks, execution environment, broker webhook audit) are the most common gaps for services already running
- Maturity check: if dimensions 1-6 all pass, focus the report on 7-10 as the remaining path to Pact Nirvana

## Constraints

- **Read-only.** Does not run tests, publish pacts, trigger verification, or modify files.
- **Static audit only.** Does not query live broker verification status — use `/pact:pact` for live broker operations.
- **Skip gracefully.** Any dimension without accessible data gets ⏭ + reason, not a fabricated result.
- **No inference.** Do not fill in results based on patterns from similar repos or prior context — only what is directly readable.
- **Jenkins is ⚠️ not ❌.** Flag it with migration recommendation; do not mark the pipeline as failing.
- **Dimension 8 — check `.github/workflows/`, not CLAUDE.md.** For Dimension 8 (webhooks), read the provider's `.github/workflows/*.yml` files to find `workflow_dispatch` triggers. Do NOT inspect CLAUDE.md, README, or other documentation files. Read the actual workflow file's `on.workflow_dispatch.inputs` to determine what inputs the broker webhook must pass — never assume inputs based on knowledge of other services.
- **Version-aware audit for Ruby providers.** Before evaluating Dimensions 5 and 6 on a Ruby service, read `Gemfile.lock` and check the installed `pact` gem version. If `pact < 2.0` (any `1.x` version), mark these dimensions ⚠️ VERSION-BLOCKED instead of ❌. The distinction matters: ❌ means "fixable by configuration change"; ⚠️ VERSION-BLOCKED means "requires a language version upgrade that may not be feasible." Upgrading to pact 2.x requires Ruby >= 2.5 (zeitwerk ~> 2.3 dependency) and rspec ~> 3.0. The note to include: "Use `consumer_version_tags ['main', 'staging']` as a pact 1.x approximation for Dimension 5. Use `continue-on-error: true` on the verification step as a substitute for `enable_pending` in Dimension 6. See `knowledge/yourcompany-context/pitfalls.md`."

## Anti-Patterns

### Marking `--tag-with-git-branch` as ✅

**Symptom**: Dimension 2 is marked ✅ because `--tag-with-git-branch` is present.
**Problem**: `--tag-with-git-branch` is a legacy flag from the old tag-based deployment tracking (pre-Pact Broker branch feature). It does not provide `--branch`, which is required for modern `consumerVersionSelectors` (`mainBranch: true`, `matchingBranch: true`). Marking it as passing is incorrect — it should be ⚠️ with a migration recommendation.
**Temporal note**: `--tag-with-git-branch` predates the Pact Broker's native branch support. Services that were set up before Pact Broker v2.x may still use it. It still functions for basic publish, but blocks access to branch-based selectors.
**Solution**: ✅ only when `--branch` is explicitly set. `--tag-with-git-branch` alone is ⚠️.

### Marking ⏭ when a file is hard to find instead of ❌

**Symptom**: A dimension is marked ⏭ ("not applicable") because the config file was not immediately located.
**Problem**: ⏭ means the dimension genuinely does not apply (e.g. provider-only service has no consumer tests). A missing or inaccessible file is ❌ or a blocker — not a skip.
**Solution**: If a file should exist but cannot be read, mark the dimension ❌ or stop and ask the user for access. Never use ⏭ to avoid a negative result.

## References

- [Pact documentation](https://docs.pact.io)
- [Pact Nirvana](https://docs.pact.io/pact_nirvana)
- [consumerVersionSelectors reference](https://docs.pact.io/pact_broker/advanced_topics/consumer_version_selectors)
- [YourCompany contract-test-nirvana guide](https://github.com/PauloGoncalvesBH/contract-test-nirvana)
- [YourCompany internal contract testing index](https://yourcompany.atlassian.net/wiki/spaces/QAT/pages/82289262779/BE+Contract+testing+-+Index)
- [Pact Broker UI](http://pact-broker.yourcompany.com)

## Knowledge Files

Before auditing, read the relevant YourCompany-context files for service-specific gotchas and the integration map:

- `knowledge/yourcompany-context/architecture.md` — integration map (which services are consumers/providers), Nirvana checklist per service
- `knowledge/yourcompany-context/pitfalls.md` — known issues and why certain decisions were made; avoids re-diagnosing known root causes
- `knowledge/yourcompany-context/nirvana-flow.md` — full ASCII flow diagram + Nirvana step → dimension mapping table (use when generating the Nirvana Progress section)

## Update Protocol

When the Pact Nirvana flow changes, follow the full procedure in `SOURCES.md` — it covers diagram regeneration, knowledge base updates, and Confluence sync in one place. Update the Nirvana step → dimension mapping table in the Output Format section above as part of that same PR.

## Where This Fits

| Skill | When to use |
|-------|------------|
| **`/pact:pact`** | Any contract testing question or operation — Q&A, onboarding, publish, can-i-deploy, record deployment |
| **`/pact:review`** (this skill) | Formal per-service setup audit — 10-dimension checklist, read-only, produces a report |
| **`/pact:health-report`** | Company-wide picture — all participants, verification status, Nirvana scores |
| **`/pact:infra`** | Pact-broker infrastructure — secrets rotation, deployment, config changes, incidents |

Use this skill *before* `/pact:pact` operations to confirm the setup is correct first.
