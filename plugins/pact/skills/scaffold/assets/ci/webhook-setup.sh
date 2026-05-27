#!/usr/bin/env bash
# Pact Broker webhook setup — Provider side
# ─────────────────────────────────────────────────────────────────────────────
# Registers a webhook that triggers provider contract verification automatically
# whenever a consumer publishes a new or updated pact.
#
# HOW IT WORKS:
#   1. Consumer publishes pact to the broker
#   2. Broker fires this webhook to the GitHub Actions API
#   3. GitHub triggers workflow_dispatch on the provider's contract_tests.yml
#   4. Workflow runs targeted verification using the new PACT_URL
#   5. Broker records the result; consumer can-i-deploy gate resolves
#
# PREREQUISITES:
#   - docker.yourcompany.com/pactfoundation/pact-cli available
#   - PACT_BROKER_USERNAME / PACT_BROKER_PASSWORD set (see /pact:pact for op commands)
#   - A GitHub PAT with 'workflow' scope — ask the QA team; they manage this for providers
#     or check: https://yourcompany.atlassian.net/wiki/spaces/QAT/pages/82289262779
#
# USAGE:
#   1. Replace the placeholders:
#      GITHUB_ORG      — GitHub org, e.g. sox-inscope
#      GITHUB_REPO     — repository name, e.g. third-party-inventory-service
#      PROVIDER_NAME   — canonical name in the Pact Broker, e.g. third-party-inventory-service
#      CONSUMER_NAME   — consumer that triggers this webhook, e.g. api-lazlo-sox
#                        remove the --consumer flag below to trigger for ALL consumers
#      GITHUB_PAT      — a GitHub PAT with 'workflow' scope (ask QA team for the shared one)
#
#   2. Run this script once, after your first deployment to staging.
#
#   3. Verify: open http://pact-broker.yourcompany.com/webhooks
#
# NOTE: The QA team can configure this for you. Use /pact:pact and ask.
# ─────────────────────────────────────────────────────────────────────────────

set -euo pipefail

GITHUB_ORG="${GITHUB_ORG:-{GITHUB_ORG}}"
GITHUB_REPO="${GITHUB_REPO:-{GITHUB_REPO}}"
PROVIDER_NAME="${PROVIDER_NAME:-{PROVIDER_NAME}}"
CONSUMER_NAME="${CONSUMER_NAME:-{CONSUMER_NAME}}"
GITHUB_PAT="${GITHUB_PAT:-{GITHUB_PAT}}"
# Set to your repo's default branch — 'master' or 'main'
MAIN_BRANCH="${MAIN_BRANCH:-master}"

WEBHOOK_URL="https://github.yourcompany.com/api/v3/repos/${GITHUB_ORG}/${GITHUB_REPO}/actions/workflows/contract_tests.yml/dispatches"

# The ${pactbroker.*} variables are Pact Broker template variables; NOT bash variables.
# They are resolved by the broker at webhook fire time, not by bash.
WEBHOOK_BODY=$(cat <<ENDJSON
{
  "ref": "${MAIN_BRANCH}",
  "inputs": {
    "PACT_URL": "\${pactbroker.pactUrl}",
    "PROVIDER_VERSION": "\${pactbroker.providerVersionNumber}"
  }
}
ENDJSON
)

docker run --rm \
  -e PACT_BROKER_BASE_URL="http://pact-broker.yourcompany.com" \
  -e PACT_BROKER_USERNAME \
  -e PACT_BROKER_PASSWORD \
  docker.yourcompany.com/pactfoundation/pact-cli \
  pact-broker create-or-update-webhook \
    "${WEBHOOK_URL}" \
    --header "Accept: application/vnd.github.v3+json" \
    --header "Authorization: Bearer ${GITHUB_PAT}" \
    --request POST \
    --data "${WEBHOOK_BODY}" \
    --description "Trigger provider verification — ${CONSUMER_NAME} → ${PROVIDER_NAME}" \
    --contract-content-changed \
    --provider="${PROVIDER_NAME}" \
    --consumer="${CONSUMER_NAME}"

echo ""
echo "Webhook registered. The broker will now trigger provider verification automatically."
echo "Verify at: http://pact-broker.yourcompany.com/webhooks"
