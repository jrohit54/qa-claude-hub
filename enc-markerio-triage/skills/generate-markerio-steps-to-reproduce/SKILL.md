---
name: generate-markerio-steps-to-reproduce
description: Use when given a Jira ticket key (ENC/DL/MCE) and asked to generate steps to reproduce from a Marker.io session replay, or to post an [AI Generated - Steps to Reproduce] comment to a Jira ticket
---

# Generate Steps to Reproduce from Marker.io

## Overview

Given a Jira ticket key (e.g. `ENC-2913`, `DL-123`, `MCE-456`), extract the Marker.io session replay (rrweb JSON — not video), parse user actions, generate steps to reproduce in human-readable and Playwright-executable formats, and post as a tagged Jira comment.

**Invocation:** `/generate-markerio-steps-to-reproduce ENC-2913`

---

## Config

| Item | Value |
|---|---|
| Jira Cloud ID | `d22269b5-12fa-4277-9276-734d96c6467d` |
| Jira projects | `ENC`, `DL`, `MCE` |
| Issue types | `Bug`, `Task` |
| Comment tag | `[AI Generated - Steps to Reproduce]` |
| Marker.io API base | `https://api.marker.io` |
| LiteLLM base URL | `https://litellm-api.yourcompanydev.com` |
| LiteLLM model | `claude-sonnet-4-6` |

**Required env vars** (in `.env` or shell):
```
MARKER_SESSION=<markersess cookie value — see below for how to obtain>
LITELLM_API_KEY=<LiteLLM API key for https://litellm-api.yourcompanydev.com>
ATLASSIAN_EMAIL=your@email.com
ATLASSIAN_API_TOKEN=<Atlassian API token>
```

**Secrets:** Ask your QA platform lead for the passwords/API keys needed above.

Jira access via Atlassian MCP (no extra env vars needed).

---

## Section 0 — Credentials Check

Before doing anything else, check that `MARKER_SESSION` and `LITELLM_API_KEY` are available:

```bash
for f in ~/.env ~/work/repos/yourcompany-monorepo/scripts/markerio-triage/.env; do
  [ -f "$f" ] && source "$f" 2>/dev/null
done
[ -n "$MARKER_SESSION" ] && echo "MARKER_SESSION: set" || echo "MARKER_SESSION: missing"
[ -n "$LITELLM_API_KEY" ] && echo "LITELLM_API_KEY: set" || echo "LITELLM_API_KEY: missing"
```

If `MARKER_SESSION` is missing → **ask the user immediately**:
> "What is the MARKER_SESSION cookie value (markersess)? You can obtain it by running: `tsx src/index.ts extractCookie` in the markerio-triage directory."

If `LITELLM_API_KEY` is missing → ask the user for it.

Store answers in env vars. Do not proceed until both are provided.

### Refreshing an expired MARKER_SESSION

The `markersess` cookie is valid for ~1 year. When Marker.io calls start returning 401/403, refresh it:

```bash
cd ~/work/repos/yourcompany-monorepo/scripts/markerio-triage
# Requires MARKER_EMAIL and MARKER_PASSWORD in .env
tsx src/index.ts extractCookie
# Copy the printed MARKER_SESSION=... value into .env
```

---

## Section 1 — Guard Check

Use Atlassian MCP to fetch the Jira issue and its comments.

```
getJiraIssue: { cloudId: "d22269b5-12fa-4277-9276-734d96c6467d", issueIdOrKey: "ENC-XXXX" }
```

Scan all comments for `[AI Generated - Steps to Reproduce]`. If found → stop with:
> "ENC-XXXX already has an [AI Generated - Steps to Reproduce] comment. Skipping."

---

## Section 2 — Extract Marker.io Issue ID from Jira

Scan the Jira issue description (ADF format) for a URL matching:
```
https://app.marker.io/i/<issue_id>
https://app.marker.io/projects/<proj_id>/issues/open/<issue_id>
```

Also look for a link with text "Open in Marker.io".

Extract `<issue_id>` (24-char hex string).

If no Marker.io link found → stop with:
> "No Marker.io link found in ENC-XXXX description. Skipping."

---

## Section 3 — Fetch Issue Data from Marker.io

Authenticate using the `MARKER_SESSION` cookie (the `markersess` cookie value) as a direct HTTP header — **no browser automation needed**.

```bash
# Fetch issue data
curl -s \
  -H "Cookie: markersess=$MARKER_SESSION" \
  -H "Accept: application/json" \
  "https://api.marker.io/issues/<issue_id>?expand=comments" \
  | python3 -c "
import json, sys
body = json.load(sys.stdin)
d = body.get('issue', {})
ctx = d.get('context', {}) or {}
page = ctx.get('webPage', {}) or {}
anon = d.get('anonymousUser', {}) or {}
attrs = anon.get('attributes', {}) or {}
reporter = attrs.get('fullName') or attrs.get('email') or 'Unknown'
print(json.dumps({
  'title': d.get('title'),
  'description': d.get('description'),
  'reporter': reporter,
  'createdAt': d.get('createdAt'),
  'url': page.get('url'),
  'hasSessionReplay': d.get('hasSessionReplay')
}))
"
```

