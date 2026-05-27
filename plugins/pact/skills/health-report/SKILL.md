---
name: health-report
description: This skill should be used when the user asks for "pact health", "contract testing health report", "pact network status", "which services have contract tests", "can-i-deploy status", or "pact nirvana score" — generates a self-contained HTML report covering all participants, verification matrix, Nirvana scores, trend history, and action plan. NOT for single-service setup audits (use /pact:review), live broker operations (use /pact:pact), or broker infrastructure (use /pact:infra).
allowed-tools: Read,Bash
user-invocable: true
argument-hint: <optional gap analysis repos, e.g. sox-inscope/tpis,sox-inscope/vis>
---

# Pact Health Report

Generates a self-contained HTML report showing the health of the Pact contract testing network across the company.

## When to Use

✅ Getting a company-wide view of all participants, Nirvana scores, and can-i-deploy status
✅ Identifying services that are blocked from deploying today
✅ Tracking Nirvana progress trends across multiple report runs
✅ Presenting contract testing health to leadership or at a tribe sync

❌ NOT for single-service setup audits — use `/pact:review`
❌ NOT for live broker operations (can-i-deploy for a specific version) — use `/pact:pact`
❌ NOT for broker infrastructure changes — use `/pact:infra`
❌ NOT for planning a new integration — use `/pact:plan`

---

## Philosophy

The report is a snapshot, not a verdict. Enter through the Action Plan section — not the Nirvana scores. A service at Nirvana step 3 that owns its gaps and has a remediation PR open is healthier than a service stuck at step 7 with no owner and a stale webhook. The score describes where a service is; the Action Plan describes what to do next.

**How to read this report:**
- **Action Plan first**: priority-ordered items. If you open the report to make a decision, start here.
- **Blocked section**: services that cannot deploy today. Resolve these before anything else.
- **History section**: compare current scores to prior runs. A score that dropped is a regression; a score flat for 3+ runs is a structural gap, not pipeline variance.

**Zero participants is always a connectivity failure**, never a correct empty state. The broker returns an empty list silently when unreachable. Confirm heartbeat before interpreting any section of the report.

**Rigid means**: run pipeline stages in order, verify heartbeat before starting, and do not interpret zero participants as success.

## Anti-Patterns

### Running without VPN connected

**Symptom**: Report generates and opens successfully, but shows zero participants and zero environments.
**Problem**: The broker returns an empty response silently when unreachable — no error, no warning. Zero participants looks like a successful empty report, not a connectivity failure. Every metric in the report will be wrong.
**Temporal note**: Before the broker added basic auth, unauthenticated requests also returned empty lists with the same silent behaviour. A report that shows zero participants is always a connectivity or auth problem, never a real state of the network.
**Solution**: Run `curl -s http://pact-broker.yourcompany.com/diagnostic/status/heartbeat` and confirm HTTP 200 before starting. If it fails, connect to VPN first.

### Using this skill for a single-service audit

**Symptom**: User asks "is TPIS ready for contract testing?" or "audit GAPI pact config" and this skill activates.
**Problem**: The health report covers the entire network. A single-service question needs the 10-dimension checklist in `/pact:review`, which gives per-dimension findings and specific remediation steps.
**Solution**: Redirect to `/pact:review <service-name>`.

### Using this skill to check if a version can deploy

**Symptom**: User asks "can GAPI deploy to staging?" and this skill activates.
**Problem**: The health report shows current network state as a snapshot. `can-i-deploy` is a point-in-time gate for a specific version — a different question that requires `/pact:pact`.
**Solution**: Use `/pact:pact` for `can-i-deploy` operations.

### Treating a Nirvana gap as a vague "contract testing problem"

