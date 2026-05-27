# asana-formatting

Enforces Asana's strict HTML formatting rules whenever Claude writes to an Asana task description, subtask description, or comment. Prevents silent data corruption and "XML is invalid" API errors caused by unsupported tags or patterns.

## Prerequisites

| Requirement | Notes |
|---|---|
| Asana MCP connector | Must be configured in Claude Code |

No API tokens required beyond what the Asana MCP connector already uses.

## Installation

```
/plugin install asana-formatting@qa-team
```

## Skills

### `/asana-formatting`

Automatically applies when Claude writes to any Asana field — task descriptions, subtask descriptions, or comments. No manual invocation needed; the skill triggers on phrases like "create an Asana task", "update the task description", "add a comment", "tag someone in Asana", etc.

**What it enforces:**
- Always use `html_notes` (not `notes`) for task/subtask descriptions
- Always use `html_text` (not `text`) for comments/stories
- Wrap all content in `<body>…</body>`
- Flat lists only — no nested `<ul>` inside `<li>`
- No `<br/>` adjacent to `<ul>` or `<strong>` (breaks Asana's XML parser)
- Encode `&`, `<`, `>` in all user-supplied text
- No unsupported tags: `<table>`, `<h1>`–`<h3>`, etc.
- Correct `<a data-asana-gid="GID"/>` syntax for @mentions

## How it works

Before any Asana write call, the skill runs a pre-flight checklist against the content being written. If a forbidden pattern is detected, it corrects the output before calling the API — avoiding the silent failures and cryptic XML errors that Asana's parser produces.

## What's in the box

```
asana-formatting/
├── .claude-plugin/
│   └── plugin.json
├── README.md
└── skills/
    └── asana-formatting/
        └── SKILL.md
```

## Author

Gianluca Boscolo Cegion