If `hasSessionReplay` is `false`:
→ Post a Jira comment (see "No Replay Comment" below) and stop.

---

## Section 4 — Fetch Session S3 URL

```bash
curl -s \
  -H "Cookie: markersess=$MARKER_SESSION" \
  -H "Accept: application/json" \
  "https://api.marker.io/issues/<issue_id>/session" \
  | python3 -c "import json,sys; print(json.load(sys.stdin)['url'])"
```

This returns a signed S3 URL (not rate-limited by Marker.io).

**Rate safety:** If processing multiple tickets, wait 3–5 seconds between them.

---

## Section 5 — Download rrweb Session JSON

```bash
# Download session.json directly from S3
curl -s "<s3_url>" -o /tmp/marker-session.json

# CRITICAL: Check it's not empty
python3 -c "
import json
d = json.load(open('/tmp/marker-session.json'))
evs = d if isinstance(d, list) else d.get('data', d.get('events', []))
print(f'Events: {len(evs)}')
if len(evs) == 0:
    print('ERROR: Empty session — no interaction was recorded.')
"
```

If events = 0 → post a "no replay" comment to Jira (see below) and stop. Do NOT try to generate steps from an empty recording.

---

## No Replay Comment (for empty or missing session)

If `hasSessionReplay` is false or the session JSON has 0 events, post this comment to Jira using Atlassian MCP:

```
[AI Generated - Steps to Reproduce] — manual review required

The Marker.io issue https://app.marker.io/i/<issue_id> has no session replay available (<reason: "no session replay recorded" or "session replay is empty">).
Please review this ticket manually and add steps to reproduce.
```

This marks the ticket as processed (no duplicate processing) while signalling that manual review is needed.

---

## Section 6 — Parse rrweb Events

The session.json is an array of rrweb events. Parse with this Python script:

```bash
python3 - << 'PYEOF'
import json, sys

data = json.load(open('/tmp/marker-session.json'))
events = data if isinstance(data, list) else data.get('data', data.get('events', []))

# Build node index from FullSnapshot (type 2)
node_index = {}

def walk_node(node):
    if not isinstance(node, dict): return
    nid = node.get('id')
    if nid is not None:
        attrs = node.get('attributes', node.get('attrs', {})) or {}
        text = ''
        for child in node.get('childNodes', []):
            if isinstance(child, dict) and child.get('type') == 3:
                text += child.get('textContent', '') or ''
        node_index[nid] = {
            'tag': node.get('tagName', node.get('tag', 'div')).lower(),
            'attrs': attrs,
            'text': text.strip()[:80]
        }
    for child in node.get('childNodes', []):
        walk_node(child)

def get_selector(node):
    attrs = node.get('attrs', {})
    tag = node.get('tag', 'div')
    text = node.get('text', '')
    if attrs.get('data-testid'):
        return f'[data-testid="{attrs["data-testid"]}"]', None
    if attrs.get('id'):
        return f'#{attrs["id"]}', None
    if attrs.get('aria-label'):
        return f'[aria-label="{attrs["aria-label"]}"]', None
    if text:
        return f'{tag}:has-text("{text[:40]}")', None
    return tag, None

timeline = []
current_url = None

for ev in events:
    t = ev.get('type')
    ts = ev.get('timestamp', 0)

    if t == 4:  # Meta — URL navigation
        url = ev.get('data', {}).get('href', '')
        if url and url != current_url:
            current_url = url
            timeline.append({'action': 'navigate', 'timestamp': ts, 'url': url, 'description': f'Navigate to {url}'})

    elif t == 2:  # FullSnapshot — build node index
        snap = ev.get('data', {}).get('node', {})
        walk_node(snap)

    elif t == 3:  # IncrementalSnapshot
        src = ev.get('data', {}).get('source')
        d = ev.get('data', {})

        if src == 0:  # DOM Mutation — MUST process to catch dynamically-added nodes
            for add in (d.get('adds') or []):
                walk_node(add.get('node', {}))

        elif src == 2:  # MouseInteraction
            itype = d.get('type')
            if itype == 2:  # Click
                nid = d.get('id')
                node = node_index.get(nid, {})
                sel, _ = get_selector(node) if node else ('unknown', None)
                attrs = node.get('attrs', {})
                label = (attrs.get('aria-label') or attrs.get('data-testid') or
                         node.get('text') or sel)
                timeline.append({'action': 'click', 'timestamp': ts, 'selector': sel,
                    'description': f'Click {repr(label[:60])}'})

        elif src == 5:  # Input
            nid = d.get('id')
            value = d.get('text', d.get('value', ''))
            node = node_index.get(nid, {})
            sel, _ = get_selector(node) if node else ('unknown', None)
            attrs = node.get('attrs', {}) if node else {}
            label = attrs.get('placeholder') or attrs.get('aria-label') or sel
            timeline.append({'action': 'input', 'timestamp': ts, 'selector': sel,
                'value': value, 'description': f'Type {repr(str(value)[:40])} into {repr(str(label)[:40])}'})

print(json.dumps(timeline, indent=2))
PYEOF
```

