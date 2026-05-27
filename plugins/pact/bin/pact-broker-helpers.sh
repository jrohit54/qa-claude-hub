#!/usr/bin/env bash
# pact-broker-helpers.sh — Encapsulated Pact Broker API query functions
#
# Usage: source this file, then call the functions directly.
#   source pact-broker-helpers.sh
#   broker_list_pacticipants
#   broker_matrix gapi-api-lazlo
#   broker_can_i_deploy breakage-reduction-service abc123def staging-us-central1
#
# Requires: VPN connected, 1Password CLI (op) available.
# All functions read credentials from 1Password on demand — never from env or committed files.

_broker_creds() {
  export PACT_BROKER_USERNAME
  export PACT_BROKER_PASSWORD
  PACT_BROKER_USERNAME=$(op read 'op://vgqmyqubm2vck2s44uqi5xadny/Pact Broker - Write Auth/username' 2>/dev/null)
  PACT_BROKER_PASSWORD=$(op read 'op://vgqmyqubm2vck2s44uqi5xadny/Pact Broker - Write Auth/password' 2>/dev/null)
  if [[ -z "$PACT_BROKER_USERNAME" || -z "$PACT_BROKER_PASSWORD" ]]; then
    echo "ERROR: Could not read Pact Broker credentials from 1Password." >&2
    echo "  Ensure 1Password CLI is unlocked: op signin --account yourcompany.1password.com" >&2
    unset PACT_BROKER_USERNAME PACT_BROKER_PASSWORD
    return 1
  fi
}

_broker_url() {
  echo "${PACT_BROKER_BASE_URL:-http://pact-broker.yourcompany.com}"
}

_broker_cleanup() {
  unset PACT_BROKER_USERNAME PACT_BROKER_PASSWORD
}

# List all pacticipants (services) registered in the broker.
broker_list_pacticipants() {
  _broker_creds || return 1
  local rc
  docker run --rm \
    -e PACT_BROKER_BASE_URL="$(_broker_url)" \
    -e PACT_BROKER_USERNAME \
    -e PACT_BROKER_PASSWORD \
    docker.yourcompany.com/pactfoundation/pact-cli \
    pact-broker list-latest-pact-versions
  rc=$?
  _broker_cleanup
  return $rc
}

# Show the verification matrix for a given pacticipant.
# Usage: broker_matrix <pacticipant-name>
# Output is sorted by tier: passing, failing, pending, unknown.
broker_matrix() {
  local pacticipant="${1:?Usage: broker_matrix <pacticipant-name>}"
  _broker_creds || return 1
  local rc
  docker run --rm \
    -e PACT_BROKER_BASE_URL="$(_broker_url)" \
    -e PACT_BROKER_USERNAME \
    -e PACT_BROKER_PASSWORD \
    docker.yourcompany.com/pactfoundation/pact-cli \
    pact-broker can-i-deploy \
      --pacticipant "$pacticipant" \
      --latest
  rc=$?
  _broker_cleanup
  return $rc
}

# Check whether a service can deploy to a given environment.
# Usage: broker_can_i_deploy <pacticipant> <version> <environment>
# Example: broker_can_i_deploy breakage-reduction-service abc1234 staging-us-central1
broker_can_i_deploy() {
  local pacticipant="${1:?Usage: broker_can_i_deploy <pacticipant> <version> <environment>}"
  local version="${2:?Missing version}"
  local environment="${3:?Missing environment}"
  _broker_creds || return 1
  local rc
  docker run --rm \
    -e PACT_BROKER_BASE_URL="$(_broker_url)" \
    -e PACT_BROKER_USERNAME \
    -e PACT_BROKER_PASSWORD \
    docker.yourcompany.com/pactfoundation/pact-cli \
    pact-broker can-i-deploy \
      --pacticipant "$pacticipant" \
      --version "$version" \
      --to-environment "$environment" \
      --retry-while-unknown 10 \
      --retry-interval 5
  rc=$?
  _broker_cleanup
  return $rc
}

# List all webhooks registered in the broker.
# Optionally filter by provider name.
# Usage: broker_list_webhooks [<provider-name>]
broker_list_webhooks() {
  local provider="${1:-}"
  _broker_creds || return 1
  local cmd=(pact-broker list-webhooks)
  [[ -n "$provider" ]] && cmd+=(--provider "$provider")
  local rc
  docker run --rm \
    -e PACT_BROKER_BASE_URL="$(_broker_url)" \
    -e PACT_BROKER_USERNAME \
    -e PACT_BROKER_PASSWORD \
    docker.yourcompany.com/pactfoundation/pact-cli \
    "${cmd[@]}"
  rc=$?
  _broker_cleanup
  return $rc
}

# List all environments registered in the broker.
broker_list_environments() {
  _broker_creds || return 1
  local rc
  docker run --rm \
    -e PACT_BROKER_BASE_URL="$(_broker_url)" \
    -e PACT_BROKER_USERNAME \
    -e PACT_BROKER_PASSWORD \
    docker.yourcompany.com/pactfoundation/pact-cli \
    pact-broker list-environments
  rc=$?
  _broker_cleanup
  return $rc
}

# Trigger a webhook manually (for testing without a real consumer publish).
# Usage: broker_trigger_webhook <webhook-uuid>
broker_trigger_webhook() {
  local uuid="${1:?Usage: broker_trigger_webhook <webhook-uuid>}"
  _broker_creds || return 1
  local url rc
  url="$(_broker_url)"
  curl -s \
    --config <(printf 'user = "%s:%s"\n' "$PACT_BROKER_USERNAME" "$PACT_BROKER_PASSWORD") \
    -X POST "$url/webhooks/$uuid/execute" \
    -H "Content-Type: application/json" | jq .
  rc=$?
  _broker_cleanup
  return $rc
}
