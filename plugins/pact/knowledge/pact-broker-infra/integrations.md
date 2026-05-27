---
service: "pact-broker"
title: Integrations
generated: "2026-04-16"
type: integrations
---

# Integrations

## External Dependencies

| System | Protocol | Port | Criticality | Purpose |
|--------|----------|------|-------------|---------|
| PostgreSQL (GDS/GCP) | TCP | 5432 | Critical | Primary data store. Service cannot start without a healthy database connection. |
| GitHub Enterprise (github.yourcompany.com) | HTTPS | 443 | Non-critical | Outbound webhook target. Triggers provider verification pipelines on pact change events. |
| GitHub.com | HTTPS | 443 | Non-critical | Outbound webhook target (public repos, if configured). |
| Deploybot | HTTPS | 443 | Critical for deployment | Orchestrates Kubernetes deployments. Manages approval gates and deployment lifecycle. |

## Internal YourCompany Infrastructure

| System | Role | Notes |
|--------|------|-------|
| Jenkins | CI pipeline execution | Triggers Docker image build via `java-pipeline-dsl@latest-2` shared library. Pushes image to `docker-conveyor.yourcompanydev.com`. |
| Docker Registry (docker-conveyor.yourcompanydev.com) | Container image storage | Stores built images. Kubernetes nodes pull from this registry at deploy time. |
| Artifactory (artifactory.yourcompanydev.com) | Helm chart repository | Hosts `cmf-generic-api` chart used by the deploy script. |
| Kubernetes (GKE, gcp-stable-us-central1) | Container orchestration | Runs staging and production workloads. Krane applies manifests rendered by Helm. |

## Upstream Callers (Consumers of this Service)

| Caller | Integration Point | Description |
|--------|------------------|-------------|
| Consumer service CI | PUT `/pacts/...` | Publishes pact files after consumer test execution. |
| Provider service CI | POST `/pacts/.../verification-results` | Records verification outcomes after provider test execution. |
| Any service CI/CD | GET `/can-i-deploy` | Deployment gate check. Blocks promotion if verification is missing or failing. |
| QA engineers | Web UI / HAL browser | Reviews pact status, webhook configuration, and matrix compatibility. |

## Dependency Health Impact

If PostgreSQL is unavailable, the Pact Broker becomes fully non-functional. All reads and writes fail, and the `/diagnostic/status/heartbeat` endpoint will return an error, triggering Kubernetes liveness and readiness probe failures. Pods will be restarted and eventually marked unavailable.

Webhook delivery failures (GitHub unreachable) are non-blocking: the broker logs the failure and retries according to upstream retry policy. Contract publishing and verification are unaffected.
