---
service: "pact-broker"
title: Overview
generated: "2026-04-16"
type: overview
domain: "Quality Assurance"
platform: "GKE / GCP"
team: "QA Tribe"
status: active
tech_stack:
  language: "Ruby"
  language_version: "bundled in upstream image"
  framework: "pact-foundation/pact-broker"
  framework_version: "2.117.1"
  runtime: "Alpine Linux"
  runtime_version: "latest"
  build_tool: "Helm 3 (cmf-generic-api)"
  package_manager: "Helm"
---

# Overview

## Service Identity

| Field | Value |
|-------|-------|
| Name | Pact Broker |
| Repo | git@github.yourcompany.com:QA/pact-broker.git |
| Domain | Quality Assurance |
| Team | QA Tribe |
| Status | Active |
| Platform | GKE (GCP us-central1) |

## Purpose

This repository contains the infrastructure configuration to deploy and manage the [pact-foundation/pact-broker](https://github.com/pact-foundation/pact-broker) service at your company. It does not contain application source code.

The Pact Broker provides:

- Centralized storage for consumer-driven contracts (pacts) across all YourCompany services.
- Version tracking for consumers and providers.
- Verification result recording, allowing providers to confirm compatibility.
- The `can-i-deploy` gate: CI/CD pipelines query this endpoint before promoting a build to ensure no contract regressions exist.
- Outbound webhook delivery to GitHub/GHE on contract and verification events.

## Consumers

| Consumer | Usage |
|----------|-------|
| Service teams (consumer side) | Publish pacts via Pact CLI or SDK after consumer test runs |
| Service teams (provider side) | Publish verification results after provider verification runs |
| CI/CD pipelines | Call `can-i-deploy` as a deployment gate |
| QA engineers | Review contract status, webhook configuration, and broker health |

## Tech Stack

| Component | Value |
|-----------|-------|
| Application image | pact-foundation/pact-broker |
| Image tag | 2.135.0-pactbroker2.117.1 |
| Upstream app version | 2.117.1 |
| Container OS | Alpine Linux (latest) |
| CI | Jenkins (java-pipeline-dsl@latest-2) |
| Deployment orchestrator | Deploybot |
| Helm chart | cmf-generic-api v3.95.1 |
| Kubernetes deployment tool | Krane |
| Helm repository | http://artifactory.yourcompanydev.com/artifactory/helm-generic/ |
| Container registry | docker-conveyor.yourcompanydev.com |

## Repository Type

This is an infrastructure/deployment repository. All application logic lives in the upstream `pact-foundation/pact-broker` image. The repository manages:

- Kubernetes configuration via Helm values files under `.meta/deployment/cloud/components/app/`.
- Deployment scripts under `.meta/deployment/cloud/scripts/`.
- Secrets as a git submodule at `.meta/deployment/cloud/secrets/` (repo: QA/pact-broker-secrets).
- Jenkins pipeline definition (`Jenkinsfile`).
- Deploybot target configuration (`.deploy_bot.yml`).
