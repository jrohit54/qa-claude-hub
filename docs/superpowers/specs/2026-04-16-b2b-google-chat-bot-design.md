# B2B Google Chat Bot — Design Spec

**Date:** 2026-04-16  
**Author:** Rohit Jain  
**Status:** Draft

---

## Overview

An intelligent B2B bot for Google Chat that responds to `@b2b_bot` mentions. It answers queries using 2 years of historical chat data, investigates issues by referencing the metro-draft-service GitHub repo, and automatically creates Jira GBR tickets when issues are detected — all within the Google Chat thread.

---

## Requirements Summary

| Requirement | Decision |
|---|---|
| Trigger | `@b2b_bot` mention only |
| LLM | Claude Sonnet 4.6 (Anthropic API — model ID: claude-sonnet-4-6) |
| Vector DB | ChromaDB (semantic search) |
| Historical data | 2-year exported chat history (22,733 messages) + continuous ingestion |
| GitHub repo | metro-draft-service (hardcoded via env var, expandable later) |
| Ticket system | Jira GBR tickets only (project key: `GBR`, issue type: `Bug`) |
| Ticket creation | Automatic when issue detected |
| Response location | Thread-only in Google Chat |

---

## Architecture

```
Google Chat Space
      │
      │ @b2b_bot mention
      ▼
┌─────────────────────┐
│  1. Webhook Service  │  ← Receives events from Google Chat API
│     (FastAPI)        │    Validates bearer token, parses, routes
└────────┬────────────┘
         │ HTTP POST /analyze
         │ {message, sender, thread_id, space_id}
         ▼
┌─────────────────────┐
│  2. RAG Engine       │  ← Queries ChromaDB for similar past issues
│  (Claude + ChromaDB) │    Builds context, calls Claude API
│                      │    Returns answer + issue fields
└────────┬────────────┘
         │
    ┌────┴────┐
    ▼         ▼
┌────────┐  ┌──────────────┐
│ Chat   │  │ 3. Jira      │  ← Auto-creates GBR ticket
│ Reply  │  │    Service   │    Posts ticket URL in thread
│(thread)│  └──────────────┘
└────────┘

ChromaDB (persistent volume)
  ├── 2-year chat history (pre-ingested via bulk_ingest.py)
  └── New messages (ingested on every webhook event)

Note: rag-engine handles all embedding computation using
sentence-transformers locally; ChromaDB stores/queries vectors only.
```

---

## Section 1: Three Services

### 1. Webhook Service

- Receives Google Chat events via HTTP POST on port 8080
- **Auth:** Google Chat sends an `Authorization: Bearer <token>` header. Validate using `google-auth` library: verify the token is a valid Google-signed JWT with `audience` matching the webhook URL.
- On validation failure: return `HTTP 200` with JSON body `{"text": "Unauthorized"}` — Google Chat retries on any non-2xx response, so always return HTTP 200
- Extracts: message text, sender email, thread ID, space ID
- Immediately ingests the triggering message + full thread into ChromaDB (live ingestion)
- POSTs to RAG Engine `/analyze` endpoint and waits for response
- Posts RAG Engine response back to Google Chat thread
- **Error responses to Google Chat** (always HTTP 200 + JSON body):
  - RAG Engine unreachable or not ready: `{"text": "Sorry, I'm having trouble processing your request. Please try again in a moment."}`
  - ChromaDB failure: `{"text": "Knowledge base temporarily unavailable."}`
  - Jira failure: `{"text": "<answer text>\n\n⚠️ Ticket creation failed — please file manually."}`
  - Ambiguous/non-issue: `{"text": "<answer text>"}` (no ticket)

> **RAG engine readiness:** If the RAG engine `/health` returns `{"ready": false}` (bulk ingestion in progress or ChromaDB not yet connected), the webhook service must return the "not ready" error message above rather than forwarding the request. Run `scripts/bulk_ingest.py` to completion before starting `docker-compose up` for the first time.

**Required Google OAuth scopes for service account:**
- `https://www.googleapis.com/auth/chat.bot`
- `https://www.googleapis.com/auth/chat.messages`

### 2. RAG Engine

