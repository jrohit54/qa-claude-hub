---
service: "pact-broker"
title: "Flow: Kubernetes Health Monitoring"
generated: "2026-04-16"
type: flow
trigger: "Kubernetes scheduler (continuous, scheduled probes)"
---

# Flow: Kubernetes Health Monitoring

## Overview

Kubernetes continuously monitors the health of Pact Broker pods using readiness and liveness probes. Unhealthy pods are removed from service (readiness) or restarted (liveness).

## Probe Configuration

| Probe | Purpose | Path | Port | Initial Delay | Period | Timeout | Failure Threshold |
|-------|---------|------|------|--------------|--------|---------|-------------------|
| Readiness | Gate traffic to ready pods | `/diagnostic/status/heartbeat` | 9292 | 20s | 5s | 5s | 3 failures |
| Liveness | Restart stuck or crashed pods | `/diagnostic/status/heartbeat` | 9292 | 30s | 15s | 5s | 3 failures |

## Steps

| Step | Actor | Action | Details |
|------|-------|--------|---------|
| 1 | Kubernetes kubelet | Wait for initial delay | After pod start, waits 20s (readiness) or 30s (liveness) before issuing first probe. |
| 2 | Kubernetes kubelet | Send HTTP GET | Issues `GET http://<pod-ip>:9292/diagnostic/status/heartbeat` at the configured interval. |
| 3 | Pact Broker | Respond | Returns HTTP 200 if the application is healthy (database connection established, application running). |
| 4 | Kubernetes kubelet | Evaluate response | HTTP 2xx = healthy. Any other status code or connection timeout = failure. |
| 5a | Kubelet (readiness failure) | Remove from Service | Pod is removed from the Kubernetes Service endpoint list. No new traffic is routed to it. |
| 5b | Kubelet (liveness failure after threshold) | Restart pod | Kubelet kills and restarts the container. The pod restarts with the same configuration. |
| 6 | Pod Disruption Budget | Limit disruption | `maxUnavailable: 20%` of 2 replicas = 0 pods (rounded down). In practice, at least 2 pods must remain available during voluntary disruptions (node drains, rolling updates). |

## Failure Scenarios

| Scenario | Behavior |
|----------|----------|
| Database unavailable | Heartbeat endpoint fails. Readiness probe marks pod not ready. After 3 liveness failures (45s window), pod is restarted. If DB remains unavailable, both pods enter CrashLoopBackOff. |
| Application hung (no response) | Probe times out after 5s. After 3 consecutive timeouts, liveness probe restarts the pod. |
| Slow startup | Initial delay of 20-30s prevents false positives during container startup. If startup exceeds this, increase `delaySeconds` in the Helm values file. |

## Alerting

> No evidence found in codebase. No Alertmanager rules or external alerting integrations are configured. Kubernetes pod restarts are observable via cluster-level monitoring tools.