**Symptom**: A service shows Nirvana step 4 (webhook) or step 7 (record-deployment) as missing. The team opens a broad "fix contract testing" ticket and assigns it to the QA tribe with no specific owner.
**Problem**: At YourCompany, each Nirvana step has a known owner and a known fix path. A missing webhook is a 30-minute operation via `/pact:pact`. A missing `record-deployment` is a one-line addition to the deploy workflow. Treating them as vague QA problems delays resolution and obscures accountability.
**Solution**: Map the gap to its fix directly using the Action Plan section. Steps 1-3: consumer/provider team. Step 4: QA tribe assists with webhook registration. Steps 5-7: service team adds pipeline steps. Step 8: provider team adds `deployedOrReleased` + pending/WIP config. The Action Plan lists the owner category per item — use it to assign correctly.

---

## Prerequisites

| Requirement | Notes |
|-------------|-------|
| VPN connected | Required to reach `http://pact-broker.yourcompany.com` |
| `op` CLI | Optional — for fetching write token from 1Password (broker is open for reads without auth) |
| `gh` CLI authenticated to `github.yourcompany.com` | For gap analysis (optional stage) |
| `python3` + `jinja2` | `pip install jinja2 requests` if not installed |
| `~/.pact-health-report/history.json` | Auto-created after first IQ upload — stores full run snapshots for trend history |

## Running the Report

Ask the user for:
1. **Repos to scan for gap analysis** (optional, comma-separated `org/repo`) — broker participants are always included automatically
2. Confirm defaults: broker URL (`http://pact-broker.yourcompany.com`), GitHub host (`github.yourcompany.com`)

### Stages 0–5: Python Pipeline

All stages including history are now part of `run.sh`:

```bash
# Resolve the skill directory from the installed plugin cache
SKILL_BASE_DIR=$(ls -d ~/.claude/plugins/cache/*/pact/*/skills/health-report 2>/dev/null | sort -V | tail -1)

WORKDIR=/tmp/pact-health-report && mkdir -p "$WORKDIR"
cd "$WORKDIR"

bash "${SKILL_BASE_DIR}/run.sh"
```

Stage 0 (`fetch_history.py`) runs first. It reads `~/.pact-health-report/history.json` (full snapshots from past runs) and writes `history_data.json` for Stage 5. On the first run the history file does not exist yet — Stage 0 writes `{"runs": []}` and the History section shows a placeholder.

**If local history is ever lost**, recover from any previously uploaded IQ report before running the pipeline:
```bash
cd /tmp/pact-health-report
python3 "${SKILL_BASE_DIR}/scripts/fetch_history.py" recover --seed-uuid <any-known-uuid>
```
This fetches the seed report from IQ, reads its embedded `previous_uuids` chain, and rebuilds `~/.pact-health-report/history.json`.

To scan additional GitHub repos for gap analysis, set `PACT_SCAN_REPOS` before running:
```bash
PACT_SCAN_REPOS="sox-inscope/tpis,sox-inscope/voucher-inventory-service" bash "${SKILL_BASE_DIR}/run.sh"
```

**Optional — populate compatibility tiers before running:**

Copy pact-context.md files (generated by `/pact:assess`) to `~/.pact-context-cache/<service-name>.md`. Example:

```bash
mkdir -p ~/.pact-context-cache
cp ~/git/yourcompany/tpis/.claude/pact-context.md ~/.pact-context-cache/tpis.md
```

The pipeline reads this directory automatically (`--context-dir ~/.pact-context-cache`). Services without a cache entry show "Unknown — run /pact:assess".

Then open the report:
```bash
# macOS
open output/pact_health_report.html

# WSL (Windows)
WIN_USER=$(powershell.exe -Command '$env:USERNAME' | tr -d '\r')
cp output/pact_health_report.html /mnt/c/Users/$WIN_USER/AppData/Local/Temp/pact_health_report.html
powershell.exe -Command "Start-Process 'C:\Users\$WIN_USER\AppData\Local\Temp\pact_health_report.html'"
```

