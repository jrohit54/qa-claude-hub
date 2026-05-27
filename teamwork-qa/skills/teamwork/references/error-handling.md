# /teamwork error handling

This skill is on the **critical path for Alfred dispatches**. A failure here must NEVER block the downstream
quality-accountability skill from posting its Jira comment. The default failure mode is "report no context and
move on," not raise.

## Failure matrix

| Symptom                                                               | Probable cause                                             | What to emit                                                                                                                             |
| --------------------------------------------------------------------- | ---------------------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------- |
| `$TW status` exits non-zero                                           | Postgres unreachable, port mismatch, binary not executable | `No historical context available. (teamwork status: <stderr tail>)`                                                                      |
| Binary not found at `${CLAUDE_PLUGIN_ROOT}/bin/teamwork-linux-x86_64` | Plugin not fully installed, or wrong host arch             | `No historical context available. (teamwork binary missing — plugin not installed for this platform)`                                    |
| `$TW status` succeeds but tables empty                                | First-run / collection hasn't been run yet                 | `No historical context available. (teamwork DB present but empty — run \`teamwork collect all --team <slug>\` from the source checkout)` |
| `$TW query` returns 0 rows                                            | Team has no recent activity / classifications stale        | Render the heads-up block with `(no signal)` placeholders rather than skipping the section.                                              |
| `$TW classify` was never run                                          | `classifications` table empty                              | `No quality flags available — run \`teamwork classify --team <slug>\` from the source checkout to populate.`                             |
| Permission denied on binary                                           | `chmod +x` wasn't applied during plugin install            | `No historical context available. (teamwork binary not executable — chmod +x ${CLAUDE_PLUGIN_ROOT}/bin/teamwork-linux-x86_64)`           |

## Why the graceful path matters

Alfred's dispatcher prompt (see `alfred-qa/src/alfred/dispatcher.py:_build_prompt`) requires `/teamwork` to run
**before** the framework skill. If `/teamwork` raises, the framework skill never runs and Jira gets no comment.
That's a worse outcome than a comment with no historical context.

The contract is:

1. Run the health check.
2. Run the queries.
3. If anything fails, emit a single human-readable line starting with `No historical context available.` and
   exit successfully so the next step continues.
4. Never throw. Never call `claude` itself. Never retry — Alfred will retry the whole chain on the next webhook
   if needed.

## Diagnosing problems for a human

If a human user runs `/teamwork status` and sees a failure, suggest the following in order:

1. `docker compose -f "${CLAUDE_PLUGIN_ROOT}/docker-compose.yml" up -d` — bring Postgres up.
2. `cd ~/Documents/projects/teamwork && uv run teamwork init` — create schema.
3. `uv run teamwork collect all --team seo && uv run teamwork classify --team seo` — populate.
4. Re-run `/teamwork status`.

Do **NOT** suggest re-installing the plugin unless step 1–3 don't fix it — usually it's a stopped Docker
container, not a plugin issue.
