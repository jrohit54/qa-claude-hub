---
service: "pact-broker"
title: Data Stores
generated: "2026-04-16"
type: data-stores
---

# Data Stores

## PostgreSQL

The Pact Broker uses a single PostgreSQL database as its primary and only data store. There is no caching layer.

### Connection Details

| Property | Staging | Production |
|----------|---------|------------|
| Host | pact_broker-rw-na-staging-pg-db.gds.stable.gcp.yourcompanydev.com | pact_broker-rw-na-prod-pg-db.gds.stable.gcp.yourcompanydev.com |
| Database name | pact_broker_stg | pact_broker_prd |
| Username | pact_broker_stg_dba | (in secrets submodule) |
| Port | 5432 (standard) | 5432 (standard) |
| Provider | GDS (YourCompany Data Services) on GCP | GDS on GCP |

### Data Stored

| Category | Description |
|----------|-------------|
| Pacts (contracts) | Consumer pact files, stored per consumer/provider/version |
| Pacticipant versions | Consumer and provider version records, tags, branches |
| Verification results | Provider verification outcomes per pact version SHA |
| Webhooks | Configured outbound webhook definitions |
| Release/environment info | Deployment records (when recorded via `record-deployment`) |
| Pact content hashes | SHA hashes used to detect content changes between versions |

### Schema Management

The database schema is managed entirely by the upstream `pact-foundation/pact-broker` application. Schema migrations run automatically on container startup. No custom migration tooling exists in this repository.

### Credentials and Secrets

Database passwords are not stored in this repository. They are managed in the `QA/pact-broker-secrets` git submodule mounted at `.meta/deployment/cloud/secrets/`. The submodule is referenced at deploy time by `deploy.sh` via the `-f .meta/deployment/cloud/secrets/cloud/<env>.yml` Helm values flag.

## Caches

> No evidence found in codebase.
