# PR Classification Rubric

**Source script:** `scripts/classify_content.py`

Every merged PR is classified into one of five categories. The classifier applies rules in priority order — first match wins. The category is shown on each PR row in the engineer card's "Work history" table, and the per-engineer counts make up the **Content breakdown** section of the card. The breakdown is informational — it surfaces "what kind of work shipped?" at a glance.

---

## Priority Order (top wins)

```
rollout > tooling > trivial > substantive > moderate
```

---

## Category Definitions

### Substantive

Real features, non-trivial bug fixes, migrations, integrations, or refactors that meaningfully change the system's behaviour or structure.

**Positive indicators:**
- Jira ticket linked in title or body (PROJ-NNN pattern)
- 40+ lines changed OR 3+ files changed
- Strong feature keywords in title: `implement`, `introduce`, `add support for`, `add endpoint`, `add service`, `add workflow`, `migrate`, `integrate`, `refactor`, `optimize`, `fix bug`, `resolve`
- Domain-specific keywords relevant to the stack

**Examples:**
- "Implement checkout flow retry logic" (Jira-linked, 250 LOC, 8 files)
- "Add Kafka consumer for order events" (Jira-linked, 180 LOC, 5 files)
- "Migrate payment service to new SDK" (Jira-linked, 400 LOC, 12 files)

---

### Moderate

Middle band — real work that doesn't hit the substantive bar. Ticketed PRs with small code changes, or non-ticketed PRs with meaningful size.

**Indicators:**
- 30+ LOC OR 3+ files, but without Jira linkage and substantive keywords
- Jira-linked but too small to be substantive (under 40 LOC, under 3 files)
- Incremental improvements, minor configuration changes, small bug fixes

**Examples:**
- "Fix null-pointer in payment handler" (no Jira, 15 LOC, 2 files — but real fix)
- "Update timeout config for downstream service" (Jira-linked, 5 LOC, 1 file)

---

### Rollout

Batch or fleet-wide operations — the same change applied across many repos or services. Real engineering effort but with lower per-unit depth.

**Indicators:**
- Title matches: "deploy to N repos", "add workflow to", "across N repos", "rollout", "batch update", "bulk update", "fleet update", "global update"

**Important:** one rollout PR counts as **one** rollout contribution, regardless of how many repos it touches.

**Examples:**
- "Deploy linting workflow to 45 repos"
- "Add CODEOWNERS file across all service repos"

---

### Tooling

Infrastructure for development — AI setup files, boilerplate, documentation, skill uploads, README edits.

**Indicators:**
- Mentions: CLAUDE.md, .claude/, skills/, boilerplate, skill upload, README, documentation

**Examples:**
- "Upload individual Claude environment to boilerplate repo"
- "Update CLAUDE.md with new project context"
- "Add /jira skill to setup"

---

### Trivial

Minimal changes with no real signal — typo fixes, dependency bumps without context, console.log removal.

**Indicators — ALL THREE must be true:**
1. Title/body matches a trivial keyword (typo, whitespace, bump, chore, version bump, upgrade dependency, lint fix, fix comment, remove console.log)
2. **No Jira ticket** in title or body
3. Under 20 lines changed AND 2 or fewer files

**Critical:** if a PR matches a trivial keyword but IS Jira-linked, it is bumped to **moderate** — the ticket signals real intent regardless of size. This prevents mis-classifying ticketed work as noise.

**Examples:**
- "Fix typo in README" (no Jira, 2 lines, 1 file) → trivial
- "chore: bump version to 1.2.3" (no Jira, 1 line, 1 file) → trivial
- "chore: PROJ-123 bump version" (Jira-linked) → moderate (not trivial)

---

## Per-PR Overrides

When the heuristic mis-classifies a known PR, override it in `data/pr-overrides.yaml`:

```yaml
overrides:
  "https://github.yourcompany.com/your-org/your-repo/pull/NNN": "substantive"
```

The classifier checks the overrides first — they always win over heuristics. See `templates/pr-overrides.yaml.example` for the format.

---

## Tuning Tips

- **Too many trivials?** Lower the LOC threshold, or tighten `TRIVIAL_PAT` in `config.py`.
- **Too many moderates?** Raise the substantive bar (require Jira linkage + size, not just size).
- **Domain keywords missing?** Extend `SUBSTANTIVE_KWS` in `config.py` with keywords specific to your stack.

---

## Implementation Reference

**File:** `scripts/classify_content.py`

Key functions:
- `classify_one(pr, jira_key_re, pr_overrides)` — applies the priority rules; checks overrides first
- `classify_prs(prs, project_keys, pr_overrides)` — fans out across an engineer's PR list and tallies counts

Key patterns (in `config.py`, adapt to your stack):
- `ROLLOUT_PAT` — regex for rollout/batch titles
- `TOOLING_PAT` — regex for tooling/boilerplate titles
- `TRIVIAL_PAT` — regex for trivial keywords
- `SUBSTANTIVE_KWS` — regex for strong feature signals
- `JIRA_KEY_RE` — built from `roster.yaml::jira.project_keys`
