---
service: "pact-broker"
title: Runbook
generated: "2026-04-16"
type: runbook
---

# Runbook

## Health Check

### Kubernetes Probes

| Probe | Path | Port | Initial Delay | Period | Failure Threshold |
|-------|------|------|--------------|--------|-------------------|
| Readiness | `/diagnostic/status/heartbeat` | 9292 | 20s | 5s | 3 |
| Liveness | `/diagnostic/status/heartbeat` | 9292 | 30s | 15s | 3 |

### Manual Health Check

Run from any host with network access to the broker:

```bash
curl -s http://<broker-host>:9292/diagnostic/status/heartbeat
```

Expected response: HTTP 200 with a JSON body indicating broker status.

### Check Pod Status

```bash
kubectl --context pact-broker-gcp-staging-us-central1 get pods -n pact-broker-staging
kubectl --context pact-broker-gcp-production-us-central1 get pods -n pact-broker
```

## Common Issues

### Pods Not Ready / CrashLoopBackOff

1. Check pod logs:
   ```bash
   kubectl --context <context> logs -n <namespace> <pod-name> --previous
   ```
2. Common causes:
   - PostgreSQL unreachable: verify database host DNS resolution and TCP connectivity on port 5432.
   - Invalid credentials: verify secrets submodule is up to date and the correct values file was applied.
   - Image pull failure: verify the image tag exists in `docker-conveyor.yourcompanydev.com`.

### Database Connection Failures

1. Confirm the database host is reachable from the cluster:
   ```bash
   kubectl --context <context> run debug --rm -it --image=alpine -- sh
   # Inside the pod:
   nc -zv <db-host> 5432
   ```
2. Confirm credentials by checking the secrets submodule is at the correct commit.
3. Check GDS (YourCompany Data Services) status if the host is unresolvable.

### Webhook Delivery Failures

Webhook failures do not affect pact publishing or verification. They are logged in the broker.

1. Review webhook execution history in the Pact Broker UI under `/webhooks`.
2. Confirm the target host is in `PACT_BROKER_WEBHOOK_HOST_WHITELIST`.
3. Verify the GitHub/GHE endpoint is reachable from the cluster.

## Scaling

Replica count is fixed at 2 for both environments. HPA is disabled. To change replica count, update `minReplicas` and `maxReplicas` in the relevant Helm values file and redeploy.

## Rollback

See [deployment.md](deployment.md#rollback) for the full rollback procedure.

Summary: revert the commit that introduced the bad version, merge to main, and let Jenkins/Deploybot redeploy. Approve the production rollback manually in Deploybot.

## Log Access

Logs are written to `/pact_broker/log/pact_broker.log` inside the container in JSON format. The cluster log agent ships them with `sourceType: pact-broker`.

To tail logs directly from the pod:

```bash
kubectl --context <context> exec -n <namespace> <pod-name> -- tail -f /pact_broker/log/pact_broker.log
```

## Deployment Notifications

Deploybot sends Slack notifications for the following events: `start`, `complete`, `override`. Check the team's Slack channel for deployment status updates.

## Metrics and Dashboards

> No evidence found in codebase. No custom Prometheus endpoints or Grafana/Datadog dashboards are configured in this repository.

## Alerting

> No evidence found in codebase. No Alertmanager rules or PagerDuty integrations are configured in this repository beyond Deploybot Slack notifications.

## Upgrading the Upstream Pact Broker Image

1. Find the new image tag from the [pact-foundation/pact-broker Docker Hub](https://hub.docker.com/r/pactfoundation/pact-broker/tags) or the YourCompany mirror.
2. Update `appVersion` in `.meta/deployment/cloud/components/app/staging-us-central1.yml`.
3. Update `appVersion` in `.meta/deployment/cloud/components/app/production-us-central1.yml`.
4. Commit, push, and let the pipeline deploy to staging.
5. Validate staging using the health check and a test pact publish.
6. Approve production deployment in Deploybot.
