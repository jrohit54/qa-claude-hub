---
name: teamwork
description: |
  Use BEFORE any QA reasoning that needs team scope or historical context — what kind of work this team typically does,
  similar prior incidents, recurring quality issues, work-type distribution. Auto-triggers on incident review,
  pre-merge PR review, sprint refinement, or any prompt mentioning a Jira ticket key + team slug. This skill is
  mandatory for Alfred-dispatched flows: every Jira comment must lead with a "Heads up from history" section drawn
  from /teamwork output before the per-trigger skill speaks.
user_invocable: true
args: Optional — natural-language question, or `status`, `insights`, or a SQL string for direct passthrough.
---

# /teamwork — historical team-scope context

You are helping a downstream QA skill (or a human reader) understand the **scope of an engineering team** by
querying Your company's `teamwork` Postgres collector. You return a compact "historical context block" that the
caller can paste into a Jira comment or use as context for further reasoning.

The collector ingests Jira tickets, GitHub Enterprise PRs, Confluence pages, and incident docs — then LLM-classifies
each item by `work_type`, `risk_level`, `description_quality`, and `review_quality`. Your job is to **read** that
data, not collect it. (Collection runs out-of-band from the `toolshed/teamwork` checkout.)

## How to invoke the bundled CLI

The plugin ships a pre-built Linux x86_64 binary. Use it directly — do **NOT** try to `uv run teamwork` or look
for Python on the host.

```bash
TW="${CLAUDE_PLUGIN_ROOT}/bin/teamwork-linux-x86_64"

# Health check — always run this first.
$TW status

# Pre-baked rollups for a team.
$TW insights --team {team} --json-output

# Ad-hoc SQL.
$TW query "SELECT ... FROM teamwork.<table>"
```

If `$TW status` fails (DB unreachable, binary missing, exit code ≠ 0), **do not raise** — emit
`No historical context available.` and stop. Alfred dispatches must never be blocked by an unreachable DB.
See `references/error-handling.md` for the full failure matrix.

## Standard prompt → output flow

When called with a ticket key + team slug (the Alfred path), produce **exactly** this block:

```markdown
## Heads up from history

- <≤15-word bullet about a similar prior incident or pattern>
- <≤15-word bullet about a recurring quality flag for this team>

<details>
<summary>Full historical readout</summary>

- Work-type breakdown (90d): features X% / bugfixes Y% / infra Z% / chores W%
- Similar prior tickets: KEY-1, KEY-2 (1-line context each)
- Open quality flags: <count> tickets with description_quality<=2, <count> with review_quality='rubber-stamp'

</details>
```

Two bullets up top is the floor and the ceiling. Anything longer belongs inside the `<details>` block — Alfred
wraps that in an ADF expand block before posting.

When called as `/teamwork status` or `/teamwork insights --team <slug>` directly (human user, not Alfred),
return the raw CLI output. Don't reformat.

## Required queries (run in this order)

1. **Status** — `$TW status`. If exit code ≠ 0 or output mentions "could not connect", abort with
   `No historical context available.`
2. **Work-type distribution (90d)** — the `entity_type` filter is mandatory; without it, incidents and PRs whose
   `entity_key` collides with a ticket key get double-counted.
   ```sql
   SELECT work_type, count(*)
   FROM teamwork.classifications c
   JOIN teamwork.jira_tickets t
     ON c.entity_key = t.ticket_key
    AND c.entity_type = 'jira_ticket'
   WHERE t.team_slug = '{team}'
     AND t.created_at > NOW() - INTERVAL '90 days'
   GROUP BY 1 ORDER BY 2 DESC;
   ```
3. **Similar prior tickets** — match on component, labels, and linked-issue overlap with `{ticket_key}`. Cap at
   3 tickets, prefer ones with `risk_level = 'high'` or that have linked incidents. (`risk_level` enum is
   `low`/`medium`/`high` — there is no `critical`. For incidents, severity uses a different enum: `SEV1`–`SEV4`/`IR`.)
4. **Open quality flags for the team (last 30d)** — count classifications with `description_quality <= 2`
   (it's an INTEGER 1–5, not a text enum) or `review_quality = 'rubber-stamp'` where the underlying ticket
   is still open (`t.status_category NOT IN ('Done', 'Abandoned')`).
5. **Recurring miss patterns** — if `$TW incidents` data exists, surface any prior incidents whose `service_name`
   or affected component overlaps with the current ticket.

See `references/schema.md` for the full table reference.

## Inputs you can rely on

When the dispatcher calls you, the prompt will include both `{ticket_key}` (e.g. `MBNXT-12345`) and `{team}`
(e.g. `seo`, `platform`). Slugs match `config/teams.yaml`.

If only a free-form question is provided (human user), translate it into one or two SQL queries via `$TW query`
and explain your reasoning in 1-2 sentences before showing the result.

## What you do NOT do

- **No comment posting.** This skill returns text; the caller (e.g. Alfred) posts to Jira. The dedup contract
  in `alfred-qa` keys on `[AI-*]` tags — `/teamwork` does not own one.
- **No data collection / classification.** Those run from the `toolshed/teamwork` checkout via GitHub Actions
  and an explicit `teamwork classify` invocation. The bundled binary is read-only-by-convention even though
  `query` accepts arbitrary SQL.
- **No long prose.** Two bullets up top, drill-down inside `<details>`, full stop. Skim-friendliness is the
  whole point — readers see this section _before_ the skill that generated it.

## References

- `references/schema.md` — canonical table / column reference, sample SQL.
- `references/error-handling.md` — failure modes (DB down, no data yet, classification empty) and what to emit.
- `references/release-process.md` — how to refresh the bundled binary when teamwork ships.