- Exposes `POST /analyze` on port 8081 (internal only)
- Receives: `{message: string, sender_email: string, thread_id: string, space_id: string, thread_context: [{sender: string, text: string, created_at: string}]}`
- Embeds incoming query using `sentence-transformers/all-MiniLM-L6-v2` (runs inside rag-engine, NOT ChromaDB's built-in embedding)
- Queries ChromaDB for top 5 semantically similar past messages, filtered by `has_resolution: true` where possible
- Builds Claude prompt (see Section 2 for prompt contract)
- Calls Claude API and parses structured JSON response
- Returns: `{answer, create_ticket, ticket_fields}` to webhook-service

### 3. Jira Service

- Exposes `POST /create-ticket` on port 8082 (internal only)
- **Auth:** `Authorization: Basic base64(email:api_token)` using Atlassian API token
- **Project key:** `GBR` (configurable via `JIRA_PROJECT_KEY` env var)
- **Issue type:** `Bug` (configurable via `JIRA_ISSUE_TYPE` env var)
- Returns ticket URL to webhook-service for posting in thread

**Request body for `POST /create-ticket`:**
```json
{
  "sender_email": "john.doe@yourcompany.com",
  "message_text": "deal 123 is not cartable...",
  "summary": "Deal 123 not cartable after metro-draft-service deploy",
  "severity": "P2",
  "component": "metro-draft-service",
  "steps_to_reproduce": ["Step 1", "Step 2"],
  "account": "YourCompany Merchant ABC",
  "user": "john.doe@yourcompany.com",
  "deal_id": "123",
  "description": "Full investigation summary..."
}
```

**Note on Jira custom field IDs:** The fields `steps_to_reproduce`, `account`, and `deal_id` map to GBR project custom fields. Actual field IDs (format: `customfield_NNNNN`) must be confirmed by querying the GBR project metadata via `GET /rest/api/2/issue/createmeta?projectKeys=GBR` before implementation. Placeholder names in Section 4 must be replaced with confirmed IDs.

---

## Section 2: Data Flow + Claude Prompt Contract

### Data Flow

```
User posts "@b2b_bot why is deal 123 not cartable?"
         │
         ▼
[Webhook Service]
  - Verify Google Chat bearer token (google-auth JWT validation)
  - Extract: message text, sender, thread ID, space ID
  - Fetch last 5 messages in thread for context
  - Ingest triggering message + thread into ChromaDB
  - POST /analyze to RAG Engine
         │
         ▼
[RAG Engine]
  - Embed query → vector (sentence-transformers, local)
  - Query ChromaDB → top 5 similar past messages (prefer has_resolution=true)
  - Build Claude prompt (see below)
  - Call Claude API → parse JSON response
  - Return {answer, create_ticket, ticket_fields}
         │
    ┌────┴────┐
    ▼         ▼
[Webhook]    [Jira Service] (only if create_ticket=true)
 Post answer  - POST /create-ticket with ticket_fields
 in thread    - Receive ticket URL
              - Append ticket URL to thread reply
```

### Claude Prompt Contract

**System prompt:**
```
You are a B2B support bot for Your company's merchant platform. You help engineers
investigate issues, answer technical queries, and create Jira tickets.

You MUST respond with valid JSON only — no prose, no markdown, no explanation
outside the JSON structure.

Respond with this exact schema:
{
  "answer": "<your investigation and response to the user>",
  "create_ticket": <true|false>,
  "ticket_fields": {
    "summary": "<one-line summary or null>",
    "severity": "<P1|P2|P3|P4 or null>",
    "component": "<component name or null>",
    "steps_to_reproduce": ["<step 1>", "<step 2>"] or [],
    "account": "<account name or null>",
    "user": "<user email or null>",
    "deal_id": "<deal ID or null>",
    "description": "<full investigation summary or null>"
  }
}

Set create_ticket=true only when the message describes a production issue,
bug, or broken functionality (e.g., cartability failure, deal not loading,
API error). Do NOT create tickets for general questions, how-tos, or
informational queries.

If a ticket field cannot be extracted from context, set it to null.
```

**User prompt structure:**
```
User query: <message text>
Sender: <sender_email>
Thread context (last 5 messages): <thread_context>

Similar past issues from history:
1. [<date>] <sender>: <past_message_text> (resolved: <has_resolution>)
2. ...

GitHub repo: <REPO_URL env var>
```

**Malformed JSON handling:** If Claude response cannot be parsed as JSON, retry once. If second attempt fails, return a safe fallback: `{"answer": "I encountered an error processing your request.", "create_ticket": false, "ticket_fields": {}}`.

---

## Section 3: ChromaDB Schema + Ingestion

### Collection: `chat_messages`

```json
{
  "id": "spaces/AAAA1_WDuMU/messages/abc123",
  "embedding": [...],
  "metadata": {
    "sender": "john.doe@yourcompany.com",
    "text": "deal 123 is not cartable after deploy...",
    "created_at": "2024-04-16T10:30:00Z",
    "thread": "spaces/AAAA1_WDuMU/threads/xyz",
    "space": "spaces/AAAA1_WDuMU",
    "has_resolution": true
  }
}
```

**`has_resolution` logic:**
- During **bulk ingestion**: set `true` if any message in the same thread contains resolution keywords: `fixed`, `resolved`, `solution`, `workaround`, `deployed`, `rolled back`, `works now`
- During **live ingestion**: update all messages in the thread to `has_resolution=true` when a new message in that thread contains the above keywords

### Ingestion Paths

**Bulk ingestion (manual one-time run before first deploy):**
```
python scripts/bulk_ingest.py --input chat_export.json

Steps:
  1. Group messages by thread
  2. For each thread, detect has_resolution via keyword scan
  3. Embed each message (sentence-transformers, local)
  4. Upsert into ChromaDB (idempotent — safe to re-run on interruption)

RAG engine will not serve /analyze requests until bulk ingestion completes.
Health check endpoint GET /health returns {"ready": false} during ingestion.
```

**Live ingestion (on every webhook event):**
```
New @b2b_bot message received
  → fetch last 10 messages in thread via Google Chat API
  → for each message: upsert into ChromaDB using message ID as document ID
    (e.g. "spaces/AAAA1_WDuMU/messages/abc123")
    ChromaDB upsert is idempotent — existing messages are safely overwritten
  → re-scan thread for resolution keywords → update has_resolution on all thread messages
```

> **Deduplication:** Existence checks are ID-based using the Google Chat message name (e.g. `spaces/.../messages/...`) as the ChromaDB document ID. This ensures bulk-ingested messages are not duplicated during live ingestion — upsert overwrites by ID.

**Runtime query:**
```
User query → embed (local) → ChromaDB similarity search
→ filter: prefer has_resolution=true, fallback to all
→ return top 5 documents + metadata
→ pass to Claude as historical context
```

---

## Section 4: Jira GBR Ticket Field Extraction

Claude outputs structured JSON (defined in Section 2 prompt contract). The Jira Service maps this to the Jira REST API payload:

```json
{
  "fields": {
    "project": {"key": "GBR"},
    "issuetype": {"name": "Bug"},
    "summary": "<ticket_fields.summary>",
    "description": "<ticket_fields.description>\n\nRepo: <REPO_URL>\nReported via: b2b_bot\nOriginal message: <message_text>",
    "priority": {"name": "<mapped from severity: P1→Critical, P2→High, P3→Medium, P4→Low>"},
    "components": [{"name": "<ticket_fields.component>"}],
    "labels": ["b2b_bot", "auto-created"],
    "customfield_XXXXX": "<ticket_fields.steps_to_reproduce joined>",
    "customfield_XXXXX": "<ticket_fields.account>",
    "customfield_XXXXX": "<ticket_fields.deal_id>",
    "reporter": {"accountId": "<looked-up Atlassian accountId for sender_email>"}
  }
}
```

> **⚠️ DO NOT use placeholder field names as-is.**
> Before implementation, confirm actual Jira custom field IDs by running:
> `GET /rest/api/2/issue/createmeta?projectKeys=GBR&expand=projects.issuetypes.fields`
> Replace each `customfield_XXXXX` with the real `customfield_NNNNN` ID from the GBR project.
>
> **reporter field:** Atlassian Cloud requires `{"accountId": "..."}` — NOT `{"name": "..."}`. Look up the accountId for the sender's email via `GET /rest/api/3/user/search?query=<email>` before creating the ticket. If the user is not found, omit the reporter field (Jira will default to the API token owner).

### GBR Ticket Fields

| Field | Source | Fallback |
|---|---|---|
| Summary | Claude extracted | `UNKNOWN` |
| Severity / Priority | Claude extracted (P1–P4) | `P3` |
| Component | Claude extracted | `UNKNOWN` |
| Steps to Reproduce | Claude extracted | `UNKNOWN` |
| Account | Claude extracted | `UNKNOWN` |
| Reporter | Sender's email from Chat | — |
| Deal ID | Claude extracted | `UNKNOWN` |
| Description | Claude investigation + repo link + original message | — |
| Labels | `b2b_bot`, `auto-created` | — |

---

## Section 5: Tech Stack + Deployment

### Tech Stack

| Layer | Technology |
|---|---|
| Webhook Service | Python + FastAPI |
| RAG Engine | Python + LangChain + Anthropic SDK |
| Jira Service | Python + Jira REST API (`requests`) |
| Vector DB | ChromaDB (persistent local volume, HTTP server mode) |
| Embeddings | `sentence-transformers/all-MiniLM-L6-v2` (runs in rag-engine) |
| LLM | Claude Sonnet 4.6 (Anthropic API — model ID: claude-sonnet-4-6) |
| Auth — Google Chat | Google service account JWT (`google-auth` library) |
| Auth — Jira | Atlassian email + API token (Basic Auth) |
| Containerization | Docker + Docker Compose |
| Language | Python 3.11+ |

### Environment Variables (`.env`)

```
ANTHROPIC_API_KEY=...
GOOGLE_SERVICE_ACCOUNT_JSON=...   # path to service account JSON
JIRA_BASE_URL=https://yourcompany.atlassian.net
JIRA_EMAIL=...
JIRA_API_TOKEN=...
JIRA_PROJECT_KEY=GBR
JIRA_ISSUE_TYPE=Bug
REPO_URL=https://github.yourcompany.com/sox-inscope/metro-draft-service
SPACE_ID=spaces/AAAA1_WDuMU
```

### Project Structure

```
b2b-bot/
├── webhook-service/
│   ├── main.py          ← FastAPI app, Google Chat event handler + auth
│   └── Dockerfile
├── rag-engine/
│   ├── main.py          ← /analyze endpoint, ChromaDB queries, Claude calls
│   ├── ingest.py        ← Live ingestion logic
│   └── Dockerfile
├── jira-service/
│   ├── main.py          ← /create-ticket endpoint, Jira REST API
│   └── Dockerfile
├── data/
│   └── chromadb/        ← Persistent ChromaDB volume (mounted)
├── scripts/
│   └── bulk_ingest.py   ← One-time 22k message ingestion (run before deploy)
├── docker-compose.yml
└── .env
```

### Docker Compose Services

| Service | Port | Visibility |
|---|---|---|
| webhook-service | 8080 | Public (Google Chat webhook endpoint) |
| rag-engine | 8081 | Internal only |
| jira-service | 8082 | Internal only |
| chromadb | 8000 | Internal only, persistent volume mount |

### Startup Sequence

1. Run `python scripts/bulk_ingest.py` manually (one-time, before first deploy)
2. `docker-compose up` — starts all 4 services
3. RAG engine `/health` returns `{"ready": true}` once ChromaDB is connected
4. Register webhook URL (`http://<host>:8080/webhook`) in Google Chat API console

---

## SOX Compliance

The bot must run in **read-only mode** — it may only read data, not mutate any system state. The one exception is creating Jira GBR tickets. This aligns with SOX compliance requirements.

- Webhook service: no write calls to Google Chat beyond posting the reply
- RAG engine: read-only queries to ChromaDB
- Jira service: ticket creation only (no updates or deletions)
- All secrets stored in GCP Secret Manager — no credentials in code or env files

---

## Learnings from Salesforce AI Assistant

Your company's Salesforce team launched a similar AI assistant. Key differences inform our next steps:

| Dimension | Salesforce Bot | Our B2B Bot (current) |
|---|---|---|
| Live data access | Custom sf-mcp-server (real-time Salesforce APIs) | RAG on historical chat only |
| Roles served | Sales Ops, PMs, Support, Devs, QA, Eng Managers | Engineers only |
| Compliance | SOX compliant, read-only enforced | Read-only (now added) |
| Escalation | JSM + IMOC routing (roadmap) | Jira ticket only |
| Data analysis | 12 months analyzed before building | 2 years exported, not yet analyzed |

### Agreed Improvements

**1. Live data layer (b2b-mcp-server)**
Build a lightweight MCP-style server that exposes live deal/account/order APIs. Enables answers like "what is the current status of deal 123?" rather than only answering from past chat history. This is the biggest architectural gap vs the Salesforce bot.

**2. Multi-role Claude prompt**
Broaden the system prompt to serve QA engineers, PMs, support agents, and Eng Managers — not just backend engineers. Each role gets relevant context framing.

**3. Chat history analysis before bulk ingestion**
Run a pattern analysis pass on the 22,733 messages before ingestion: identify top issue categories, resolution patterns, and common query types. Use findings to tune Claude system prompt and resolution keyword list.

**4. Severity-based escalation routing (roadmap)**
Route P1 issues directly to on-call via JSM/IMOC in addition to creating a Jira ticket. Mirrors the Salesforce bot's planned roadmap.

---

## Future Considerations

- **b2b-mcp-server** — live deal/account/order API access layer
- **Multi-role prompt** — serve QA, PMs, support agents, Eng Managers
- **Chat history pattern analysis** — analyze 22k messages before ingestion to tune prompts
- **Severity-based escalation** — JSM/IMOC routing for P1/P2 issues
- Support for multiple GitHub repos (add a repo registry)
- Switch ChromaDB to Pinecone or Vertex AI Vector Search at scale
- Add Slack support as a second channel
- Feedback loop: allow users to thumbs-up/down bot responses to improve retrieval
- Rate limiting: queue concurrent @b2b_bot mentions to respect Anthropic API limits