Then offer to publish — see [your QA platform](#yourcompany-iq) below.

## Report Sections

| Section | Description |
|---------|-------------|
| Executive Summary | RAG status, KPI boxes with trend deltas, top 3 actions — visible immediately on page load |
| Blocked | Services blocked from can-i-deploy with days-blocked badge |
| Pending | Unverified pacts waiting for provider verification |
| Summary | Totals: participants, environments, blocked, pending |
| Environments | Deployed versions per environment |
| Gaps | Services missing from the broker (gap analysis from GitHub) |
| Inventory | All known services with tribe, team, Nirvana score |
| Nirvana | Per-service Pact Nirvana checklist breakdown. Includes "Max achievable" column (sourced from `.claude/pact-context.md` via `~/.pact-context-cache/`). Services without a context file show "Unknown — run /pact:assess". |
| Matrix | Consumer-provider verification matrix |
| History | Per-service Nirvana score grid across previous runs (datetime columns) |
| Action Plan | Priority-ordered remediation list: blocked → pending → no webhook → non-SHA → unknown tribe |
| Webhooks | All configured webhooks and their status |

Hidden example/test services (e.g. `Example API`, `frontend`) are hidden by default. Use the **"Show example services"** toggle in the nav bar to reveal them.

## YourCompany IQ

After opening the report locally, ask the user:

> "Upload this report to YourCompany IQ for easy sharing? (yes/no)"

**If yes:**

```bash
python3 "$SCRIPTS/upload_to_iq.py" --html "$WORKDIR/output/pact_health_report.html"
```

The script prints the IQ URL and calls `fetch_history.py register` automatically to persist the full run snapshot to `~/.pact-health-report/history.json`.

**If no:** skip silently.

**Notes:**
- `overwrite_option: keep` preserves each run as a dated snapshot — history accumulates naturally in YourCompany IQ
- The report is IQ-compliant: CSS-only interactivity, single self-contained file
- If the YourCompany IQ MCP tool is unavailable, warn the user and continue — do not block the workflow
- Direct API calls (Python/curl) require `User-Agent: Claude-Code/1.0` — Cloudflare blocks requests without it. The MCP tool sends this automatically.

## Atlassian MCP

After generating the report, offer to create a Jira ticket (project: `QAT`) for any P1/P2 action items, or update the contract testing Confluence index page:

- **Jira**: use `createJiraIssue` or `editJiraIssue` via Atlassian MCP — always resolve the current user first via `atlassianUserInfo` and set them as assignee
- **Confluence**: use `updateConfluencePage` to update the contract testing index with a summary of the latest report; find the page via `searchConfluenceUsingCql("space = QAT AND title = \"BE Contract testing - Index\"")`

If Atlassian MCP is unavailable, warn the user and show the IQ URL instead — do not block.

## Variation Guidance

Adapt the report run based on context:

- **First run (no history):** Stage 0 creates an empty history file. The History section shows a placeholder. This is expected. Run it a second time after uploading to IQ to see the trend row populate.
- **With gap analysis repos:** set `PACT_SCAN_REPOS` before running `run.sh`. Without it, the Gaps section only covers broker-known participants. With it, repos not yet onboarded are surfaced.
- **Without gap analysis repos:** skip the `PACT_SCAN_REPOS` step. The report is still complete for all broker participants.
- **WSL (Windows):** use the `powershell.exe` open command from the "Running the Report" section. Do not try `xdg-open` or `open` — they do not work in WSL.
- **macOS:** use `open output/pact_health_report.html` directly.
- **Investigating a specific blocked service:** the report identifies blocked services, but diagnosis belongs in `/pact:pact`. Use the health report to triage (who is blocked), then use `/pact:pact can-i-deploy` to find out why.

---

## Where This Fits

| Skill | When to use |
|-------|------------|
| **`/pact:pact`** | Any contract testing question or operation — Q&A, onboarding, publish, can-i-deploy, record deployment |
| **`/pact:review`** | Formal per-service setup audit — 10-dimension checklist, read-only, produces a report |
| **`/pact:health-report`** (this skill) | Company-wide picture — all participants, verification status, Nirvana scores, trend history, action plan |
| **`/pact:infra`** | Pact-broker infrastructure — secrets rotation, deployment, config changes, incidents |
