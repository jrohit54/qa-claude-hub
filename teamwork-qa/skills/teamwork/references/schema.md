# teamwork DB schema reference

Schema: `teamwork`. Default port: `5434` (set by `docker-compose.yml`; override with `TEAMWORK_PG_PORT`).

Canonical DDL lives at `toolshed/teamwork/src/teamwork/db/schema.py` — when in doubt, read that file.

## Tables

| Table              | Purpose                                            | Key columns                                                                                                                                                                                                                                                                                                                                         |
| ------------------ | -------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `jira_tickets`     | Tickets with summary, description, status, links   | `ticket_key`, `team_slug`, `status`, `status_category`, `issue_type`, `summary`, `description`, `assignee_id`, `reporter_id`, `components TEXT[]`, `labels TEXT[]`, `linked_issues JSONB`, `comments JSONB`, `board_id`, `sprint_name`, `created_at`, `updated_at`, `resolved_at`                                                                   |
| `github_prs`       | PRs with reviews, body, size                       | `repo_full_name`, `pr_number` (composite PK), `title`, `body_excerpt`, `state`, `author_login`, `team_slug`, `additions`, `deletions`, `changed_files`, `reviews JSONB`, `review_comments JSONB`, `created_at`, `merged_at`, `closed_at`                                                                                                            |
| `classifications`  | LLM-generated tags per ticket / PR / incident      | `entity_type` (`jira_ticket`/`github_pr`/`incident`), `entity_key`, `work_type`, `scope_area`, `scope_summary`, `is_followup_fix`, `description_quality INT 1-5`, `risk_level`, `has_tests`, `review_quality`, `root_cause_category`, `trigger_type`, `failure_mode`, `prevention_category`, `customer_impact_level`, `model_used`, `classified_at` |
| `confluence_pages` | Pages and comments                                 | `page_id`, `space_key`, `title`, `author_id`, `status`, `team_slug`, `comments JSONB`, `version`, `created_at`, `updated_at`                                                                                                                                                                                                                        |
| `incidents`        | Production-incident docs (parsed `.docx` / `.pdf`) | `ticket_key` (PK), `severity`, `service_name`, `summary`, `source_files TEXT[]`, `imoc_summary`, `executive_summary`, `root_cause`, `resolution`, `timeline JSONB`, `action_items JSONB`, `full_text`, `incident_date`, `parsed_at`                                                                                                                 |
| `team_members`     | Cross-platform identity (Atlassian + GitHub)       | `display_name`, `atlassian_id`, `github_login`, `email`, `team_slug`, `source`, `active`, `discovered_at`                                                                                                                                                                                                                                           |
| `discovered_repos` | Repos active per team                              | `repo_full_name` (PK), `discovered_via`, `team_slug`, `first_seen_at`, `last_active_at`, `active`                                                                                                                                                                                                                                                   |
| `jira_status_map`  | Status name → category mapping                     | `status_name`, `category` (`Done`/`Abandoned`/`WIP`/`Planned`/`Backlog`)                                                                                                                                                                                                                                                                            |
| `sync_state`       | Per-source sync watermarks                         | `source`, `team_slug`, `last_synced_at`, `last_run_id`, `record_count`                                                                                                                                                                                                                                                                              |

## Allowed values (CHECK constraints)

- `classifications.entity_type`: `jira_ticket`, `github_pr`, `incident`
- `classifications.work_type`: `feature`, `bugfix`, `infra`, `docs`, `chore`
- `classifications.risk_level`: `low`, `medium`, `high`
- `classifications.description_quality`: integer in `[1, 5]` (NOT a text enum — `1` is worst, `5` is best)
- `classifications.review_quality`: `rubber-stamp`, `substantive`, `thorough`
- `incidents.severity`: `SEV1`, `SEV2`, `SEV3`, `SEV4`, `IR` (NOT `low`/`high`/`critical` — those are `risk_level`, on a different table)
- `jira_status_map.category`: `Done`, `Abandoned`, `WIP`, `Planned`, `Backlog` (use `jira_tickets.status_category` as the join key, not the raw `status` text)
- `team_slug`: `seo`, `platform` (extend by editing `config/teams.yaml` in both the plugin and `toolshed/teamwork`)

