# Claude Hub - Project Rules

## Contributing
- Always read `CONTRIBUTING.md` before adding or modifying skills in this repo. Follow the structure and process defined there.

## Personal Setup
- When contributing a new skill to this repo, suggest updating the contributor's personal skills inventory (e.g. `personal/<name>/skills.md`) if one exists.

## Git Hygiene

- **Before creating a branch**: `git fetch --prune`, `git switch main`, `git pull --rebase`. Never branch from another feature branch.
- **Create branches with `git switch -c`** (not `git checkout -b`).
- **Branch naming**: `<ticket-id>/type-short-description` — e.g., `QAT-351/feat-share-skill-commit-guidelines`. No ticket? Omit the ticket and slash: `feat-git-guidelines-plugin`.
- **Before pushing**: run `git fetch --prune` first, then two checks: (1) `git log HEAD..origin/main --oneline` — if main moved ahead, `git rebase origin/main`; (2) `git log origin/main..HEAD --oneline` — if unintended commits appear, `git rebase --onto origin/main <last-unintended-commit> HEAD`.
- **Stage explicitly**: always `git add <file>` by name — never `git add .` or `git add -A`.
- **Verify staged content belongs to this task**: after staging, run `git diff --staged` and confirm every change was made in this session for this ticket. If a change is unrecognized (manual edit, different session, different ticket), ask the user before including it. Use `git add -p <file>` to stage individual hunks when a file has changes from multiple tasks.
- **Pull with rebase**: always `git pull --rebase` to keep history linear.
- **Never commit directly to the default branch**: all changes go through a PR.
- **Fork workflow** (when upstream exists): `git fetch upstream && git switch main && git rebase upstream/main && git push origin main` before branching.

## Commit Messages

- Explain **WHY**, not WHAT — the diff already shows what changed.
- Use conventional commits: `feat:`, `fix:`, `docs:`, `chore:`, `refactor:`, `test:`
- Never add AI co-authorship (`Co-Authored-By`) to commits.

## Pull Requests

- **Title**: `<type>(<ticket-id>): <what this achieves>` — outcome, not action. Apply the "So What?" test.
- **Description must answer: why should this be merged?** Not a list of what was done.
- **Start with the ticket link**: `**Ticket:** [QAT-351](https://yourcompany.atlassian.net/browse/QAT-351)` — first line of the description, before any section. No ticket? Omit entirely.
- **4 sections**: (1) Why merge this (1–3 sentences on the goal/gain); (2) What changed (2–4 bullets, high-level only); (3) How to test (specific runnable steps, not "manual testing"); (4) Notes for reviewer (optional).
- Keep it to one screen. If it doesn't fit and repeats the diff, cut it.
- **Before submitting, self-review against the checklist** (ticket ID, outcome title, why-merge, runnable test steps). Fix 1–2 failures silently. If 3+ fail or the motivation is unclear, ask the user: *"What problem does this PR solve and what's the expected outcome?"* — do not guess at motivation.
