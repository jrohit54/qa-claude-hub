---
service: "pact-broker"
title: API Surface
generated: "2026-04-16"
type: api-surface
---

# API Surface

The Pact Broker exposes a HAL/HATEOAS REST API provided by the upstream `pact-foundation/pact-broker` application. All endpoints are served on port `9292` over HTTP.

## Authentication

| Mode | Mechanism | Credentials |
|------|-----------|-------------|
| Write operations | HTTP Basic Auth | Username: `admin_pact_broker`; password from Kubernetes secret |
| Read operations | Unauthenticated | `PACT_BROKER_ALLOW_PUBLIC_READ=true` permits all GET requests without credentials |

## Health and Diagnostics

| Method | Path | Auth | Notes |
|--------|------|------|-------|
| GET | `/diagnostic/status/heartbeat` | None | Used by Kubernetes readiness and liveness probes. Returns 200 when the application is healthy. |

## Contract Management

| Method | Path | Auth | Notes |
|--------|------|------|-------|
| PUT | `/pacts/provider/{provider}/consumer/{consumer}/version/{version}` | Basic Auth | Publishes a pact. Consumer CI calls this after generating the pact file. |
| GET | `/pacts/provider/{provider}/consumer/{consumer}/latest` | Public | Retrieves the latest pact for a provider/consumer pair. |
| GET | `/pacts/provider/{provider}/consumer/{consumer}/version/{version}` | Public | Retrieves a specific pact version. |

## Verification Results

| Method | Path | Auth | Notes |
|--------|------|------|-------|
| POST | `/pacts/provider/{provider}/pact-version/{sha}/verification-results` | Basic Auth | Records provider verification outcome for a specific pact version SHA. |

## Can-I-Deploy

| Method | Path | Auth | Notes |
|--------|------|------|-------|
| GET | `/matrix` | Public | Full compatibility matrix between pacticipants. |
| GET | `/can-i-deploy` | Public | Deployment gate check. Query params: `pacticipant`, `version` (or `latest`), `to` (environment or tag). |

## Webhook Management

| Method | Path | Auth | Notes |
|--------|------|------|-------|
| POST | `/webhooks` | Basic Auth | Creates an outbound webhook. Targets must be in `PACT_BROKER_WEBHOOK_HOST_WHITELIST`. |
| GET | `/webhooks` | Public | Lists all configured webhooks. |

## Rate Limits

> No evidence found in codebase.

## Feature Flags

> No evidence found in codebase.

## API Versioning

The Pact Broker API follows the upstream pact-foundation versioning scheme. No custom versioning layer exists in this repository. The deployed API version corresponds to upstream app version `2.117.1`.
