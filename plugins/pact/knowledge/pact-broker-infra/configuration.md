---
service: "pact-broker"
title: Configuration
generated: "2026-04-16"
type: configuration
---

# Configuration

## Environment Variables

All environment variables are injected at deploy time via Helm values. Non-secret values are defined in the per-environment YAML files under `.meta/deployment/cloud/components/app/`. Secret values come from the secrets submodule.

| Variable | Required | Staging Value | Production Value | Purpose |
|----------|----------|--------------|-----------------|---------|
| `PACT_BROKER_DATABASE_HOST` | Yes | `pact_broker-rw-na-staging-pg-db.gds.stable.gcp.yourcompanydev.com` | `pact_broker-rw-na-prod-pg-db.gds.stable.gcp.yourcompanydev.com` | PostgreSQL host |
| `PACT_BROKER_DATABASE_NAME` | Yes | `pact_broker_stg` | `pact_broker_prd` | Database name |
| `PACT_BROKER_DATABASE_USERNAME` | Yes | `pact_broker_stg_dba` | (secrets submodule) | Database user |
| `PACT_BROKER_DATABASE_PASSWORD` | Yes | (secrets submodule) | (secrets submodule) | Database password |
| `PACT_BROKER_LOG_FORMAT` | No | `json` | `json` | Log format: `json` or `text` |
| `PACT_BROKER_LOG_LEVEL` | No | `debug` | not set (defaults to `info`) | Log verbosity. Set permanently to `debug` in staging as of 2026-04-23 to expose `payload.*` structured fields in Kibana. SQL logging remains off (`sql_log_level=none` default since v2.99+) — no performance impact. |
| `PACT_BROKER_LOG_STREAM` | No | `file` | `file` | Log destination: `file` writes to `/pact_broker/log/pact_broker.log` |
| `PACT_BROKER_ALLOW_PUBLIC_READ` | No | `true` | `true` | Permits unauthenticated GET requests |
| `PACT_BROKER_BASIC_AUTH_USERNAME` | No | `admin_pact_broker` | `admin_pact_broker` | Username for write operations |
| `PACT_BROKER_BASIC_AUTH_PASSWORD` | No | (secrets submodule) | (secrets submodule) | Password for write operations |
| `PACT_BROKER_WEBHOOK_HOST_WHITELIST` | No | `github.yourcompany.com github.com` | `github.yourcompany.com github.com` | Space-separated list of allowed webhook target hosts |

## Configuration Files

| File | Purpose |
|------|---------|
| `.deploy_bot.yml` | Defines Deploybot deployment targets (staging-us-central1, defaults). Sets deployment image, notify events, datacenter, and environment vars for the deploy runner. |
| `Jenkinsfile` | Declares the Jenkins pipeline using the `java-pipeline-dsl@latest-2` shared library. Configures `dockerBuildPipeline` with `staging-us-central1` as deploy target. |
| `.meta/deployment/cloud/components/app/staging-us-central1.yml` | Helm values for staging: image, replicas, resource limits, probes, env vars, log config. |
| `.meta/deployment/cloud/components/app/production-us-central1.yml` | Helm values for production. Not present in the working tree at time of documentation; expected to mirror staging with production-specific overrides. |
| `.meta/deployment/cloud/scripts/deploy.sh` | Runs `helm3 template` to render Kubernetes manifests and pipes them to `krane deploy`. Accepts environment and namespace as positional arguments. |
| `.meta/deployment/cloud/secrets/` | Git submodule (repo: QA/pact-broker-secrets). Contains per-environment secrets as Helm values files. Never committed to the main repo. |

## Secrets Management

Secrets (database passwords, Basic Auth password) are stored in the `QA/pact-broker-secrets` repository, referenced as a git submodule. The deploy script merges the secrets values file with the component values file at render time:

```bash
helm3 template cmf-generic-api \
  --repo http://artifactory.yourcompanydev.com/artifactory/helm-generic/ \
  --version '3.95.1' \
  -f .meta/deployment/cloud/secrets/cloud/<env>.yml \
  -f .meta/deployment/cloud/components/app/<env>.yml \
  --set changeCause="${DEPLOYBOT_LOGBOOK_TICKET}"
```

Secrets are managed in 1Password and surfaced via the secrets submodule. Never commit secret values directly to this repository.

## Logging Configuration

| Property | Value |
|----------|-------|
| Format | JSON |
| Stream | File |
| Log level (staging) | `debug` (set permanently via `PACT_BROKER_LOG_LEVEL` as of 2026-04-23) |
| Log level (production) | `info` (default, not explicitly set) |
| SQL log level | `none` (default since v2.99+, not set explicitly) |
| Log directory | `/pact_broker/log` |
| Log filename | `pact_broker.log` |
| Fluentd sourceType | `pact-broker` |
| Kibana index | `us-*:filebeat-pact-broker--*` (double-dash: Fluentd convention) |

Logs are collected from the container filesystem by the cluster's log aggregation agent using the `logConfig` block in the Helm values file.

Debug level is safe at current adoption levels (low event volume, ~100-200 events/day). SQL logging remains silent by default even in debug mode. If the volume grows significantly, consider reverting staging to `info`.

**`PACT_BROKER_HTTP_DEBUG_LOGGING_ENABLED`** (not set): logs full HTTP request/response including `Authorization` headers — PATs and Basic Auth credentials appear in plaintext in Kibana. Enable only temporarily for incident investigation (see `knowledge/yourcompany-context/kibana.md` for procedure).

## Feature Flags

> No evidence found in codebase.
