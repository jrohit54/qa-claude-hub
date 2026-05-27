---
service: "pact-broker"
title: "Flow: Kubernetes Deployment"
generated: "2026-04-16"
type: flow
trigger: "Git push to main branch (staging automatic); manual Deploybot approval (production)"
---

# Flow: Kubernetes Deployment

## Overview

A code or configuration change is merged to the main branch, triggering a Jenkins pipeline that builds a Docker image and deploys it to the target Kubernetes environment via Deploybot and Krane.

## Trigger

- Staging: automatic on git push to main.
- Production: manual approval in the Deploybot UI after staging deployment succeeds.

## Steps

| Step | Actor | Action | Details |
|------|-------|--------|---------|
| 1 | Developer | Push to main | Merges a PR into the main branch of `QA/pact-broker`. |
| 2 | Jenkins | Trigger pipeline | `java-pipeline-dsl@latest-2` shared library runs `dockerBuildPipeline`. |
| 3 | Jenkins | Build Docker image | Builds from `Dockerfile` (based on `alpine:latest` as a thin wrapper; the actual pact-broker image is referenced in `appVersion`). Pushes to `docker-conveyor.yourcompanydev.com/pact-foundation/pact-broker:<tag>`. |
| 4 | Jenkins | Signal Deploybot | Notifies Deploybot that a new image is ready for `staging-us-central1`. |
| 5 | Deploybot | Start deployment | Sends Slack notification (`start` event). Spins up the deploy runner container (`deploy_kubernetes:v2.8.5-3.13.2-3.0.1-1.29.0`). |
| 6 | Deploybot runner | Checkout repo | Clones the repository including the secrets submodule. |
| 7 | Deploybot runner | Run deploy.sh | Executes `bash ./.meta/deployment/cloud/scripts/deploy.sh staging-us-central1 staging pact-broker-staging`. |
| 8 | deploy.sh | Render manifests | `helm3 template cmf-generic-api` merges secrets and component values files, producing Kubernetes YAML. |
| 9 | deploy.sh | Apply manifests | `krane deploy pact-broker-staging pact-broker-gcp-staging-us-central1 --global-timeout=300s` applies and monitors resources. |
| 10 | Kubernetes | Roll out pods | Replaces running pods with the new image. Respects `maxUnavailable: 20%` from the pod disruption budget. |
| 11 | Kubernetes | Run probes | Readiness probe (`/diagnostic/status/heartbeat`, 20s delay, 5s period) gates traffic. Liveness probe (30s delay, 15s period) monitors health. |
| 12 | Deploybot | Complete notification | Sends Slack notification (`complete` event) once Krane reports success. |
| 13 | QA Engineer | Approve production | Triggers production deployment manually in Deploybot UI. Steps 5-12 repeat with `production-us-central1` context. |

## Rollback

See [runbook.md](../runbook.md#rollback) for rollback steps.

## Deployment Timeout

Krane waits up to 300 seconds (`--global-timeout=300s`) for all resources to become healthy. If pods do not reach the ready state within this window, Krane reports failure and Deploybot marks the deployment as failed.

## Notifications

Deploybot sends Slack notifications for `start`, `complete`, and `override` events to the configured channel.

## Secrets Handling

The secrets submodule (`QA/pact-broker-secrets`) must be initialized and up to date on the deploy runner. The deploy script references `.meta/deployment/cloud/secrets/cloud/<env>.yml` as the first Helm values file, which injects database and auth credentials into the rendered manifests.
