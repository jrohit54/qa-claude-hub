# B2B Google Chat Bot Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build a microservices B2B bot for Google Chat that responds to `@b2b_bot` mentions, answers queries using 2-year chat history via RAG, and auto-creates Jira GBR tickets when issues are detected.

**Architecture:** Three Docker services — webhook-service (FastAPI, port 8080), rag-engine (ChromaDB + Claude, port 8081), jira-service (Jira REST API, port 8082) — communicating via HTTP. ChromaDB runs as a 4th service storing embeddings computed locally by rag-engine using sentence-transformers.

**Tech Stack:** Python 3.11, FastAPI, LangChain, Anthropic SDK, ChromaDB, sentence-transformers/all-MiniLM-L6-v2, Docker Compose, Jira REST API, Google Chat API

> **⚠️ Secrets Management:** All API keys and credentials (ANTHROPIC_API_KEY, JIRA_API_TOKEN, GOOGLE_SERVICE_ACCOUNT_JSON) MUST be stored in a secrets manager — **not** in `.env` files committed to git or passed as plain Docker env vars in production. Recommended: **Google Cloud Secret Manager** (if deploying on GCP) or **HashiCorp Vault**. The `.env` file is for local development only and must be in `.gitignore`.

**Spec:** `docs/superpowers/specs/2026-04-16-b2b-google-chat-bot-design.md`

---

## File Map

```
b2b-bot/
├── webhook-service/
│   ├── main.py              # FastAPI app — Google Chat event handler, JWT auth, thread ingestion
│   ├── requirements.txt
│   └── Dockerfile
├── rag-engine/
│   ├── main.py              # POST /analyze endpoint — embed, query ChromaDB, call Claude
│   ├── ingest.py            # Live ingestion — embed + upsert new messages into ChromaDB
│   ├── requirements.txt
│   └── Dockerfile
├── jira-service/
│   ├── main.py              # POST /create-ticket endpoint — Jira REST API call
│   ├── requirements.txt
│   └── Dockerfile
├── scripts/
│   └── bulk_ingest.py       # One-time ingestion of chat_export.json into ChromaDB
├── tests/
│   ├── test_webhook.py      # Tests for JWT validation, routing, error responses
│   ├── test_rag_engine.py   # Tests for embedding, ChromaDB query, Claude prompt, JSON parsing
│   ├── test_jira_service.py # Tests for ticket field mapping, Jira API call
│   └── test_bulk_ingest.py  # Tests for thread grouping, has_resolution detection
├── docker-compose.yml
├── .env.example
└── README.md
```

---

## Task 0: Secrets Management Setup

**Files:**
- Create: `b2b-bot/.gitignore`
- Create: `b2b-bot/scripts/fetch_secrets.py`

- [ ] **Step 1: Add .gitignore — never commit secrets**

```bash
cat > b2b-bot/.gitignore << 'EOF'
.env
*.json
!.env.example
__pycache__/
*.pyc
data/
EOF
```

- [ ] **Step 2: Store secrets in Google Cloud Secret Manager**

```bash
# One-time setup — requires gcloud CLI authenticated
gcloud secrets create ANTHROPIC_API_KEY --replication-policy="automatic"
gcloud secrets versions add ANTHROPIC_API_KEY --data-file=<(echo -n "your_key")

gcloud secrets create JIRA_API_TOKEN --replication-policy="automatic"
gcloud secrets versions add JIRA_API_TOKEN --data-file=<(echo -n "your_token")

gcloud secrets create GOOGLE_SERVICE_ACCOUNT_JSON --replication-policy="automatic"
gcloud secrets versions add GOOGLE_SERVICE_ACCOUNT_JSON --data-file=service_account.json
```

- [ ] **Step 3: Create fetch_secrets.py — loads secrets at container startup**

```python
# scripts/fetch_secrets.py
import os
from google.cloud import secretmanager

PROJECT_ID = os.getenv("GCP_PROJECT_ID")

SECRET_NAMES = [
    "ANTHROPIC_API_KEY",
    "JIRA_API_TOKEN",
    "GOOGLE_SERVICE_ACCOUNT_JSON",
]

def fetch_secrets():
    """Fetch secrets from GCP Secret Manager and set as env vars."""
    if not PROJECT_ID:
        print("GCP_PROJECT_ID not set — skipping Secret Manager (local dev mode)")
        return

    client = secretmanager.SecretManagerServiceClient()
    for secret_name in SECRET_NAMES:
        name = f"projects/{PROJECT_ID}/secrets/{secret_name}/versions/latest"
        try:
            response = client.access_secret_version(request={"name": name})
            os.environ[secret_name] = response.payload.data.decode("UTF-8")
            print(f"  Loaded secret: {secret_name}")
        except Exception as e:
            print(f"  Warning: Could not load {secret_name}: {e}")

if __name__ == "__main__":
    fetch_secrets()
```

- [ ] **Step 4: Update each service Dockerfile to fetch secrets on startup**

Add to each `Dockerfile` before `CMD`:
```dockerfile
RUN pip install google-cloud-secret-manager
```

Update `CMD` in each service:
```dockerfile
CMD ["sh", "-c", "python /app/scripts/fetch_secrets.py && uvicorn main:app --host 0.0.0.0 --port 8080"]
```

- [ ] **Step 5: Add to docker-compose.yml — pass only non-secret env vars**

