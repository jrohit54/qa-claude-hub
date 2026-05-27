---
name: pr-guidelines
description: Use when opening a pull request, writing a PR title, or drafting a PR description — ensures the PR communicates WHY it should be merged, not just what changed.
---

# PR Guidelines

## Core Rule

**A PR description must answer: why should this be merged?**

The diff shows what changed. The description must explain the goal, the gain, and what a reviewer needs to know to say yes confidently. A list of what was done is not a reason to merge.

---

## PR Title

Format mirrors conventional commits:

```text
<type>(<ticket-id>): <what this achieves>
```

Examples:
- ✅ `feat(QAT-351): protect deploys by gating on can-i-deploy result`
- ✅ `fix(QAT-88): prevent pact provider timeout on slow CI runners`
- ❌ `feat(QAT-351): add can-i-deploy check to pipeline` ← describes WHAT, not the outcome
- No ticket? Omit the parens: `feat: make deal API resilient to transient failures`

**Rules:** under 72 characters · conventional commit type · ticket ID always present when there is one.

Apply the **"So What?" test**: if the title describes the change, ask "so what?" until it describes the outcome.

---

## Before You Write

Before drafting, resolve these — if you can't answer from diff/commits/context, ask the user rather than guess:

1. **What problem does this solve?** Not the change — the pain, risk, or friction that motivated it.
2. **What type is this PR?** (determines the mental model to apply — see table below)
3. **Symptom or root cause?** A fix that patches a symptom frames "why" differently than one that removes root cause.
4. **What is the blast radius?** Does this touch shared infra (CI, contracts, data models, public APIs)?
5. **What evidence exists that this works?** Shapes "how to test."
6. **Breaking change?** Does this alter a public API, contract, data model, or integration that consumers depend on? If yes, a callout is required.

Never invent a "why". A wrong motivation is worse than a missing one.

---

## PR Description — 4 sections

Always start with the ticket link (before any section):

```text
**Ticket:** [PROJ-351](https://yourcompany.atlassian.net/browse/PROJ-351)
```

No ticket? Omit this line entirely — don't leave a placeholder.

If this introduces a breaking change, declare it immediately after the ticket link:

```text
⚠️ **Breaking change:** [what breaks] · [which consumers/services are affected] · [migration path, or "none — coordinated deploy required"]
```

No breaking change? Omit this line — don't leave a placeholder.

### 1. Why merge this *(required — write this first)*

Before writing, answer:
- What fails, hurts, or is missing without this change?
- Who is better off after merge, and how?
- What happens if we don't merge this? (risk, urgency)

> ❌ "This PR adds a can-i-deploy step to the pipeline and updates the workflow YAML."
>
> ✅ "Provider tests currently run after deploy — a breaking change only surfaces in production. This PR moves the can-i-deploy gate to pre-deploy so breaking changes are caught before they reach staging."

### 2. What changed *(2–4 bullets max)*

Before writing, ask:
- What is the single most important decision in this PR?
- What would surprise a reviewer who only skimmed the diff?
- What was removed or simplified, not just added?

> ❌ "Updated pipeline YAML, added job, removed post-deploy stage"
>
> ✅
> - Moves can-i-deploy check to pre-deploy gate (before deploy step)
> - Removes post-deploy verification job (superseded by the new gate)
> - Records deployment to Pact Broker on successful deploy

High-level only. If a bullet repeats the diff, delete it.

### 3. How to test *(required)*

Before writing, answer:
- What specific behavior proves this works?
- What specific behavior proves nothing broke?
- Can a reviewer follow these steps without knowing the codebase internals?

> ❌ "Run the tests and verify CI passes."
>
> ✅
> 1. Merge a breaking consumer pact change without bumping the provider
> 2. Trigger the pipeline — the can-i-deploy step should fail and block the deploy
> 3. Fix the provider and re-run — deploy should proceed and record in Pact Broker

If the only verification is CI: say so explicitly and link to the relevant check.

For PRs that alter visual behavior (web or mobile): include a before/after screenshot or screen recording inline. If the change is purely structural with no visual diff, say so explicitly — don't leave this implicit.

### 4. Notes for reviewer *(optional)*

Decisions made, known trade-offs, areas to scrutinize, follow-up tickets. Only include if it helps the reviewer — skip if there's nothing meaningful to add.

---

## Mental Model by PR Type

Apply this before writing "why merge this" and "how to test":

| Type | "Why" must explain | Minimum "How to test" |
|------|-------------------|-----------------------|
| `feat` | Use case + gap it fills + who benefits | Exact steps or CLI with expected output; screenshot if visual |
| `fix` | Symptom + root cause + impact of not fixing | Reproduce bug → apply fix → verify gone |
| `refactor` | Risk or debt removed (not just code rearranged) | "Behavior unchanged; verified via CI: [link]" |
| `docs` | What was broken or missing in the docs | Read the docs; follow the steps exactly as written |
| `test` | What scenario was uncovered and why it matters | Run new tests; optionally show test fails without the fix |
| `chore` | Honest maintenance reason (security, compat, friction) | "CI passed: [link]" — no manual steps needed |

Any PR type can introduce a breaking change. When it does, the ⚠️ callout above is required regardless of type.

---

## Before Submitting — Self-Review

| Check | Pass condition |
|---|---|
| Title has ticket ID (when applicable) | `feat(QAT-351):` or `feat:` when no ticket exists |
| Ticket link at top of description (when applicable) | `**Ticket:** [QAT-351](url)` |
| Title describes outcome, not action | Passes the "So What?" test |
| "Why merge this" names a real problem | Not "adds feature X" or a copy of the commit log |
| "Why merge this" passes "So What?" | Ask again — if you can add more value, do it |
| "How to test" is executable without follow-up | Reviewer doesn't need to ask what to actually do |
| Breaking change declared (when applicable) | ⚠️ callout with impact + migration path present |
| Screenshot included (when visual behavior changed) | Before/after for web or mobile UI changes |
| Description fits in one screen | No walls of text repeating the diff |

**If 1–2 items fail** — fix silently and proceed.

**If 3+ items fail, or the "why" is unclear** — Claude may not have enough context. Ask the user before writing:

> *"What problem does this PR solve and what's the expected outcome after it's merged?"*

Wait for the answer. Never guess at motivation.

---

## Red Flags — Rewrite If You See These

| Anti-pattern | Example | Fix |
|---|---|---|
| Title describes WHAT, not outcome | `add can-i-deploy check to pipeline` | Apply "So What?" until you reach the outcome |
| "Why" names a symptom, not the real problem | "Address CodeRabbit review findings" | "Remove redundant hooks field that caused plugin load failure on install" |
| "Why" is a copy of the commit log | "Added role context, updated imports, fixed tests" | "PMs now get tailored guidance from quality-accountability skills" |
| "How to test" requires the reviewer to figure out the scenario | "Test the can-i-deploy behavior" | Give exact trigger + expected outcome for each step |
| "What changed" lists files, not decisions | "Updated pipeline.yml, added job, removed stage" | "Moves gate to pre-deploy; removes superseded post-deploy job" |
| No ticket ID in title | `feat: add PM role` | `feat(QAT-999): add PM role to quality-accountability skills` |
| Empty "Notes" section left as placeholder | (header with no content) | Delete it entirely |
| Breaking change not declared | PR silently alters a contract, API, or data model | Add ⚠️ Breaking change callout with impact and migration path |
| Visual change with no screenshot | UI updated but description has no before/after | Add screenshot or screen recording inline in "How to test" |
