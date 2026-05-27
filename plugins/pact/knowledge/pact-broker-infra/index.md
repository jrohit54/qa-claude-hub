---
service: "pact-broker"
title: "Pact Broker Documentation"
generated: "2026-04-16"
type: index
architecture_refs:
  system: ""
  containers: []
tech_stack:
  language: "Ruby (bundled in upstream image)"
  framework: "pact-foundation/pact-broker 2.117.1"
  runtime: "Alpine Linux (Docker)"
---

# Pact Broker Documentation

Infrastructure configuration repository for the centralized Pact Broker service operated by the QA Tribe at your company.

## Contents

| File | Description |
|------|-------------|
| [overview.md](overview.md) | Service identity, purpose, team, and tech stack |
| [architecture-context.md](architecture-context.md) | System context and architectural notes |
| [api-surface.md](api-surface.md) | Exposed HTTP endpoints and authentication |
| [events.md](events.md) | Webhooks and async event flows |
| [data-stores.md](data-stores.md) | PostgreSQL databases (staging and production) |
| [integrations.md](integrations.md) | External and internal service dependencies |
| [configuration.md](configuration.md) | Environment variables, secrets, and config files |
| [deployment.md](deployment.md) | CI/CD pipeline, Helm chart, Kubernetes deployment |
| [runbook.md](runbook.md) | Operational procedures: health checks, rollback, scaling |
| [flows/index.md](flows/index.md) | Index of all documented process flows |

## Note on Architecture

No `architecture/` folder exists in this repository. Architecture enrichment (C4 diagrams, ADRs) was skipped. See [architecture-context.md](architecture-context.md) for details.
