# Quality Signals Rubric

Three signals derived from each engineer's merged PRs in the report period. They appear as individual rows in the **QAF quality signals** section of the engineer card, each shown as a raw rate or average alongside the engineer's own 4-quarter trend.

## 1. Test Inclusion Rate

**What it measures:** the percentage of code PRs that include at least one test file change.

**Numerator:** code PRs with a test file among their changed files.
**Denominator:** code PRs (at least one source file matching an extension in `config.CODE_EXTENSIONS`).

**Test file detection:** matches `TEST_FILE_RE` in `config.py` — covers JS/TS (`.test.`, `.spec.`, `__tests__/`), Java (`*Test.java`), Ruby (`*_spec.rb`, `*_test.rb`), Python (`test_*.py`), Storybook (`.stories.`), Playwright (`.feature`), k6 (`.k6.ts`), Detox (`.ui.test.ts`), WDIO (`wdio.conf.`), Pact (`.pact.`).

**Card label:** `Test inclusion %`

## 2. CI Compliance Rate

**What it measures:** the percentage of merged PRs that had a green CI pipeline at merge time.

**Numerator:** merged PRs where `ci_state` is not `FAILURE` or `ERROR`.
**Denominator:** all merged PRs in the report period.

**CI state comes from:** the `statusCheckRollup.state` field in the GraphQL response for the PR's last commit. This captures both GitHub Actions and Jenkins status contexts.

**Card label:** `CI compliance %`

## 3. PR Description Quality

**What it measures:** the average 1–5 LLM-evaluated quality score of PR descriptions.

**Rubric** (from `score_descriptions_llm.py`, copied from `qa-project-report`):
- **1 — Empty/meaningless:** no description, single word ("fix", "update")
- **2 — Minimal:** auto-generated content only, single sentence restating title
- **3 — Adequate:** explains what changed, some structure, proportional to change size
- **4 — Good:** what AND why, mentions testing approach, well-structured
- **5 — Excellent:** thorough explanation + AC validation + testing evidence + screenshots for UI

The LLM scorer strips auto-generated content (CodeRabbit summaries, template boilerplate) before scoring the human-written contribution. PRs without enough merged context to evaluate are excluded from the average.

**Card label:** `Description quality avg (1–5)`

## Squad rollups

Each squad card shows the squad-level average for these three signals — `Squad test inclusion %`, `Squad CI compliance %`, `Squad description quality avg`. These are simple unweighted averages across all engineers in the squad who had at least one merged code PR in the period.

## When the section is hidden

For Engineering Managers with zero merged PRs in the period, the QAF quality signals section is hidden on the personal card (the squad rollup section still shows). This avoids displaying empty/meaningless rows for EMs who weren't directly committing code.
