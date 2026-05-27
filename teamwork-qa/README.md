# teamwork-qa

A Claude Code plugin that gives QA flows historical, team-scope context.

The plugin bundles the [`teamwork`](https://github.yourcompany.com/toolshed/teamwork) CLI as a pre-built Linux x86_64 binary so installing the plugin is enough — no Python, no `uv`, no `pip` on the host. The `/teamwork` skill calls the bundled binary and returns a "historical context" block that downstream QA skills (e.g. `quality-accountability`) quote into Jira comments.

This plugin is **mandatory for Alfred** (`alfred-qa` webhook listener) — the dispatcher prompt requires `/teamwork` to run first on every event so each Jira comment leads with a "Heads up from history" section before the per-trigger skill speaks.

## What you get

- `/teamwork` skill — `status`, `insights --team <slug>`, ad-hoc SQL `query "<sql>"`
- Pre-built `teamwork` binary at `${CLAUDE_PLUGIN_ROOT}/bin/teamwork-linux-x86_64`
- `docker-compose.yml` for the local PostgreSQL dependency
- `config/teams.yaml` mirror of the canonical team registry

## Host requirements

- Linux x86_64 (the only platform shipped today; macOS / arm64 contributors should open an issue)
- Docker (for the local Postgres on port 5434) — optional if you point at a remote DB
- `JIRA_*`, `GHE_TOKEN`, `CONFLUENCE_*`, `SONNET_LLM_CLASSIFICATION_KEY` env vars set on the host so `teamwork collect` / `classify` can populate the DB

## Setup

```bash
# 1) Install via the QA Tribe marketplace
/plugin marketplace add github.yourcompany.com:QA/claude-hub
/plugin install teamwork-qa@qa-team

# 2) Bring up the local Postgres
docker compose -f "${CLAUDE_PLUGIN_ROOT}/docker-compose.yml" up -d

# 3) First-time data load (run from the toolshed/teamwork checkout, not the plugin)
cd ~/Documents/projects/teamwork
uv run teamwork init
uv run teamwork collect all --team seo
uv run teamwork classify --team seo
```

The plugin's bundled binary is read-only — for collection / classification you still run `teamwork` from the source checkout, because those flows hit the live Jira / GHE / Confluence APIs and benefit from the regular release cadence.

For day-to-day reads inside Claude Code, `/teamwork` is enough.

## Refreshing the binary

See [`skills/teamwork/references/release-process.md`](skills/teamwork/references/release-process.md). One-line summary: `pyinstaller --onefile` against `toolshed/teamwork`, copy `dist/teamwork` into `bin/teamwork-linux-x86_64`, bump `version` in `plugin.json`.
