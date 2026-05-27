---
name: second-opinion
description: Use when about to commit to a non-trivial approach, write a plan, make an architectural decision, or perform an irreversible action. Dispatches a critique subagent on a different model to surface blind spots, risks, and simpler alternatives before proceeding.
---

# Second Opinion

Dispatch a critique subagent on a different model to review a proposed approach before committing to it.

## When to Use

**Manual:** User runs `/second-opinion` — invoke on the most recent proposed approach. If nothing proposed yet, ask what to review.

**Automatic — invoke BEFORE:**
- Writing a plan (any `docs/plans/` doc or multi-step execution plan)
- Irreversible actions (git push, file delete, API calls with side effects)
- Architectural decisions (frameworks, data models, system boundaries)
- Non-trivial implementation (changes spanning more than one file)

**Do NOT invoke for:** single-file edits, test runs, read-only operations, routine formatting.

## Model Selection

If any High condition applies, use Opus — even if Low conditions are also present.

| Model | Use When |
|-------|----------|
| Opus | Multiple files, system design, irreversible actions, architectural trade-offs, any ambiguity |
| Haiku | Single-file, quick sanity check, simple logic, low-stakes verification |

Default to Opus when uncertain.

## Dispatching the Subagent

Use the `Agent` tool:

```
model: "opus" | "haiku"
subagent_type: "general-purpose"
prompt: [see Subagent Prompt below]
```

The subagent has no conversation history. Pass all context explicitly in the prompt.

## Subagent Prompt Structure

Include all four parts — do not omit any:

1. **Task summary** — what is being built or decided (2-4 sentences)
2. **Proposed approach** — the plan or design being reviewed (verbatim or accurate summary)
3. **Relevant context** — constraints, prior decisions, requirements that bear on this approach
4. **Critique request** — ask the subagent to review against the 5 dimensions below and return a structured verdict

## Critique Dimensions

Each rated: `blocking` / `concern` / `minor` / `none`

| Dimension | Question |
|-----------|----------|
| Correctness | Will this actually work as described? |
| Edge cases | What scenarios aren't handled? |
| Simpler alternatives | Is there an easier path to the same goal? |
| Risks | What could go wrong in production or long-term? |
| Over-engineering | Is this more complex than the problem requires? |

## Expected Output Format

Return findings as markdown: each dimension as an H3 heading rated `blocking/concern/minor/none` with one-line finding, then a `**Verdict:**` line (`approve/revise/reject`) with a 1-2 sentence summary.

## Verdict Rules (for subagent)

- Any `blocking` dimension → verdict must be `revise` or `reject`
  - `revise` — fixable; specific blocking issues can be addressed
  - `reject` — fundamentally unsound; must start over
- No `blocking` → verdict is `approve`
- `approve` is a valid and expected outcome — do not default to `revise` out of caution

## Responding to Verdicts

| Verdict | Action |
|---------|--------|
| `approve` | Proceed. Acknowledge in one line. |
| `revise` | Fix all blocking issues. Re-invoke only if approach changes substantially (new components, different architecture, changed scope). Max 2 revision cycles — if still `revise` after 2 cycles, escalate to user. |
| `reject` | Stop. Re-think from scratch. Do not proceed. |