```yaml
# Only non-secret config in docker-compose — secrets come from Secret Manager
environment:
  - GCP_PROJECT_ID=${GCP_PROJECT_ID}
  - JIRA_BASE_URL=https://yourcompany.atlassian.net
  - JIRA_EMAIL=rohjain@yourcompany.com
  - JIRA_PROJECT_KEY=GBR
  - JIRA_ISSUE_TYPE=Bug
  - REPO_URL=https://github.yourcompany.com/sox-inscope/metro-draft-service
  - SPACE_ID=spaces/AAAA1_WDuMU
  - CHROMADB_HOST=chromadb
  - CHROMADB_PORT=8000
```

- [ ] **Step 6: Commit**

```bash
git add .gitignore scripts/fetch_secrets.py
git commit -m "feat: add secrets management via GCP Secret Manager"
```

---

## Task 1: Project Scaffold + Docker Compose

**Files:**
- Create: `b2b-bot/docker-compose.yml`
- Create: `b2b-bot/.env.example`
- Create: `b2b-bot/webhook-service/requirements.txt`
- Create: `b2b-bot/rag-engine/requirements.txt`
- Create: `b2b-bot/jira-service/requirements.txt`
- Create: `b2b-bot/webhook-service/Dockerfile`
- Create: `b2b-bot/rag-engine/Dockerfile`
- Create: `b2b-bot/jira-service/Dockerfile`

- [ ] **Step 1: Create project root**

```bash
mkdir -p b2b-bot/{webhook-service,rag-engine,jira-service,scripts,tests,data/chromadb}
cd b2b-bot
```

- [ ] **Step 2: Create .env.example**

```bash
cat > .env.example << 'EOF'
ANTHROPIC_API_KEY=your_anthropic_api_key
GOOGLE_SERVICE_ACCOUNT_JSON=/app/service_account.json
JIRA_BASE_URL=https://yourcompany.atlassian.net
JIRA_EMAIL=your_email@yourcompany.com
JIRA_API_TOKEN=your_jira_api_token
JIRA_PROJECT_KEY=GBR
JIRA_ISSUE_TYPE=Bug
REPO_URL=https://github.yourcompany.com/sox-inscope/metro-draft-service
SPACE_ID=spaces/AAAA1_WDuMU
CHROMADB_HOST=chromadb
CHROMADB_PORT=8000
RAG_ENGINE_URL=http://rag-engine:8081
JIRA_SERVICE_URL=http://jira-service:8082
EOF
```

- [ ] **Step 3: Create docker-compose.yml**

```yaml
# b2b-bot/docker-compose.yml
version: "3.9"

services:
  chromadb:
    image: chromadb/chroma:latest
    ports:
      - "8000:8000"
    volumes:
      - ./data/chromadb:/chroma/chroma
    environment:
      - IS_PERSISTENT=TRUE

  rag-engine:
    build: ./rag-engine
    ports:
      - "8081:8081"
    env_file: .env
    depends_on:
      - chromadb

  jira-service:
    build: ./jira-service
    ports:
      - "8082:8082"
    env_file: .env

  webhook-service:
    build: ./webhook-service
    ports:
      - "8080:8080"
    env_file: .env
    depends_on:
      - rag-engine
      - jira-service
```

- [ ] **Step 4: Create requirements.txt files**

`webhook-service/requirements.txt`:
```
fastapi==0.111.0
uvicorn==0.30.1
google-auth==2.29.0
httpx==0.27.0
pydantic==2.7.1
python-dotenv==1.0.1
```

`rag-engine/requirements.txt`:
```
fastapi==0.111.0
uvicorn==0.30.1
anthropic==0.28.0
chromadb==0.5.0
sentence-transformers==3.0.1
langchain==0.2.5
langchain-anthropic==0.1.15
httpx==0.27.0
pydantic==2.7.1
python-dotenv==1.0.1
```

`jira-service/requirements.txt`:
```
fastapi==0.111.0
uvicorn==0.30.1
requests==2.32.3
pydantic==2.7.1
python-dotenv==1.0.1
```

- [ ] **Step 5: Create Dockerfiles**

`webhook-service/Dockerfile`:
```dockerfile
FROM python:3.11-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8080"]
```

Same pattern for `rag-engine/Dockerfile` (port 8081) and `jira-service/Dockerfile` (port 8082).

- [ ] **Step 6: Commit scaffold**

```bash
git add .
git commit -m "feat: scaffold b2b-bot project structure with Docker Compose"
```

---

## Task 2: Jira Service

**Files:**
- Create: `b2b-bot/jira-service/main.py`
- Create: `b2b-bot/tests/test_jira_service.py`

- [ ] **Step 1: Write failing tests**

