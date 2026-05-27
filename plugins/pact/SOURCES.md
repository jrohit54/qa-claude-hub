# Knowledge Sources

Documents the origin and update procedure for each embedded knowledge source.
Run `bash scripts/update-sources.sh` to refresh pact-broker-actions, pact-broker-upstream, and (optionally) yourcompany-context in one step.
After any update: bump the patch version in `.claude-plugin/plugin.json` and submit a PR.

---

## pact-broker-infra

**What**: Your company's pact-broker deployment docs — configuration in use, operational runbook,
API surface, flows (can-i-deploy, webhooks, contract publishing, verification).

**Source**: `github.yourcompany.com/QA/pact-broker` (deployment repo)

**How to update** (Claude can follow these steps when asked):

```bash
# 1. Clone the repo if not already cloned (any local directory)
gh repo clone QA/pact-broker --hostname github.yourcompany.com

# 2. Update to latest main branch
cd pact-broker
git fetch --prune && git switch main && git pull --rebase

# 3. Install the repo2docs skill (from github.com/yourcompany/architecture plugin)
#    Skip if already installed:
#    /plugin install architecture@yourcompany
#
#    Then run repo2docs inside the pact-broker directory:
#    claude   →   /repo2docs

# 4. Copy the generated docs into the plugin knowledge directory
#    (replace <plugin-dir> with the path where claude-hub is cloned)
cp -r docs/. <plugin-dir>/plugins/pact/knowledge/pact-broker-infra/
```

**Update trigger**: Broker version upgrade at your company, Helm config change, runbook update.

---

## pact-broker-upstream

**What**: Full upstream pact-broker feature reference at the pinned version — all available
environment variables with defaults, WIP pacts, pending pacts, webhook retry schedule,
version selectors, and API pagination.

**Source**: `https://github.com/pact-foundation/pact_broker` at tag `v2.117.1`

**Current pin**: `v2.117.1`

**How to update** (automated — Claude can run this):

```bash
# From the plugins/pact directory:
bash scripts/update-sources.sh
```

**Manual command** (if update-sources.sh is unavailable):
```bash
TMPDIR=$(mktemp -d)
git clone --depth 1 --filter=blob:none --sparse --quiet \
  https://github.com/pact-foundation/pact_broker.git \
  --branch v2.117.1 "$TMPDIR"
git -C "$TMPDIR" sparse-checkout set --no-cone 'docs/**' 'README.md'
cp -r "$TMPDIR/docs/." knowledge/pact-broker-upstream/
cp "$TMPDIR/README.md" knowledge/pact-broker-upstream/README.md
rm -rf "$TMPDIR"
```

**Update trigger**: When YourCompany upgrades the pact-broker version. Change the tag in
`scripts/update-sources.sh` and in the manual command above to the new version tag.

---

## pact-broker-actions

**What**: Reusable GitHub Actions for Pact Broker interactions (`record-deployment` action).

**Source**: `github.yourcompany.com/QA/pact-broker-actions`

**How to update** (automated — Claude can run this):

```bash
bash scripts/update-sources.sh
```

**Update trigger**: When a new action is added to `QA/pact-broker-actions` or an
existing action is modified.

---

## yourcompany-context

**What**: YourCompany-specific operational knowledge — integration map, service Nirvana
checklist, webhook status, CI pattern, pitfalls, Confluence references, and the
canonical Pact Nirvana flow diagram.

**Source**: Curated snapshot. Each file documents a different aspect of the live YourCompany
contract testing setup. The table below shows where to get current data for each file:

| File | How to get current data |
|------|------------------------|
| `architecture.md` | Pact Broker matrix (`/matrix`) + service repos on GHE for Pact versions |
| `webhooks.md` | `pact-broker list-webhooks` (via `/pact:pact` or `pact-broker` CLI) |
| `pitfalls.md` | Accumulated from debugging sessions; add new entries as issues are found |
| `ci.md` | CI workflow files in each service repo (`.github/workflows/`) |
| `compatibility-matrix.md` | Pact library changelogs + Pact Nirvana docs; update when a new library version gains step 5–8 support |
| `confluence-refs.md` | Confluence search: `space = QAT AND label = "contract-testing"` |
| `kibana.md` | Validated manually against live Kibana — update if index name, field names, or log patterns change |
| `nirvana-flow.md` | Derived from `assets/nirvana-flow.mmd` — update ASCII when the Mermaid source changes |

