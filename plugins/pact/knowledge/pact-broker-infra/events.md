---
service: "pact-broker"
title: Events
generated: "2026-04-16"
type: events
---

# Events

## Outbound Webhooks

The Pact Broker sends HTTP POST webhooks to external systems when specific contract lifecycle events occur.

### Webhook Trigger Events (upstream pact-broker)

| Event | Description |
|-------|-------------|
| Contract published | Fired when a consumer publishes a new pact version. |
| Contract published with content changed | Fired when the pact content differs from the previous version. |
| Provider verification published | Fired when a provider records a verification result. |
| Provider verification succeeded | Subset: fired only on passing verification. |
| Provider verification failed | Subset: fired only on failing verification. |

### Whitelist

Only the following hosts may receive webhooks (enforced by `PACT_BROKER_WEBHOOK_HOST_WHITELIST`):

```
github.yourcompany.com
github.com
```

Webhook creation requests targeting any other host are rejected by the broker.

### Typical Use

Teams configure webhooks via `POST /webhooks` to trigger provider verification pipelines on GitHub/GHE whenever a consumer publishes a changed pact. This keeps the feedback loop between consumer and provider CI short.

## Inbound Deployment Notifications (Historical)

A Deploybot `deploy_complete` webhook previously triggered a `workflow_dispatch` event on this repository's GitHub Actions workflow, which called `pact-broker-actions/record-deployment@main` to record deployments in the Pact Broker for environment-level version tracking.

This integration was removed in commit `c073270` (`chore: remove Deploybot webhook and on_deploy workflow used for QAT-400 testing`). Deployment recording via this mechanism is no longer active.

## Message Queues / Event Streams

> No evidence found in codebase. The Pact Broker does not publish to or consume from Kafka, RabbitMQ, or SQS.