## Cross-table joins you'll use often

```sql
-- Work-type breakdown for a team's tickets over the last 90 days.
-- The entity_type filter is mandatory: classifications also stores rows for
-- PRs and incidents whose entity_key may collide with ticket keys, so without
-- it the count double-bills any ticket that also has an incident or PR row.
SELECT work_type, count(*) AS n
FROM teamwork.classifications c
JOIN teamwork.jira_tickets t
  ON c.entity_key = t.ticket_key
 AND c.entity_type = 'jira_ticket'
WHERE t.team_slug = :team
  AND t.created_at > NOW() - INTERVAL '90 days'
GROUP BY 1
ORDER BY 2 DESC;

-- Similar prior tickets by component + label overlap.
SELECT t.ticket_key, t.summary, c.work_type, c.risk_level
FROM teamwork.jira_tickets t
JOIN teamwork.classifications c
  ON c.entity_type = 'jira_ticket'
 AND c.entity_key  = t.ticket_key
WHERE t.team_slug = :team
  AND t.ticket_key <> :current_ticket
  AND (
    t.components && (SELECT components FROM teamwork.jira_tickets WHERE ticket_key = :current_ticket)
    OR t.labels   && (SELECT labels     FROM teamwork.jira_tickets WHERE ticket_key = :current_ticket)
  )
ORDER BY t.updated_at DESC
LIMIT 3;

-- Open Jira tickets flagged poor quality (last 30d).
-- description_quality is INTEGER 1..5 (lower = worse); rubber-stamp is the
-- weakest review_quality enum value. PR-side quality lives on the same
-- classifications table — query it separately by joining github_prs and
-- filtering c.entity_type = 'github_pr'.
SELECT entity_type, count(*)
FROM teamwork.classifications c
JOIN teamwork.jira_tickets t
  ON c.entity_type = 'jira_ticket'
 AND c.entity_key  = t.ticket_key
WHERE (c.description_quality <= 2 OR c.review_quality = 'rubber-stamp')
  AND c.classified_at > NOW() - INTERVAL '30 days'
  AND t.status_category NOT IN ('Done', 'Abandoned')
GROUP BY 1;

-- Prior incidents touching the same service / component.
-- incidents.severity is SEV1..IR — sort by explicit rank, not lexically.
SELECT i.ticket_key, i.severity, i.service_name, i.summary, i.incident_date
FROM teamwork.incidents i
WHERE i.service_name = :service_name
   OR i.ticket_key IN (
     SELECT linked.value::text
     FROM teamwork.jira_tickets t,
          jsonb_array_elements_text(t.linked_issues) AS linked(value)
     WHERE t.ticket_key = :current_ticket
   )
ORDER BY
  CASE i.severity
    WHEN 'SEV1' THEN 1
    WHEN 'SEV2' THEN 2
    WHEN 'SEV3' THEN 3
    WHEN 'SEV4' THEN 4
    WHEN 'IR'   THEN 5
    ELSE 6
  END,
  i.incident_date DESC;
```

## Notes

- `linked_issues` on `jira_tickets` is `JSONB`, not a text array — flatten it via `jsonb_array_elements_text` (or `_array_elements`) when joining.
- `github_prs` has a composite primary key `(repo_full_name, pr_number)`; the `entity_key` in `classifications` for a PR is `repo_full_name + '#' + pr_number` (verify with `\d teamwork.classifications` if unsure).
- Date columns are `timestamptz`; always compare against `NOW() - INTERVAL '...'` rather than client-side dates.
- Empty classifications usually mean `teamwork classify --team <slug>` hasn't been run since the last collection. The skill should report this gracefully (see `error-handling.md`).
- The DB is local-only — never commit credentials or the `teamwork-data` Docker volume.
