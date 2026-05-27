---
name: assess
description: Pre-implementation Pact readiness assessment. Detects stack and pact library version, maps them to the compatibility matrix, and reports which Nirvana steps are achievable. Writes .claude/pact-context.md for use by @pact-specialist and /pact:health-report. Run this before /pact:scaffold to avoid targeting impossible Nirvana steps. NOT for auditing an existing contract testing setup (use /pact:review), company-wide health reporting (use /pact:health-report), or running broker operations (use /pact:pact).
allowed-tools: Read,Glob,Grep,Bash,Write
user-invocable: true
---

# /pact:assess — Pact Readiness Assessment

**Type: Diagnostic.** Read-only — does not write test files or CI config. Run before scaffolding to understand what is achievable.

## When to Use

✅ Before running `/pact:scaffold` — understand the ceiling before generating files
✅ When onboarding a service that already has Pact tests — get the current readiness snapshot
✅ When upgrading a pact library version — re-run to see what new steps become available

❌ NOT for auditing an existing setup dimension-by-dimension — use `/pact:review`
❌ NOT for generating test files — use `/pact:scaffold` (run /pact:assess first to know the ceiling)
❌ NOT for company-wide health reporting — use `/pact:health-report`
❌ NOT for broker operations (publish, can-i-deploy, record-deployment) — use `/pact:pact`

## For autonomous assessment across multiple services

Use `@pact-specialist` instead — it can assess multiple repos in parallel and aggregate results.

---

## Phase 1: Stack and Version Detection

Run from the repo root:

```bash
# Detect language and framework
ls Gemfile Gemfile.lock pom.xml build.gradle package.json go.mod 2>/dev/null
```

**If Gemfile.lock found (Ruby):**
```bash
grep -A1 "^    pact " Gemfile.lock | head -5
# or
grep "^  pact\b" Gemfile.lock
```
Extract the pact gem version (e.g. `1.9.3`).

**If pom.xml or build.gradle found (JVM):**
```bash
grep -i "pact-jvm\|pact.version\|au.com.dius.pact" pom.xml build.gradle 2>/dev/null | head -10
```
Extract the pact-jvm version.

**If package.json found (JS/TS):**
```bash
grep "@pact-foundation/pact" package.json package-lock.json 2>/dev/null | head -5
```

**If go.mod found (Go):**
```bash
grep "pact-go\|dius/pact-go" go.mod
```

**If no pact library detected:** report "No pact library found in this repo" and stop. Suggest running `/pact:scaffold` to start from scratch.

---

## Phase 2: Compatibility Matrix Lookup

Read the compatibility matrix:

```bash
# Find the matrix file (plugin cache path varies by version)
MATRIX=$(ls ~/.claude/plugins/cache/*/pact/*/knowledge/yourcompany-context/compatibility-matrix.md 2>/dev/null | sort -V | tail -1)
if [[ -z "$MATRIX" ]]; then
  echo "ERROR: pact plugin not found in cache. Install with: claude plugin install pact@qa-team" >&2
  exit 1
fi
cat "$MATRIX"
```

Look up the detected library and version against the table for the detected language. Identify:
1. **Max achievable Nirvana step** (from the matrix)
2. **Blocking constraint** (the reason, if max < 8)
3. **Workarounds available** (if any — e.g. pact 1.x approximations for steps 5-6)

---

## Phase 3: Current Nirvana Assessment

Perform a quick pass to assess which Nirvana steps are already implemented:

| Step | What to check | Files to look at |
|------|--------------|-----------------|
| 1 | Consumer tests exist | `spec/pacts/`, `target/pacts/`, `pacts/` — any `.json` pact files? |
| 2 | SHA versioning | CI workflow — is `GITHUB_SHA` or `git rev-parse HEAD` used as version? |
| 3 | Publish in CI | CI workflow — `pact-broker publish` or `pact:publish` rake task present? |
| 4 | Webhook exists | Pact broker (if accessible) or CI workflow — webhook trigger present? |
| 5 | consumerVersionSelectors | Provider config — `mainBranch: true` + `deployedOrReleased: true`? |
| 6 | enable_pending | Provider config — `enablePending: true` + `includeWipPactsSince`? |
| 7 | record-deployment | CI deploy workflow — `pact-broker record-deployment` step? |
| 8 | Full loop | Steps 5-7 all present AND pact library supports them |

For each step: ✅ (present), ❌ (missing), ⚠️ (present but misconfigured), ⏭ (not applicable), or ⛔ VERSION-BLOCKED.

---

## Phase 4: Write .claude/pact-context.md

Check if the file already exists:

```bash
ls .claude/pact-context.md 2>/dev/null && echo "EXISTS" || echo "NOT FOUND"
```

