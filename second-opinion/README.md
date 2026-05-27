# second-opinion

Dispatch a critique subagent on a different model to review approaches before committing to them. Surfaces blind spots, risks, and simpler alternatives.

## Installation

```bash
/plugin install second-opinion@qa-team
```

## Skills

### `/second-opinion`

Use when about to commit to a non-trivial approach, write a plan, make an architectural decision, or perform an irreversible action. Dispatches a critique subagent on a different model to surface blind spots, risks, and simpler alternatives before proceeding.

**When to use:**
- Before writing plans or multi-step execution plans
- Before irreversible actions (git push, file delete, API calls with side effects)
- Before architectural decisions (frameworks, data models, system boundaries)
- Before non-trivial implementation (changes spanning more than one file)

**Don't use for:** single-file edits, test runs, read-only operations, routine formatting.

**Model selection:**

| Model | Use When |
|-------|----------|
| Opus | Multiple files, system design, irreversible actions, architectural trade-offs |
| Haiku | Single-file, quick sanity check, simple logic, low-stakes verification |

Default to Opus when uncertain.

**Critique dimensions:** Correctness, Edge cases, Simpler alternatives, Risks, Over-engineering

**Verdicts:** `approve` (proceed), `revise` (fix blocking issues), `reject` (start over)

## What's in the box

```text
second-opinion/
├── .claude-plugin/
│   └── plugin.json
├── README.md
└── skills/
    └── second-opinion/
        └── SKILL.md
```
