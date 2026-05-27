---
service: "pact-broker"
title: "Flow: Contract Verification and Status Recording"
generated: "2026-04-16"
type: flow
trigger: "Provider CI/CD (synchronous, API call)"
---

# Flow: Contract Verification and Status Recording

## Overview

A provider service fetches the latest pact from the Pact Broker, runs its verification tests against that pact, and records the verification result. This flow updates the compatibility matrix that `can-i-deploy` queries.

## Trigger

Provider CI/CD is triggered either by a scheduled pipeline, a commit to the provider repository, or a webhook fired by the Pact Broker when a consumer publishes a new pact.

## Steps

| Step | Actor | Action | Details |
|------|-------|--------|---------|
| 1 | Provider CI | Fetch pact | `GET /pacts/provider/{provider}/consumer/{consumer}/latest` (unauthenticated, public read). |
| 2 | Provider CI | Run verification tests | Provider test suite replays pact interactions against the running provider. |
| 3 | Provider CI | Authenticate | HTTP Basic Auth with `admin_pact_broker` credentials for the write call. |
| 4 | Provider CI | Publish result | `POST /pacts/provider/{provider}/pact-version/{sha}/verification-results` with success/failure and the provider version. |
| 5 | Pact Broker | Persist verification | Stores the verification result in PostgreSQL, linked to the consumer pact SHA and provider version. |
| 6 | Pact Broker | Update matrix | The compatibility matrix (`/matrix`) is updated. Subsequent `can-i-deploy` checks for this pair reflect the new result. |
| 7 | Pact Broker | Fire webhook (if configured) | Fires `Provider verification succeeded` or `Provider verification failed` webhook to configured targets. |

## Success Criteria

- Broker responds with HTTP 201 to the verification POST.
- `GET /matrix?pacticipant={consumer}&version={cv}&pacticipant={provider}&version={pv}` shows a verified row.

## Failure Modes

| Failure | Impact | Resolution |
|---------|--------|------------|
| Verification tests fail | Result recorded as failed; `can-i-deploy` blocks promotion | Provider team must fix the incompatibility and re-run. |
| Authentication failure (401) | Result not recorded; matrix not updated | Verify provider CI has correct broker credentials. |
| Database unavailable | Result not recorded | Investigate PostgreSQL. Verification can be re-run once DB is restored. |
| Pact not found (404) | Provider cannot fetch pact | Verify consumer has published using the correct provider name. |

## Authentication

Fetching pacts (`GET`) requires no credentials. Publishing verification results (`POST`) requires Basic Auth.