```python
# tests/test_jira_service.py
import pytest
from unittest.mock import patch, MagicMock
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '../jira-service'))

os.environ.update({
    "JIRA_BASE_URL": "https://test.atlassian.net",
    "JIRA_EMAIL": "test@test.com",
    "JIRA_API_TOKEN": "test_token",
    "JIRA_PROJECT_KEY": "GBR",
    "JIRA_ISSUE_TYPE": "Bug",
    "REPO_URL": "https://github.com/test/repo",
})

from fastapi.testclient import TestClient
from main import app

client = TestClient(app)

def test_create_ticket_success():
    payload = {
        "sender_email": "user@yourcompany.com",
        "message_text": "deal 123 not cartable",
        "summary": "Deal 123 not cartable",
        "severity": "P2",
        "component": "metro-draft-service",
        "steps_to_reproduce": ["Go to deal 123", "Try to add to cart"],
        "account": "Merchant ABC",
        "user": "user@yourcompany.com",
        "deal_id": "123",
        "description": "Deal 123 is not cartable after deploy"
    }
    mock_response = MagicMock()
    mock_response.status_code = 201
    mock_response.json.return_value = {"key": "GBR-456", "id": "10001"}

    with patch("main.requests.post", return_value=mock_response) as mock_post:
        with patch("main.lookup_account_id", return_value="abc123"):
            response = client.post("/create-ticket", json=payload)
    
    assert response.status_code == 200
    assert "GBR-456" in response.json()["ticket_key"]
    assert "ticket_url" in response.json()

def test_create_ticket_jira_failure():
    payload = {
        "sender_email": "user@yourcompany.com",
        "message_text": "deal 123 not cartable",
        "summary": "Deal 123 not cartable",
        "severity": "P2",
        "component": "metro-draft-service",
        "steps_to_reproduce": [],
        "account": None,
        "user": None,
        "deal_id": None,
        "description": "Investigation summary"
    }
    mock_response = MagicMock()
    mock_response.status_code = 400
    mock_response.text = "Bad request"

    with patch("main.requests.post", return_value=mock_response):
        with patch("main.lookup_account_id", return_value=None):
            response = client.post("/create-ticket", json=payload)

    assert response.status_code == 502

def test_severity_to_priority_mapping():
    from main import severity_to_priority
    assert severity_to_priority("P1") == "Critical"
    assert severity_to_priority("P2") == "High"
    assert severity_to_priority("P3") == "Medium"
    assert severity_to_priority("P4") == "Low"
    assert severity_to_priority(None) == "Medium"
```

- [ ] **Step 2: Run tests to verify they fail**