**How to update**:

For any contributor (no special setup required):
1. Gather the current data from the sources above (live Pact Broker, GHE, Confluence).
2. Edit the relevant files directly under `plugins/pact/knowledge/yourcompany-context/`.
3. Submit a PR to `QA/claude-hub`.

For the plugin author (if you maintain a local copy of these docs):
```bash
COMPANY_CONTEXT_SRC=/path/to/your/contract-testing-docs bash scripts/update-sources.sh
```

**Update trigger**: After changes to the Nirvana checklist, webhook status, or pitfall list.

> **`/pact:plan` dependency notice**: the following files are consumed by the planning skill
> and must be reviewed whenever their respective source data changes:
>
> | File | Consumed for | Review when |
> |------|-------------|-------------|
> | `architecture.md` | Existing integration map, roles, Nirvana checklist per pair | Any service onboards or completes a Nirvana step |
> | `pitfalls.md` | Annotating tickets with known risks | New gotcha discovered during debugging |
> | `nirvana-flow.md` | Milestone ordering and dependencies | Flow changes (new step, removed step, resequence) |
> | `ci.md` | CI pattern details inside ticket descriptions | Any service changes its workflow structure |
> | `webhooks.md` | Webhook ticket: existing webhooks, PAT scope, payload format | Webhook added, rotated, or broken |
>
> After updating any of these files, re-read `skills/plan/SKILL.md` and `skills/plan/references/ticket-templates.md`
> to verify the instructions still match the updated data. If a new pattern was introduced (e.g. a third
> trigger mechanism for record-deployment), update the ticket template to reflect it.

---

## Confluence Documentation

