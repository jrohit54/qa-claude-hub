---
service: "pact-broker"
title: "Flows Index"
generated: "2026-04-16"
type: flows-index
---

# Process Flows

This directory documents the major operational flows for the Pact Broker service.

| Flow | Trigger | Description |
|------|---------|-------------|
| [Contract Publishing](contract-publishing.md) | Consumer CI/CD | Consumer publishes a pact file to the broker after running consumer tests. |
| [Contract Verification](contract-verification.md) | Provider CI/CD | Provider runs tests against the pact and records verification results. |
| [Can-I-Deploy](can-i-deploy.md) | Any CI/CD pipeline | Checks whether a pacticipant version is safe to deploy to a given environment. |
| [Kubernetes Deployment](kubernetes-deployment.md) | Git push → auto staging; manual production | Full deployment pipeline from git push to live Kubernetes workload. |
| [Health Monitoring](health-monitoring.md) | Kubernetes scheduler | Continuous readiness and liveness checks against the running broker pod. |