Save the output to `/tmp/marker-timeline.json`.

---

## Section 7 — Generate Steps via LiteLLM

Use LiteLLM (OpenAI-compatible endpoint) with the `LITELLM_API_KEY` env var:

```python
# /tmp/gen-steps.py
import json, os
from openai import OpenAI

timeline = json.load(open('/tmp/marker-timeline.json'))
issue_title = "REPLACE_WITH_ISSUE_TITLE"
issue_description = "REPLACE_WITH_ISSUE_DESCRIPTION"

client = OpenAI(
    base_url="https://litellm-api.yourcompanydev.com",
    api_key=os.environ['LITELLM_API_KEY']
)

timeline_str = "[\n" + ",\n".join(json.dumps(ev) for ev in timeline) + "\n]"

prompt = f"""You are helping QA engineers reproduce a bug. Given an action timeline from a session recording, generate Steps to Reproduce in TWO formats.

Issue title: {issue_title}
Issue description: {issue_description}

Action timeline (rrweb-parsed):
{timeline_str}

Output TWO sections separated by exactly "## MACHINE":

## HUMAN
Numbered steps, one line each. Be concise — one action per step.
Always identify elements by their visible label, text content, or ID (e.g. "Click the **Save** button", "Fill in the **Email** field with 'user@example.com'", "Click the **#sidebar-toggle** div"). Never say "click a div" or "click an element" — use the text, id, aria-label, or data-testid from the timeline's selector and description fields.
Include every navigate, fill, and input action — do not skip text field changes.
End with **Expected:** and **Actual:** on their own lines.

## MACHINE
Numbered Playwright steps in format:
1. goto: <url>
2. click: <selector> | fallback: <tag:has-text("label")>
3. fill: <selector> >> value: <text>
4. assert: <selector> >> visible

Use the selectors from the timeline. Always include every navigate, fill, and input action. Only skip clicks that clearly don't change state (e.g. opening a tooltip or hovering)."""

response = client.chat.completions.create(
    model="claude-sonnet-4-6",
    max_tokens=8096,
    messages=[{"role": "user", "content": prompt}]
)

text = response.choices[0].message.content
parts = text.split("## MACHINE", 1)
human = parts[0].replace("## HUMAN", "").strip()
machine = parts[1].strip() if len(parts) > 1 else ""

print("=== HUMAN ===")
print(human)
print("=== MACHINE ===")
print(machine)
```

```bash
python3 /tmp/gen-steps.py
```

**If `LITELLM_API_KEY` not available:** Generate steps directly using Claude's own context from the timeline and issue data. No API call needed.

---

## Section 8 — Post Jira Comment

Use Atlassian MCP to post the comment:

```
addCommentToJiraIssue:
  cloudId: "d22269b5-12fa-4277-9276-734d96c6467d"
  issueIdOrKey: "ENC-XXXX"
  commentBody: |
    [AI Generated - Steps to Reproduce] — auto-generated from Marker.io session replay

    Marker.io issue: https://app.marker.io/i/<issue_id>
    Reported by: <reporter_name> on <createdAt date>
    Page: <url>

    ---

    Human Readable

    <human steps>

    ---

    Machine Readable (Playwright)

    <machine steps>
```

**Do NOT add `#marker`** — keeps this comment internal to the team only.

---

## Rate Safety

- `MARKER_SESSION` cookie is valid for ~1 year — refresh only when calls fail with 401/403
- Only 2 Marker.io API calls per ticket (issue data + session URL)
- S3 download bypasses Marker.io servers entirely
- When processing multiple tickets: wait 3–5 seconds between each
- Never run continuously or in a polling loop — on-demand only

---

## Quick Reference

| What failed? | Fix |
|---|---|
| 401/403 from Marker.io API | Session expired — run `tsx src/index.ts extractCookie` and update `MARKER_SESSION` |
| `MARKER_SESSION` not set | Source `.env` or export it from the markerio-triage `.env` file |
| `LITELLM_API_KEY` not set | Ask your QA platform lead or source the project `.env` |
| session.json is `[]` | Post "manual review required" comment and skip — do not try to generate steps |
| `hasSessionReplay: true` but no events | Project-level flag, not issue-level — always check actual event count |
| All clicks show "unknown" selector | rrweb mutations not processed — add `src == 0` handler to update node_index |
| ADF parse error in Jira description | Jira MCP returns ADF; iterate `content` array recursively to find `text` nodes |
| No Marker.io link in description | Look for "Open in Marker.io" link text, not just URL pattern |
