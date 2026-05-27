---
service: "pact-broker"
title: Deployment
generated: "2026-04-16"
type: deployment
---

# Deployment

## Overview

| Property | Value |
|----------|-------|
| Cloud | GCP |
| Region | us-central1 |
| Cluster | gcp-stable-us-central1 (GKE) |
| CI system | Jenkins |
| Deployment orchestrator | Deploybot |
| Kubernetes deploy tool | Krane |
| Helm chart | cmf-generic-api v3.95.1 |
| Deployment image | docker.yourcompany.com/rapt/deploy_kubernetes:v2.8.5-3.13.2-3.0.1-1.29.0 |

## Environments

| Environment | Kubernetes Context | Namespace | Trigger |
|------------|-------------------|-----------|---------|
| Staging | pact-broker-gcp-staging-us-central1 | pact-broker-staging | Automatic after Jenkins build succeeds |
| Production | pact-broker-gcp-production-us-central1 | (implied: pact-broker) | Manual approval in Deploybot UI |

## CI/CD Pipeline

### Step 1: Jenkins Build

A `git push` to the main branch triggers a Jenkins pipeline defined in `Jenkinsfile`:

```groovy
@Library("java-pipeline-dsl@latest-2") _
dockerBuildPipeline([
    deployTarget: ["staging-us-central1"],
    snakeCaseImageName: false,
    isReleaseBuild: false
])
```

Jenkins builds the Docker image from `Dockerfile` and pushes it to `docker-conveyor.yourcompanydev.com/pact-foundation/pact-broker:<tag>`.

### Step 2: Deploybot Orchestration

Deploybot receives the deploy signal and:

1. Provisions the deploy runner container using the `deploy_kubernetes` image.
2. Checks out the repository including the secrets submodule.
3. Runs `.meta/deployment/cloud/scripts/deploy.sh` with the target environment arguments.
4. Sends Slack notifications for `start`, `complete`, and `override` events.

### Step 3: Helm Render + Krane Deploy

`deploy.sh` renders Kubernetes manifests via `helm3 template` and applies them with `krane deploy`:

```bash
helm3 template cmf-generic-api \
  --repo http://artifactory.yourcompanydev.com/artifactory/helm-generic/ \
  --version '3.95.1' \
  -f .meta/deployment/cloud/secrets/cloud/<env>.yml \
  -f .meta/deployment/cloud/components/app/<env>.yml \
  --set changeCause="${DEPLOYBOT_LOGBOOK_TICKET}" \
  | krane deploy pact-broker-<namespace> <kube-context> \
      --global-timeout=300s --filenames=- --no-prune
```

Krane applies the rendered manifests to the target cluster and waits up to 300 seconds for all resources to become healthy before marking the deploy as complete.

## Deploybot Configuration (`.deploy_bot.yml`)

```yaml
version: 2
targets:
  defaults: &defaults
    deployment_image: "docker.yourcompany.com/rapt/deploy_kubernetes:v2.8.5-3.13.2-3.0.1-1.29.0"
    notify_events: start, complete, override
    datacenter: snc1
    environment_vars:
      - "DEPLOYCAP_BUNDLE_ARGS=--path .bundle"

  staging-us-central1:
    <<: *defaults
    environment: staging
    kubernetes_cluster: gcp-stable-us-central1
    kubernetes_context: pact-broker-gcp-staging-us-central1
    availability_zones:
      - us-central1
    regions:
      - us/canada
    deployment_command: bash ./.meta/deployment/cloud/scripts/deploy.sh staging-us-central1 staging pact-broker-staging
```

## Rollback

Rollback is performed by reverting the relevant commit in the repository and triggering a new deployment through the standard pipeline. There is no separate rollback command.

Steps:

1. Identify the last known-good image tag.
2. Revert the commit that introduced the bad version (or update `appVersion` in the values file).
3. Merge to main.
4. Jenkins builds and Deploybot redeploys automatically to staging; approve production separately in Deploybot.

## Replicas and Availability

Both staging and production run with exactly 2 replicas. HPA is disabled (`minReplicas = maxReplicas = 2`). The pod disruption budget allows at most 20% unavailable pods during voluntary disruptions (e.g., node drain).

## Release Process

This repository does not use a formal release branching strategy. Deployments track the `appVersion` field in the Helm values files. To upgrade the upstream Pact Broker version, update `appVersion` in both `staging-us-central1.yml` and `production-us-central1.yml`, then deploy through the normal pipeline.
