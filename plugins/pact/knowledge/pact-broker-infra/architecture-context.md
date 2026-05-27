---
service: "pact-broker"
title: Architecture Context
generated: "2026-04-16"
type: architecture-context
architecture_refs:
  system: ""
  containers: []
---

# Architecture Context

> No `architecture/` folder found in this repository. Architecture enrichment (C4 diagrams, ADRs, component diagrams) was skipped. If diagrams are maintained elsewhere (e.g., Confluence), link them here.

## System Context

The Pact Broker sits at the center of Your company's consumer-driven contract testing workflow. It acts as the shared truth store that decouples consumer and provider test execution in time and space.

```
  Consumer services          Pact Broker (this service)         Provider services
  ─────────────────          ──────────────────────────         ─────────────────
  Run consumer tests    -->  Store pact (PUT /pacts/...)   <--  Pull latest pact
  (generate pact file)       Record verification result    -->  Run provider tests
                             Gate: can-i-deploy?           <--  CI/CD pipelines
```

## Deployment Topology

| Environment | Kubernetes Cluster | Context | Namespace |
|------------|-------------------|---------|-----------|
| Staging | gcp-stable-us-central1 | pact-broker-gcp-staging-us-central1 | pact-broker-staging |
| Production | gcp-stable-us-central1 | pact-broker-gcp-production-us-central1 | pact-broker (implied) |

Both environments run in GCP region `us-central1`.

## Container Architecture

The deployed unit is a single container:

| Property | Value |
|----------|-------|
| Image | docker-conveyor.yourcompanydev.com/pact-foundation/pact-broker:2.135.0-pactbroker2.117.1 |
| Port | 9292 (HTTP) |
| Replicas | 2 (fixed, staging and production) |
| HPA | Disabled (minReplicas = maxReplicas = 2, hpaTargetUtilization: 100) |
| Pod Disruption Budget | maxUnavailable: 20% |

## Resource Allocation

| Resource | Request | Limit |
|----------|---------|-------|
| CPU | 100m | none (limit disabled) |
| Memory | 512Mi | 1Gi |

## Persistence

State is stored entirely in PostgreSQL. The container is stateless. Horizontal scaling is constrained by Pact Broker's upstream recommendations rather than by resource pressure.

## Architecture Gaps

The following architectural artifacts are absent from this repository:

- C4 diagrams (system context, container, component).
- Architecture Decision Records (ADRs).
- Network topology diagrams.
- Dependency graph between consumer and provider services.

If these exist in Confluence, link them in this file under an `## External References` section.