```bash
cd b2b-bot
pip install fastapi uvicorn requests pydantic python-dotenv httpx pytest
pytest tests/test_jira_service.py -v
```
Expected: ImportError or ModuleNotFoundError (main.py doesn't exist yet)

- [ ] **Step 3: Implement jira-service/main.py**

```python
# jira-service/main.py
import os
import requests
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import Optional
from dotenv import load_dotenv

load_dotenv()

app = FastAPI()

JIRA_BASE_URL = os.getenv("JIRA_BASE_URL")
JIRA_EMAIL = os.getenv("JIRA_EMAIL")
JIRA_API_TOKEN = os.getenv("JIRA_API_TOKEN")
JIRA_PROJECT_KEY = os.getenv("JIRA_PROJECT_KEY", "GBR")
JIRA_ISSUE_TYPE = os.getenv("JIRA_ISSUE_TYPE", "Bug")
REPO_URL = os.getenv("REPO_URL", "")


class TicketRequest(BaseModel):
    sender_email: str
    message_text: str
    summary: Optional[str] = None
    severity: Optional[str] = None
    component: Optional[str] = None
    steps_to_reproduce: list[str] = []
    account: Optional[str] = None
    user: Optional[str] = None
    deal_id: Optional[str] = None
    description: Optional[str] = None


def severity_to_priority(severity: Optional[str]) -> str:
    mapping = {"P1": "Critical", "P2": "High", "P3": "Medium", "P4": "Low"}
    return mapping.get(severity, "Medium")


def lookup_account_id(email: str) -> Optional[str]:
    """Look up Atlassian accountId for a given email."""
    try:
        resp = requests.get(
            f"{JIRA_BASE_URL}/rest/api/3/user/search",
            params={"query": email},
            auth=(JIRA_EMAIL, JIRA_API_TOKEN),
            timeout=5,
        )
        if resp.status_code == 200 and resp.json():
            return resp.json()[0]["accountId"]
    except Exception:
        pass
    return None


def build_description(req: TicketRequest) -> str:
    parts = [req.description or "No description provided."]
    if req.steps_to_reproduce:
        parts.append("\n*Steps to Reproduce:*\n" + "\n".join(f"{i+1}. {s}" for i, s in enumerate(req.steps_to_reproduce)))
    parts.append(f"\n*Repo:* {REPO_URL}")
    parts.append(f"*Reported via:* b2b_bot")
    parts.append(f"*Original message:* {req.message_text}")
    if req.account:
        parts.append(f"*Account:* {req.account}")
    if req.deal_id:
        parts.append(f"*Deal ID:* {req.deal_id}")
    return "\n".join(parts)


@app.post("/create-ticket")
def create_ticket(req: TicketRequest):
    account_id = lookup_account_id(req.sender_email)

    fields = {
        "project": {"key": JIRA_PROJECT_KEY},
        "issuetype": {"name": JIRA_ISSUE_TYPE},
        "summary": req.summary or "UNKNOWN",
        "description": build_description(req),
        "priority": {"name": severity_to_priority(req.severity)},
        "labels": ["b2b_bot", "auto-created"],
    }

    if req.component:
        fields["components"] = [{"name": req.component}]

    if account_id:
        fields["reporter"] = {"accountId": account_id}

    resp = requests.post(
        f"{JIRA_BASE_URL}/rest/api/2/issue",
        auth=(JIRA_EMAIL, JIRA_API_TOKEN),
        json={"fields": fields},
        timeout=10,
    )

    if resp.status_code not in (200, 201):
        raise HTTPException(status_code=502, detail=f"Jira error: {resp.text}")

    data = resp.json()
    ticket_key = data["key"]
    ticket_url = f"{JIRA_BASE_URL}/browse/{ticket_key}"
    return {"ticket_key": ticket_key, "ticket_url": ticket_url}


@app.get("/health")
def health():
    return {"status": "ok"}
```

- [ ] **Step 4: Run tests to verify they pass**

```bash
pytest tests/test_jira_service.py -v
```
Expected: 3 PASSED

- [ ] **Step 5: Commit**

```bash
git add jira-service/main.py tests/test_jira_service.py
git commit -m "feat: implement jira-service with GBR ticket creation"
```

---

## Task 3: Bulk Ingestion Script

**Files:**
- Create: `b2b-bot/scripts/bulk_ingest.py`
- Create: `b2b-bot/tests/test_bulk_ingest.py`

- [ ] **Step 1: Write failing tests**

```python
# tests/test_bulk_ingest.py
import pytest
import json
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '../scripts'))

from bulk_ingest import (
    group_by_thread,
    detect_resolution,
    RESOLUTION_KEYWORDS,
)

SAMPLE_MESSAGES = [
    {"name": "spaces/X/messages/1", "text": "deal 123 not cartable", "sender": {"email": "a@g.com"}, "createTime": "2024-01-01T10:00:00Z", "thread": {"name": "spaces/X/threads/t1"}, "space": {"name": "spaces/X"}},
    {"name": "spaces/X/messages/2", "text": "this is now fixed", "sender": {"email": "b@g.com"}, "createTime": "2024-01-01T11:00:00Z", "thread": {"name": "spaces/X/threads/t1"}, "space": {"name": "spaces/X"}},
    {"name": "spaces/X/messages/3", "text": "unrelated question", "sender": {"email": "c@g.com"}, "createTime": "2024-01-01T12:00:00Z", "thread": {"name": "spaces/X/threads/t2"}, "space": {"name": "spaces/X"}},
]

def test_group_by_thread():
    grouped = group_by_thread(SAMPLE_MESSAGES)
    assert "spaces/X/threads/t1" in grouped
    assert len(grouped["spaces/X/threads/t1"]) == 2
    assert "spaces/X/threads/t2" in grouped
    assert len(grouped["spaces/X/threads/t2"]) == 1

def test_detect_resolution_true():
    thread = SAMPLE_MESSAGES[:2]
    assert detect_resolution(thread) is True

def test_detect_resolution_false():
    thread = [SAMPLE_MESSAGES[2]]
    assert detect_resolution(thread) is False

def test_resolution_keywords_present():
    for kw in ["fixed", "resolved", "works now", "deployed"]:
        assert kw in RESOLUTION_KEYWORDS
```

- [ ] **Step 2: Run tests to verify they fail**

```bash
pytest tests/test_bulk_ingest.py -v
```
Expected: ImportError (bulk_ingest.py doesn't exist yet)

- [ ] **Step 3: Implement scripts/bulk_ingest.py**

```python
# scripts/bulk_ingest.py
import argparse
import json
import os
import chromadb
from sentence_transformers import SentenceTransformer
from dotenv import load_dotenv

load_dotenv()

CHROMADB_HOST = os.getenv("CHROMADB_HOST", "localhost")
CHROMADB_PORT = int(os.getenv("CHROMADB_PORT", 8000))
COLLECTION_NAME = "chat_messages"

RESOLUTION_KEYWORDS = [
    "fixed", "resolved", "solution", "workaround",
    "deployed", "rolled back", "works now"
]


def group_by_thread(messages: list) -> dict:
    """Group messages by thread name."""
    threads = {}
    for msg in messages:
        thread_key = msg.get("thread", {}).get("name", "unknown")
        threads.setdefault(thread_key, []).append(msg)
    return threads


def detect_resolution(thread_messages: list) -> bool:
    """Return True if any message in the thread contains a resolution keyword."""
    for msg in thread_messages:
        text = msg.get("text", "").lower()
        if any(kw in text for kw in RESOLUTION_KEYWORDS):
            return True
    return False


def ingest(input_file: str):
    print(f"Loading {input_file}...")
    with open(input_file) as f:
        messages = json.load(f)

    model = SentenceTransformer("all-MiniLM-L6-v2")
    client = chromadb.HttpClient(host=CHROMADB_HOST, port=CHROMADB_PORT)
    collection = client.get_or_create_collection(COLLECTION_NAME)

    grouped = group_by_thread(messages)
    total = 0

    for thread_key, thread_msgs in grouped.items():
        has_resolution = detect_resolution(thread_msgs)
        for msg in thread_msgs:
            doc_id = msg.get("name", "")
            text = msg.get("text", "")
            if not doc_id or not text:
                continue

            embedding = model.encode(text).tolist()
            metadata = {
                "sender": msg.get("sender", {}).get("email", ""),
                "text": text,
                "created_at": msg.get("createTime", ""),
                "thread": thread_key,
                "space": msg.get("space", {}).get("name", ""),
                "has_resolution": has_resolution,
            }
            collection.upsert(
                ids=[doc_id],
                embeddings=[embedding],
                documents=[text],
                metadatas=[metadata],
            )
            total += 1
            if total % 500 == 0:
                print(f"  Ingested {total} messages...")

    print(f"Done. Ingested {total} messages into ChromaDB.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", required=True, help="Path to chat_export.json")
    args = parser.parse_args()
    ingest(args.input)
```

- [ ] **Step 4: Run tests to verify they pass**

```bash
pip install chromadb sentence-transformers
pytest tests/test_bulk_ingest.py -v
```
Expected: 4 PASSED

- [ ] **Step 5: Commit**

```bash
git add scripts/bulk_ingest.py tests/test_bulk_ingest.py
git commit -m "feat: implement bulk ingestion script for 22k chat messages"
```

---

## Task 4: RAG Engine — Ingestion + ChromaDB

**Files:**
- Create: `b2b-bot/rag-engine/ingest.py`
- Create: `b2b-bot/tests/test_rag_engine.py` (partial — ingestion tests)

- [ ] **Step 1: Write failing tests for live ingestion**

```python
# tests/test_rag_engine.py (ingestion section)
import pytest
from unittest.mock import patch, MagicMock, call
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '../rag-engine'))

os.environ.update({
    "CHROMADB_HOST": "localhost",
    "CHROMADB_PORT": "8000",
    "ANTHROPIC_API_KEY": "test",
    "REPO_URL": "https://github.com/test/repo",
})

from ingest import ingest_messages, detect_resolution, RESOLUTION_KEYWORDS

SAMPLE_THREAD = [
    {"name": "spaces/X/messages/1", "text": "deal 123 broken", "sender": {"email": "a@g.com"}, "createTime": "2024-01-01T10:00:00Z", "thread": {"name": "spaces/X/threads/t1"}, "space": {"name": "spaces/X"}},
    {"name": "spaces/X/messages/2", "text": "this is now fixed", "sender": {"email": "b@g.com"}, "createTime": "2024-01-01T11:00:00Z", "thread": {"name": "spaces/X/threads/t1"}, "space": {"name": "spaces/X"}},
]

def test_ingest_messages_calls_upsert():
    mock_collection = MagicMock()
    mock_model = MagicMock()
    mock_model.encode.return_value = [0.1] * 384

    ingest_messages(SAMPLE_THREAD, mock_collection, mock_model)

    assert mock_collection.upsert.call_count == 2
    call_args = mock_collection.upsert.call_args_list[0]
    assert call_args.kwargs["ids"] == ["spaces/X/messages/1"]
    assert call_args.kwargs["metadatas"][0]["has_resolution"] is True

def test_ingest_messages_skips_empty_text():
    thread = [{"name": "spaces/X/messages/99", "text": "", "sender": {"email": "a@g.com"}, "createTime": "2024-01-01T10:00:00Z", "thread": {"name": "spaces/X/threads/t1"}, "space": {"name": "spaces/X"}}]
    mock_collection = MagicMock()
    mock_model = MagicMock()
    ingest_messages(thread, mock_collection, mock_model)
    mock_collection.upsert.assert_not_called()
```

- [ ] **Step 2: Run tests to verify they fail**

```bash
pytest tests/test_rag_engine.py -v -k "ingest"
```
Expected: ImportError

- [ ] **Step 3: Implement rag-engine/ingest.py**

```python
# rag-engine/ingest.py
from typing import Any

RESOLUTION_KEYWORDS = [
    "fixed", "resolved", "solution", "workaround",
    "deployed", "rolled back", "works now"
]


def detect_resolution(messages: list) -> bool:
    for msg in messages:
        if any(kw in msg.get("text", "").lower() for kw in RESOLUTION_KEYWORDS):
            return True
    return False


def ingest_messages(messages: list, collection: Any, model: Any):
    """Embed and upsert a list of messages (one thread) into ChromaDB."""
    has_resolution = detect_resolution(messages)

    for msg in messages:
        doc_id = msg.get("name", "")
        text = msg.get("text", "")
        if not doc_id or not text:
            continue

        embedding = model.encode(text).tolist()
        metadata = {
            "sender": msg.get("sender", {}).get("email", ""),
            "text": text,
            "created_at": msg.get("createTime", ""),
            "thread": msg.get("thread", {}).get("name", ""),
            "space": msg.get("space", {}).get("name", ""),
            "has_resolution": has_resolution,
        }
        collection.upsert(
            ids=[doc_id],
            embeddings=[embedding],
            documents=[text],
            metadatas=[metadata],
        )
```

- [ ] **Step 4: Run tests to verify they pass**

```bash
pytest tests/test_rag_engine.py -v -k "ingest"
```
Expected: 2 PASSED

- [ ] **Step 5: Commit**

```bash
git add rag-engine/ingest.py tests/test_rag_engine.py
git commit -m "feat: implement live ingestion module for rag-engine"
```

---

## Task 5: RAG Engine — /analyze Endpoint

**Files:**
- Create: `b2b-bot/rag-engine/main.py`
- Modify: `b2b-bot/tests/test_rag_engine.py` (add /analyze tests)

- [ ] **Step 1: Write failing tests for /analyze**

```python
# Add to tests/test_rag_engine.py

from fastapi.testclient import TestClient

def make_app():
    # Import here after env vars are set
    import importlib
    import main as m
    importlib.reload(m)
    return m.app

def test_analyze_returns_answer():
    mock_collection = MagicMock()
    mock_collection.query.return_value = {
        "documents": [["past issue text"]],
        "metadatas": [[{"sender": "x@g.com", "created_at": "2024-01-01", "has_resolution": True}]],
    }
    mock_model = MagicMock()
    mock_model.encode.return_value = [0.1] * 384

    claude_response = '{"answer": "Deal 123 issue is a known cartability bug.", "create_ticket": false, "ticket_fields": {"summary": null, "severity": null, "component": null, "steps_to_reproduce": [], "account": null, "user": null, "deal_id": null, "description": null}}'

    mock_claude = MagicMock()
    mock_claude.messages.create.return_value = MagicMock(content=[MagicMock(text=claude_response)])

    with patch("main.get_collection", return_value=mock_collection), \
         patch("main.get_model", return_value=mock_model), \
         patch("main.get_claude_client", return_value=mock_claude):
        from main import app
        client = TestClient(app)
        response = client.post("/analyze", json={
            "message": "why is deal 123 not cartable?",
            "sender_email": "user@yourcompany.com",
            "thread_id": "spaces/X/threads/t1",
            "space_id": "spaces/X",
            "thread_context": [{"sender": "user@yourcompany.com", "text": "deal 123 broken", "created_at": "2024-01-01T10:00:00Z"}]
        })

    assert response.status_code == 200
    data = response.json()
    assert "answer" in data
    assert "create_ticket" in data
    assert data["create_ticket"] is False

def test_analyze_malformed_json_fallback():
    mock_collection = MagicMock()
    mock_collection.query.return_value = {"documents": [[]], "metadatas": [[]]}
    mock_model = MagicMock()
    mock_model.encode.return_value = [0.1] * 384

    mock_claude = MagicMock()
    mock_claude.messages.create.return_value = MagicMock(content=[MagicMock(text="not valid json at all")])

    with patch("main.get_collection", return_value=mock_collection), \
         patch("main.get_model", return_value=mock_model), \
         patch("main.get_claude_client", return_value=mock_claude):
        from main import app
        client = TestClient(app)
        response = client.post("/analyze", json={
            "message": "test query",
            "sender_email": "u@g.com",
            "thread_id": "t1",
            "space_id": "s1",
            "thread_context": []
        })

    assert response.status_code == 200
    data = response.json()
    assert data["create_ticket"] is False
    assert "error" in data["answer"].lower() or "trouble" in data["answer"].lower()
```

- [ ] **Step 2: Run tests to verify they fail**

```bash
pytest tests/test_rag_engine.py -v -k "analyze"
```
Expected: ImportError

- [ ] **Step 3: Implement rag-engine/main.py**

```python
# rag-engine/main.py
import os
import json
import chromadb
from fastapi import FastAPI
from pydantic import BaseModel
from typing import Optional
from dotenv import load_dotenv
from anthropic import Anthropic
from sentence_transformers import SentenceTransformer
from ingest import ingest_messages

load_dotenv()

app = FastAPI()

CHROMADB_HOST = os.getenv("CHROMADB_HOST", "localhost")
CHROMADB_PORT = int(os.getenv("CHROMADB_PORT", 8000))
ANTHROPIC_API_KEY = os.getenv("ANTHROPIC_API_KEY")
REPO_URL = os.getenv("REPO_URL", "")
COLLECTION_NAME = "chat_messages"

_model = None
_collection = None
_claude = None


def get_model():
    global _model
    if _model is None:
        _model = SentenceTransformer("all-MiniLM-L6-v2")
    return _model


def get_collection():
    global _collection
    if _collection is None:
        client = chromadb.HttpClient(host=CHROMADB_HOST, port=CHROMADB_PORT)
        _collection = client.get_or_create_collection(COLLECTION_NAME)
    return _collection


def get_claude_client():
    global _claude
    if _claude is None:
        _claude = Anthropic(api_key=ANTHROPIC_API_KEY)
    return _claude


SYSTEM_PROMPT = """You are a B2B support bot for Your company's merchant platform. You help engineers investigate issues, answer technical queries, and create Jira tickets.

You MUST respond with valid JSON only — no prose, no markdown, no explanation outside the JSON structure.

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

Set create_ticket=true only when the message describes a production issue, bug, or broken functionality. Do NOT create tickets for general questions, how-tos, or informational queries.
If a ticket field cannot be extracted from context, set it to null."""


class ThreadMessage(BaseModel):
    sender: str
    text: str
    created_at: str


class AnalyzeRequest(BaseModel):
    message: str
    sender_email: str
    thread_id: str
    space_id: str
    thread_context: list[ThreadMessage] = []


def build_user_prompt(req: AnalyzeRequest, similar: list) -> str:
    context = "\n".join(
        f"  [{m['created_at']}] {m['sender']}: {m['text']} (resolved: {m['has_resolution']})"
        for m in similar
    )
    thread = "\n".join(f"  {m.sender}: {m.text}" for m in req.thread_context)
    return f"""User query: {req.message}
Sender: {req.sender_email}
Thread context (last messages):
{thread or '  (none)'}

Similar past issues from history:
{context or '  (none found)'}

GitHub repo: {REPO_URL}"""


def call_claude(prompt: str) -> dict:
    claude = get_claude_client()
    for attempt in range(2):
        try:
            resp = claude.messages.create(
                model="claude-sonnet-4-6",
                max_tokens=1024,
                system=SYSTEM_PROMPT,
                messages=[{"role": "user", "content": prompt}],
            )
            return json.loads(resp.content[0].text)
        except (json.JSONDecodeError, Exception):
            if attempt == 1:
                return {
                    "answer": "I'm having trouble processing your request.",
                    "create_ticket": False,
                    "ticket_fields": {},
                }
    return {"answer": "I'm having trouble processing your request.", "create_ticket": False, "ticket_fields": {}}


@app.post("/analyze")
def analyze(req: AnalyzeRequest):
    model = get_model()
    collection = get_collection()

    # Ingest the incoming thread
    ingest_messages(
        [{"name": f"{req.space_id}/messages/live", "text": req.message,
          "sender": {"email": req.sender_email}, "createTime": "",
          "thread": {"name": req.thread_id}, "space": {"name": req.space_id}}],
        collection, model
    )

    # Query similar past messages
    embedding = model.encode(req.message).tolist()
    results = collection.query(query_embeddings=[embedding], n_results=5)
    similar = results.get("metadatas", [[]])[0]

    prompt = build_user_prompt(req, similar)
    result = call_claude(prompt)

    return {
        "answer": result.get("answer", ""),
        "create_ticket": result.get("create_ticket", False),
        "ticket_fields": result.get("ticket_fields", {}),
    }


@app.get("/health")
def health():
    try:
        get_collection()
        return {"ready": True}
    except Exception:
        return {"ready": False}
```

- [ ] **Step 4: Run all rag-engine tests**

```bash
pytest tests/test_rag_engine.py -v
```
Expected: 4 PASSED

- [ ] **Step 5: Commit**

```bash
git add rag-engine/main.py tests/test_rag_engine.py
git commit -m "feat: implement rag-engine /analyze endpoint with ChromaDB + Claude"
```

---

## Task 6: Webhook Service

**Files:**
- Create: `b2b-bot/webhook-service/main.py`
- Create: `b2b-bot/tests/test_webhook.py`

- [ ] **Step 1: Write failing tests**

```python
# tests/test_webhook.py
import pytest
from unittest.mock import patch, MagicMock
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '../webhook-service'))

os.environ.update({
    "RAG_ENGINE_URL": "http://rag-engine:8081",
    "JIRA_SERVICE_URL": "http://jira-service:8082",
    "GOOGLE_SERVICE_ACCOUNT_JSON": "/tmp/fake.json",
})

from fastapi.testclient import TestClient
from main import app

client = TestClient(app)

VALID_EVENT = {
    "type": "MESSAGE",
    "message": {
        "name": "spaces/X/messages/1",
        "text": "@b2b_bot why is deal 123 not cartable?",
        "sender": {"email": "user@yourcompany.com", "displayName": "User"},
        "createTime": "2024-01-01T10:00:00Z",
        "thread": {"name": "spaces/X/threads/t1"},
        "space": {"name": "spaces/X"},
    }
}

def test_invalid_token_returns_200_unauthorized():
    with patch("main.verify_google_token", side_effect=Exception("Invalid token")):
        response = client.post("/webhook", json=VALID_EVENT,
                               headers={"Authorization": "Bearer bad_token"})
    assert response.status_code == 200
    assert response.json()["text"] == "Unauthorized"

def test_rag_engine_unreachable_returns_200_error():
    with patch("main.verify_google_token", return_value=True), \
         patch("main.call_rag_engine", side_effect=Exception("Connection refused")):
        response = client.post("/webhook", json=VALID_EVENT,
                               headers={"Authorization": "Bearer valid"})
    assert response.status_code == 200
    assert "trouble" in response.json()["text"].lower()

def test_successful_response_no_ticket():
    rag_result = {"answer": "This is a known issue.", "create_ticket": False, "ticket_fields": {}}
    with patch("main.verify_google_token", return_value=True), \
         patch("main.call_rag_engine", return_value=rag_result), \
         patch("main.post_to_chat") as mock_post:
        response = client.post("/webhook", json=VALID_EVENT,
                               headers={"Authorization": "Bearer valid"})
    assert response.status_code == 200
    assert response.json()["text"] == "This is a known issue."

def test_successful_response_with_ticket():
    rag_result = {
        "answer": "Deal 123 is not cartable.",
        "create_ticket": True,
        "ticket_fields": {"summary": "Deal 123 not cartable", "severity": "P2",
                          "component": "metro-draft-service", "steps_to_reproduce": [],
                          "account": None, "user": None, "deal_id": "123", "description": "Details"}
    }
    jira_result = {"ticket_key": "GBR-999", "ticket_url": "https://jira/browse/GBR-999"}
    with patch("main.verify_google_token", return_value=True), \
         patch("main.call_rag_engine", return_value=rag_result), \
         patch("main.call_jira_service", return_value=jira_result), \
         patch("main.post_to_chat") as mock_post:
        response = client.post("/webhook", json=VALID_EVENT,
                               headers={"Authorization": "Bearer valid"})
    assert response.status_code == 200
    assert "GBR-999" in response.json()["text"]
```

- [ ] **Step 2: Run tests to verify they fail**

```bash
pytest tests/test_webhook.py -v
```
Expected: ImportError

- [ ] **Step 3: Implement webhook-service/main.py**

```python
# webhook-service/main.py
import os
import httpx
from fastapi import FastAPI, Request
from dotenv import load_dotenv
from google.oauth2 import id_token, service_account
from google.auth.transport import requests as google_requests
from googleapiclient.discovery import build

load_dotenv()

app = FastAPI()

RAG_ENGINE_URL = os.getenv("RAG_ENGINE_URL", "http://rag-engine:8081")
JIRA_SERVICE_URL = os.getenv("JIRA_SERVICE_URL", "http://jira-service:8082")
GOOGLE_SA_JSON = os.getenv("GOOGLE_SERVICE_ACCOUNT_JSON")

CHAT_SCOPES = [
    "https://www.googleapis.com/auth/chat.bot",
    "https://www.googleapis.com/auth/chat.messages",
]


def get_chat_credentials():
    creds = service_account.Credentials.from_service_account_file(
        GOOGLE_SA_JSON, scopes=CHAT_SCOPES
    )
    return creds


def fetch_thread_context(space_id: str, thread_name: str) -> list:
    """Fetch the last 5 messages from a thread via Google Chat API."""
    try:
        creds = get_chat_credentials()
        service = build("chat", "v1", credentials=creds)
        result = service.spaces().messages().list(
            parent=space_id,
            pageSize=5,
            filter=f'thread.name = "{thread_name}"',
        ).execute()
        messages = result.get("messages", [])
        return [
            {
                "sender": m.get("sender", {}).get("email", ""),
                "text": m.get("text", ""),
                "created_at": m.get("createTime", ""),
            }
            for m in messages
        ]
    except Exception:
        return []


def verify_google_token(token: str, audience: str):
    """Verify the Google-signed JWT from Google Chat."""
    id_token.verify_oauth2_token(token, google_requests.Request(), audience)


def call_rag_engine(payload: dict) -> dict:
    resp = httpx.post(f"{RAG_ENGINE_URL}/analyze", json=payload, timeout=30)
    resp.raise_for_status()
    return resp.json()


def call_jira_service(payload: dict) -> dict:
    resp = httpx.post(f"{JIRA_SERVICE_URL}/create-ticket", json=payload, timeout=15)
    resp.raise_for_status()
    return resp.json()


def post_to_chat(space_id: str, thread_name: str, text: str, creds):
    """Post a message back to the Google Chat thread."""
    from googleapiclient.discovery import build
    service = build("chat", "v1", credentials=creds)
    service.spaces().messages().create(
        parent=space_id,
        body={"text": text, "thread": {"name": thread_name}},
    ).execute()


@app.post("/webhook")
async def webhook(request: Request):
    # Always return HTTP 200 — Google Chat retries on non-2xx
    auth_header = request.headers.get("Authorization", "")
    token = auth_header.replace("Bearer ", "")

    try:
        audience = str(request.url)
        verify_google_token(token, audience)
    except Exception:
        return {"text": "Unauthorized"}

    body = await request.json()
    if body.get("type") != "MESSAGE":
        return {"text": ""}

    msg = body.get("message", {})
    text = msg.get("text", "")
    sender_email = msg.get("sender", {}).get("email", "")
    thread_name = msg.get("thread", {}).get("name", "")
    space_id = msg.get("space", {}).get("name", "")

    # Fetch last 5 messages in the thread for context
    thread_context = fetch_thread_context(space_id, thread_name)

    try:
        rag_payload = {
            "message": text,
            "sender_email": sender_email,
            "thread_id": thread_name,
            "space_id": space_id,
            "thread_context": thread_context,
        }
        rag_result = call_rag_engine(rag_payload)
    except Exception:
        return {"text": "Sorry, I'm having trouble processing your request. Please try again in a moment."}

    answer = rag_result.get("answer", "")
    create_ticket = rag_result.get("create_ticket", False)
    ticket_fields = rag_result.get("ticket_fields", {})

    if create_ticket and ticket_fields:
        try:
            jira_payload = {
                "sender_email": sender_email,
                "message_text": text,
                **ticket_fields,
            }
            jira_result = call_jira_service(jira_payload)
            ticket_url = jira_result.get("ticket_url", "")
            response_text = f"{answer}\n\n🎫 Ticket created: {ticket_url}"
        except Exception:
            response_text = f"{answer}\n\n⚠️ Ticket creation failed — please file manually."
    else:
        response_text = answer

    return {"text": response_text}


@app.get("/health")
def health():
    return {"status": "ok"}
```

- [ ] **Step 4: Run all webhook tests**

```bash
pytest tests/test_webhook.py -v
```
Expected: 4 PASSED

- [ ] **Step 5: Commit**

```bash
git add webhook-service/main.py tests/test_webhook.py
git commit -m "feat: implement webhook-service with Google Chat JWT auth and routing"
```

---

## Task 7: Integration + End-to-End Smoke Test

**Files:**
- No new files — uses Docker Compose

- [ ] **Step 1: Run bulk ingestion against local ChromaDB**

```bash
cd b2b-bot
cp /path/to/chat_export.json .
docker-compose up chromadb -d
# Wait for ChromaDB to be ready
sleep 5
pip install chromadb sentence-transformers python-dotenv
python scripts/bulk_ingest.py --input chat_export.json
```
Expected: "Done. Ingested 22733 messages into ChromaDB."

- [ ] **Step 2: Start all services**

```bash
cp .env.example .env
# Fill in real values: ANTHROPIC_API_KEY, JIRA_*, GOOGLE_SERVICE_ACCOUNT_JSON
docker-compose up --build
```
Expected: All 4 containers running, no crash loops.

- [ ] **Step 3: Verify RAG engine health**

```bash
curl http://localhost:8081/health
```
Expected: `{"ready": true}`

- [ ] **Step 4: Verify Jira service health**

```bash
curl http://localhost:8082/health
```
Expected: `{"status": "ok"}`

- [ ] **Step 5: Smoke test /analyze directly**

```bash
curl -X POST http://localhost:8081/analyze \
  -H "Content-Type: application/json" \
  -d '{
    "message": "why is deal 123 not cartable?",
    "sender_email": "test@yourcompany.com",
    "thread_id": "spaces/test/threads/t1",
    "space_id": "spaces/test",
    "thread_context": []
  }'
```
Expected: JSON with `answer`, `create_ticket`, `ticket_fields` keys.

- [ ] **Step 6: Register webhook URL in Google Chat API console**

1. Go to Google Cloud Console → APIs & Services → Google Chat API
2. Under Configuration → Bot URL: `http://<your-host>:8080/webhook`
3. Enable the bot in your Google Chat space

- [ ] **Step 7: End-to-end test in Google Chat**

In the target Google Chat space:
- Post: `@b2b_bot what is metro-draft-service?` → expect answer, no ticket
- Post: `@b2b_bot deal 456 is returning 500 errors since this morning` → expect answer + GBR ticket URL

- [ ] **Step 8: Commit final state**

```bash
git add .
git commit -m "feat: complete b2b-bot integration — all services running end-to-end"
```

---

## Running All Tests

```bash
cd b2b-bot
pip install fastapi uvicorn requests pydantic python-dotenv httpx pytest \
            chromadb sentence-transformers anthropic google-auth google-api-python-client
pytest tests/ -v
```
Expected: All tests PASS.