**What**: The [Pact Plugin for Claude Code](https://yourcompany.atlassian.net/wiki/spaces/QAT/pages/82707841031/Pact+Plugin+for+Claude+Code) page in the QAT space — scenario-oriented guide for QA team and squad developers.

**Page ID**: `82707841031`

**How to update**:

Use the Atlassian MCP `updateConfluencePage` tool:
```
updateConfluencePage(
  cloudId="yourcompany.atlassian.net",
  pageId="82707841031",
  contentFormat="markdown",
  body=<updated content>,
  versionMessage="<what changed>"
)
```

Alternatively, run `/pact:infra` and ask: "Update the Confluence plugin documentation page."

The page mirrors the `README.md` structure. When updating, keep both in sync.

**Update triggers**:
- Skill added, renamed, or removed
- Install command or prerequisite changes
- Knowledge base sources change (new source added or removed)
- Common scenarios change significantly

---

## assets/nirvana-flow.mmd

**What**: Mermaid source for the Pact Nirvana flow diagram — single source of truth for
the visual showing consumer, provider, and broker interactions. Used in `README.md`
(rendered by GitHub) and exported to `assets/nirvana-flow.png` for Confluence/presentations.

**Source**: Curated. Edit `assets/nirvana-flow.mmd` directly when the flow changes.

**Requires mmdc** (one-time install):
```bash
npm install -g @mermaid-js/mermaid-cli
```

**How to update**:
```bash
# 1. Edit assets/nirvana-flow.mmd

# 2. Regenerate PNG:
bash scripts/generate-diagram.sh

# 3. Update ASCII version to match:
#    Edit knowledge/yourcompany-context/nirvana-flow.md

# 4. Upload the PNG to Confluence page 82707841031 as an attachment named nirvana-flow.png.
#    The "The Pact Nirvana flow" section on that page references it by filename.
#
#    Via Confluence UI (simplest):
#      Open the page in edit mode → Insert → Files and images → Upload → assets/nirvana-flow.png
#      If a previous version exists, re-uploading with the same filename replaces it.
#
#    Via API (requires Atlassian API token):
#      ATLASSIAN_TOKEN=<your-token>
#      curl -s -X POST \
#        "https://yourcompany.atlassian.net/wiki/rest/api/content/82707841031/child/attachment" \
#        -H "Authorization: Bearer $ATLASSIAN_TOKEN" \
#        -H "X-Atlassian-Token: no-check" \
#        -F "file=@assets/nirvana-flow.png;type=image/png" \
#        -F "minorEdit=true"
#
#    Note: the Atlassian MCP updateConfluencePage tool cannot upload binary attachments.
#    PNG upload is always a manual or curl step.

# 5. If the Nirvana step → dimension mapping changed:
#    Update the table in skills/review/SKILL.md (Output Format section)
```

**Update trigger**: When the Pact Nirvana flow changes at your company — new step confirmed,
step removed, or sequence changed.

---

## Full Update Workflow

Claude can execute these steps when asked to "update the knowledge base" or "update the plugin":

```bash
# Step 1: Automated sources (pact-broker-actions, pact-broker-upstream)
# From the plugin root directory (plugins/pact):
bash scripts/update-sources.sh

# Step 1b: Regenerate flow diagram (if assets/nirvana-flow.mmd changed)
bash scripts/generate-diagram.sh
# Then:
#   - Update knowledge/yourcompany-context/nirvana-flow.md ASCII version to match
#   - Upload assets/nirvana-flow.png as an attachment to Confluence page 82707841031
#     (replaces the previous version if the filename is the same — see "assets/nirvana-flow.mmd"
#     section above for the UI and curl procedures)

# Step 2: pact-broker-infra (requires repo2docs skill)
# 2a. Clone or update the deployment repo:
gh repo clone QA/pact-broker --hostname github.yourcompany.com   # if not cloned yet
# OR: cd pact-broker && git fetch --prune && git switch main && git pull --rebase

# 2b. Run repo2docs (Claude Code skill from github.com/yourcompany/architecture):
cd pact-broker
claude   # then invoke: /repo2docs

# 2c. Copy generated docs back to the plugin:
cp -r docs/. <plugin-dir>/plugins/pact/knowledge/pact-broker-infra/

# Step 3: Review what changed
cd <plugin-dir>
git diff plugins/pact/knowledge/

# Step 3b: If any file referenced by /pact:plan changed, re-read those skill files:
#   skills/plan/SKILL.md → "Knowledge Files" section lists which files the skill reads per phase
#   skills/plan/references/ticket-templates.md → contains inline instructions derived from
#     webhooks.md and pact-broker-actions/record-deployment/action.yml
#
# Files that trigger a plan-skill review:
#   yourcompany-context/architecture.md, yourcompany-context/ci.md, yourcompany-context/webhooks.md,
#   yourcompany-context/nirvana-flow.md, yourcompany-context/pitfalls.md,
#   pact-broker-actions/record-deployment/action.yml

# Step 4: Bump patch version and commit
# Edit plugins/pact/.claude-plugin/plugin.json — increment patch version (e.g. 2.0.3 → 2.0.4)
git add plugins/pact/knowledge/ plugins/pact/.claude-plugin/plugin.json
git commit -m "chore(pact): refresh knowledge sources"
git push

# Step 5: Update Confluence documentation (if structure changed)
# If any of the following changed: skills, install command, prerequisites, knowledge sources
# Run /pact:infra and ask to update the Confluence documentation (page ID: 82707841031)
# OR use updateConfluencePage via Atlassian MCP directly — see "Confluence Documentation" above
```

**Note on repo2docs**: The skill is distributed as part of the `architecture` plugin at
`github.com/yourcompany/architecture`. Install it with:
```bash
/plugin install architecture@yourcompany
```
Then run `/repo2docs` from within the target repository directory in a Claude Code session.

---

## When to update pact-specialist.md

**Trigger**: A new subdirectory is added under `knowledge/` (e.g. `knowledge/new-domain/`).

**Action**:
1. Add the new Glob pattern to `agents/pact-specialist.md` in the Tier 1 loading section.
2. Add a row to the "Knowledge coverage" table in `agents/pact-specialist.md` showing the directory and its status.
3. Bump the plugin minor version in `.claude-plugin/plugin.json`.

Without this, the pact-specialist agent will silently ignore the new knowledge directory.

**Note on file size**: Each knowledge file loaded in Tier 1 consumes context window space. After running `/repo2docs`, verify that no individual file in `knowledge/pact-broker-infra/` exceeds approximately 500 lines. If a file is larger, split it or remove non-essential content before committing.

**Files covered by Tier 1 Globs** (verified 2026-05-04):
- `knowledge/yourcompany-context/` — 8 files, approximately 2,400 lines
- `knowledge/pact-broker-infra/` — 11 files, approximately 700 lines
- `knowledge/pact-broker-infra/flows/` — 7 files, approximately 260 lines
- `knowledge/review-audit-checklist.md` — 1 file, approximately 150 lines
