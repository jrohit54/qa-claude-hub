---
service: "pact-broker"
title: "Flow: Can-I-Deploy Gate Check"
generated: "2026-04-16"
type: flow
trigger: "CI/CD pipeline (synchronous, deployment gate)"
---

# Flow: Can-I-Deploy Gate Check

## Overview

Before promoting a build to an environment, CI/CD pipelines query the Pact Broker to confirm that the version being deployed is compatible with all its integration partners. A failing `can-i-deploy` check blocks the deployment.

## Trigger

A CI/CD pipeline stage configured to gate deployment calls the Pact Broker's `can-i-deploy` endpoint (or the equivalent Pact CLI command) immediately before approving the deployment step.

## Steps

| Step | Actor | Action | Details |
|------|-------|--------|---------|
| 1 | CI/CD pipeline | Call can-i-deploy | `GET /can-i-deploy?pacticipant={name}&version={version}&to={environment}` or via `pact-broker can-i-deploy` CLI. |
| 2 | Pact Broker | Query matrix | Looks up verification results in PostgreSQL for the given pacticipant version against all integration partners in the target environment. |
| 3 | Pact Broker | Return result | Responds with a JSON body containing `{ "summary": { "deployable": true/false }, "matrix": [...] }` and HTTP 200. |
| 4 | CI/CD pipeline | Gate decision | If `deployable: true`, proceed. If `deployable: false`, fail the pipeline step and block promotion. |

## Query Parameters

| Parameter | Description | Example |
|-----------|-------------|---------|
| `pacticipant` | Name of the service being deployed | `my-consumer` |
| `version` | Version being deployed | `1.2.3` or `git-sha` |
| `to` | Target environment or tag | `production` |
| `latest` | Use latest version instead of a specific version | `true` |

## Success Criteria

- Broker returns HTTP 200 with `"deployable": true`.
- All integration partners have a passing verification result for the queried version.

## Failure Modes

| Failure | Impact | Resolution |
|---------|--------|------------|
| `deployable: false` | Deployment blocked | Identify the failing pair from `matrix` response; trigger or await provider verification. |
| Verification missing (no result) | Treated as not deployable | Provider has not verified the pact yet; wait or trigger provider CI. |
| Broker unreachable | CI step fails | Check broker health. If the broker is down and deployment must proceed, a temporary bypass requires explicit QA Tribe approval. |
| Wrong pacticipant name | 404 or empty matrix | Verify the name matches exactly what was used during pact publishing. |

## Authentication

`GET /can-i-deploy` requires no authentication (`PACT_BROKER_ALLOW_PUBLIC_READ=true`).
