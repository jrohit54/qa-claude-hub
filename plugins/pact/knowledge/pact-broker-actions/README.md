# Pact Broker Actions

A collection of reusable GitHub Actions for interacting with the Pact Broker.

## Actions

### `record-deployment`

Records a deployment of a service version to an environment in the Pact Broker. This allows the Pact Broker to track which versions are deployed where, enabling [consumer-driven contract testing](https://docs.pact.io) to gate deployments safely.

#### Inputs

| Input | Required | Default | Description |
|---|---|---|---|
| `pacticipant` | yes | | The name of the application in the Pact Broker |
| `version` | yes | | The version being deployed (git SHA) |
| `environment` | yes | | The target environment |
| `pact_broker_base_url` | no | `http://pact-broker-staging.yourcompanydev.com` | Base URL of the Pact Broker |
| `pact_broker_username` | yes | | Username for the Pact Broker |
| `pact_broker_password` | yes | | Password for the Pact Broker |

#### Usage

```yaml
- uses: QA/pact-broker-actions/record-deployment@main
  with:
    pacticipant: my-service
    version: ${{ github.sha }}
    environment: production-us-central1  # use deploy.config_key from Deploybot payload
    pact_broker_username: ${{ secrets.PACT_BROKER_USERNAME }}
    pact_broker_password: ${{ secrets.PACT_BROKER_PASSWORD }}
```
