---
name: asana-formatting
description: >
  Enforces Asana HTML formatting rules when creating, updating, or modifying
  Asana task descriptions or comments. Triggers automatically when writing to any Asana
  task's description, notes, html_notes field, subtask description, or adding a
  comment/story to a task — including phrases like "create an Asana task", "update the
  task description", "write task notes", "add a comment", "tag someone in Asana",
  "add details to the Asana task", "create a subtask", or any request involving Asana
  task content or comments. Also trigger when updating existing tasks via
  asana_update_task, or writing html_notes for any Asana object.
compatibility: "No special tools required beyond the Asana MCP connector."
allowed-tools: Asana MCP tools
metadata:
  version: "1.1.0"
  author: "Gianluca Boscolo Cegion"
  lastUpdated: "2026-03-24"
  dependencies:
    - Asana MCP connector
---

# Asana Formatting Rules

When writing ANY Asana task description, subtask description, or comment, these rules
are **MANDATORY** — no exceptions. Asana's HTML parser is strict and silently discards
or errors on unsupported patterns. Follow exactly.

---

## Pre-flight checklist

Before calling any Asana write tool, verify:
- [ ] Using `html_notes` (not `notes`) for task/subtask descriptions
- [ ] Using `html_text` (not `text`) for comments/stories
- [ ] Content is wrapped in `<body>…</body>`
- [ ] No `<br/>` immediately before `<ul>` or `<strong>`
- [ ] No nested `<ul>` inside `<li>`
- [ ] All `&`, `<`, `>` in user text are encoded as `&amp;`, `&lt;`, `&gt;`
- [ ] Use `opt_fields: "html_notes"` in `get_task` to read back and verify formatting

---

## 1. Always use `html_notes`, never `notes`

The `notes` field is plain text only — no formatting, no links, no mentions.
`html_notes` enables bold, bullets, links, and @mentions.

| Operation | Correct field | Wrong field |
|-----------|--------------|-------------|
| `asana_create_task` | `html_notes` | `notes` |
| `asana_update_task` | `html_notes` | `notes` |
| Subtask description | `html_notes` | `notes` |
| `asana_create_task_story` | `html_text` | `text` |

---

## 2. Forbidden patterns — cause "XML is invalid" errors

Never use these — they will either throw an API error or silently corrupt the content:

| Forbidden | Why |
|-----------|-----|
| `<br/>` immediately before `<strong>` | Breaks Asana XML parser |
| `<br/>` immediately before `<ul>` | Breaks Asana XML parser |
| `<br/>` immediately after `</ul>` | Can break rendering |
| Nested `<ul>` inside `<li>` | Not supported |
| `<table>`, `<tr>`, `<td>`, `<th>` | Not supported |
| `<h1>`, `<h2>`, `<h3>` (any heading tags) | Not supported |
| Unencoded `&`, `<`, `>` in text | Malformed XML |

---

## 3. The only reliable structure

```html
<body>
<strong>Section Header</strong><ul><li>Item one</li><li>Item two</li></ul><strong>Next Section</strong><ul><li>Another item</li></ul>
</body>
```

Key rules:
- `<strong>` headers flow **directly** into `<ul>` — no `<br/>` between them, ever
- `<br/>` is only safe between plain text spans — never adjacent to `<ul>` or `<strong>`
- Sub-lists are supported: place the child `<ul>` **after** `</li>`, not inside it:
  ```html
  <ul>
    <li>Parent item:</li><ul>
      <li>Sub-item one</li>
      <li>Sub-item two</li>
    </ul>
  </ul>
  ```

---

## 4. Supported HTML tags

| Tag | Use for |
|-----|---------|
| `<strong>` | Bold text and section headers |
| `<em>` | Italic text |
| `<u>` | Underline |
| `<s>` | Strikethrough |
| `<ul><li>…</li></ul>` | Bullet list (flat only) |
| `<ol><li>…</li></ol>` | Numbered list (flat only) |
| `<code>` | Inline code |
| `<br/>` | Line break (only within running text, never before `<ul>` or `<strong>`) |
| `<a data-asana-gid="GID"/>` | @mention — person, task, or project |
| `<a href="URL">label</a>` | Hyperlink to external URL (PRs, tickets, Confluence, etc.) |

---

## 5. @Mentions

```html
<a data-asana-gid="USER_GID"/>
```

- Asana auto-resolves the GID to the person/task/project name and hyperlink
- To find a user's GID: call `asana_get_workspace_users` and look up by name or email
- Works for users, tasks, and projects — same syntax for all three
- The tag is self-closing — no text content needed

---

## 6. Simulating tables (real tables not supported)

Use pipe-separated bullet rows to represent tabular data:

```html
<strong>Budget Summary</strong><ul><li>Rep 1 — Base: $60K | OTE: $110K | T&amp;E: $13K</li><li>Rep 2 — Base: $60K | OTE: $110K | T&amp;E: $13K</li></ul>
```

---

## 7. Special characters — always encode

Any user-supplied text that may contain these characters must be encoded before
embedding in the HTML:

| Character | Encode as |
|-----------|-----------|
| `&` | `&amp;` |
| `<` | `&lt;` |
| `>` | `&gt;` |

This includes names, titles, descriptions, and any free-form content.

---

## 8. Comments and stories

When adding a comment with `asana_create_task_story`:
- Use `html_text` (not `text`) for rich formatting and @mentions
- Must be wrapped in `<body>` tag
- All the same rules apply: no forbidden patterns, flat lists only
- Same @mention syntax: `<a data-asana-gid="USER_GID"/>`

```html
<body>
<a data-asana-gid="USER_GID"/> please review this by Friday.<br/><strong>Checklist:</strong><ul><li>Item one</li><li>Item two</li></ul>
</body>
```

---

## 9. Subtasks

Subtasks are created with `asana_create_task` using `parent` set to the parent task GID.
Their description field follows the exact same rules as top-level tasks:
- Use `html_notes` (not `notes`)
- Wrap in `<body>` tag
- Same HTML restrictions apply

---

## Full example

```html
<body>
<strong>Overview</strong><ul><li><strong>Owner:</strong> <a data-asana-gid="USER_GID"/></li><li><strong>Due:</strong> April 18, 2026</li></ul><strong>Objectives</strong><ul><li>First objective</li><li>Second objective</li></ul><strong>Key Dates</strong><ul><li><strong>Mar 27:</strong> Kick-off</li><li><strong>Apr 18:</strong> Decision point</li><li><strong>May 1:</strong> Go live</li></ul>
</body>
```
