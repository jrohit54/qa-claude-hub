---
service: "pact-broker"
title: "Flow: Contract Publishing"
generated: "2026-04-16"
type: flow
trigger: "Consumer CI/CD (synchronous, API call)"
---

# Flow: Contract Publishing

## Overview

A consumer service publishes a pact file to the Pact Broker after its consumer-side contract tests pass. This flow stores the contract and optionally triggers provider verification via webhook.

## Trigger

A consumer CI/CD job completes consumer tests and calls the Pact Broker API with the generated pact file. This is typically done via the Pact CLI or a Pact SDK publish command.

## Steps

| Step | Actor | Action | Details |
|------|-------|--------|---------|
| 1 | Consumer CI | Run consumer tests | Pact SDK generates a pact JSON file describing the expected interactions. |
| 2 | Consumer CI | Authenticate | HTTP Basic Auth with `admin_pact_broker` credentials. |
| 3 | Consumer CI | Publish pact | `PUT /pacts/provider/{provider}/consumer/{consumer}/version/{version}` with the pact JSON body. |
| 4 | Pact Broker | Persist contract | Stores the pact in PostgreSQL. Records the consumer version, provider name, and a content SHA. |
| 5 | Pact Broker | Detect content change | Compares the content SHA against the previous version. Marks as changed if different. |
| 6 | Pact Broker | Fire webhook (if configured) | If a webhook exists for `Contract published with content changed`, POSTs to the configured GitHub/GHE URL (must be in whitelist). |
| 7 | GitHub/GHE | Trigger provider CI | Receives the webhook and triggers the provider verification pipeline (e.g., `workflow_dispatch`). |

## Success Criteria

- Pact Broker responds with HTTP 201 (created) or 200 (updated).
- The pact is retrievable via `GET /pacts/provider/{provider}/consumer/{consumer}/latest`.

## Failure Modes

| Failure | Impact | Resolution |
|---------|--------|------------|
| Authentication failure (401) | Publish blocked | Verify `PACT_BROKER_BASIC_AUTH_USERNAME` and password are correct in the CI environment. |
| Database unavailable | Publish fails (500) | Investigate PostgreSQL connectivity. See runbook. |
| Webhook delivery failure | Provider CI not triggered | Non-blocking for publish. Provider team must trigger verification manually or wait for the next scheduled run. |

## Authentication

Write operations require HTTP Basic Auth. Read operations (`GET`) are open due to `PACT_BROKER_ALLOW_PUBLIC_READ=true`.