**If EXISTS:** Ask the user: "`.claude/pact-context.md` already exists. Overwrite, merge with new data, or abort?" Wait for the answer before proceeding.

**If NOT FOUND:** Create the file:

```bash
mkdir -p .claude
```

Then write `.claude/pact-context.md` using the Write tool with this format:

```markdown
# Pact Context — <service-name>

Generated: <YYYY-MM-DD> by /pact:assess

## Stack
- Language: <Ruby | Java | TypeScript | Go>
- Framework: <Rails | Spring | Express | ...>
- Pact library: <name and version>
- Role: <consumer | provider | both>

## Compatibility
- Max achievable Nirvana step: <1-8>
- Current Nirvana step: <highest step currently passing>
- Blocking constraint: <reason if max < 8, else "none">

## Service Info
- Broker name: <name as registered in pact-broker, or "unknown">
- GitHub repo: <org/repo, or "unknown">
- Pact files location: <e.g. spec/pacts/>
- CI workflow: <path, or "not found">

## Gaps (current step to max achievable)
<list of steps not yet implemented that are achievable on this stack>

## Notes
<any YourCompany-specific context: known pitfalls, migration blockers, team notes>
```

---

## Phase 5: Output Summary

Present to the user:

```text
## Pact Readiness Assessment — <service-name>

**Library:** <pact gem 1.9.3>
**Max achievable Nirvana step:** 4/8 ⛔ (Steps 5-7 blocked: requires pact gem >= 2.0)
**Current Nirvana step:** 3/8

| Step | Status | Notes |
|------|--------|-------|
| 1 — Consumer tests | ✅ | 3 pact files found in spec/pacts/ |
| 2 — SHA versioning | ✅ | GITHUB_SHA used |
| 3 — Publish in CI | ✅ | rake pact:publish in contract_tests.yml |
| 4 — Webhook | ❌ | No webhook trigger found |
| 5 — consumerVersionSelectors | ⛔ VERSION-BLOCKED | pact gem < 2.0 |
| 6 — enable_pending | ⛔ VERSION-BLOCKED | pact gem < 2.0 |
| 7 — record-deployment | ❌ | Not implemented |
| 8 — Full loop | ⛔ VERSION-BLOCKED | pact gem < 2.0 |

**Next step:** Implement webhook (Step 4) — use `/pact:infra` or ask `@pact-specialist` to do it autonomously.
**Upgrade path:** Upgrading to pact >= 2.0 requires Ruby >= 2.5 (zeitwerk dependency). Steps 5-7 become achievable after upgrade.

Context written to `.claude/pact-context.md`.
```

Adapt the format to the actual assessment results.

---

## Anti-Patterns

### Scaffolding without assessing compatibility first

**Symptom**: A new service has pact tests scaffolded for `consumerVersionSelectors` (Steps 5-7),
but the `Gemfile.lock` shows `pact gem 1.x`, which does not expose those selectors.
**Problem**: `pact gem 1.x` silently ignores `consumerVersionSelectors`, `enablePending`,
and `includeWipPactsSince`. CI config scaffolded for Steps 5-8 produces no error but no
enforcement either. The service appears to be at Nirvana Step 7 while actually stuck at Step 4
with a broken selector config. This is the shibboleth for pact Ruby versions: `1.x` and `2.x`
are not feature-compatible; the version number alone determines what is achievable.
**Solution**: Run `/pact:assess` before `/pact:scaffold` on any service. The compatibility
matrix maps the installed library version to the max achievable Nirvana step. Generate boilerplate
only for steps that are actually reachable on that version.

### Trusting cached pact-context.md after a library upgrade

**Symptom**: `/pact:assess` shows `Max achievable Nirvana step: 4`, but the team recently
upgraded the gem. The health report still shows tier 4 in the "Max achievable" column.
**Problem**: `.claude/pact-context.md` is a point-in-time snapshot. After a library
upgrade, the cached tier is stale: the new version may unlock Steps 5-8. The health report's
"Max achievable" column reads from this file, so it will show the wrong ceiling until refreshed.
**Solution**: Re-run `/pact:assess` after any pact library version upgrade. The skill overwrites
`.claude/pact-context.md` with current data. The health report's compatibility tier column
updates on the next run.

---

## Constraints

- Never modify test files, CI files, or Gemfile — this skill is read-only. Use `/pact:scaffold` or `@pact-specialist` to make changes.
- If the pact broker is reachable (VPN connected), optionally use it to verify current can-i-deploy status. Broker access is not required for the assessment.
- If the service has no pact library at all, stop after Phase 1 and suggest `/pact:scaffold` instead.

## Where This Fits

```text
/pact:help → /pact:assess → /pact:scaffold → /pact:review → /pact:health-report
              (this skill)
```
