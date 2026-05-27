# frozen_string_literal: true

# Provider verification configuration for {PROVIDER_NAME}.
#
# HOW THIS WORKS
# ─────────────────────────────────────────────────────────────────────────────
# 1. This file configures how {PROVIDER_NAME} fetches pacts from the Pact Broker.
# 2. It starts the real {PROVIDER_NAME} application (your Rack app).
# 3. For each consumer pact, it sets up the required provider state, then
#    replays the interaction against the running app.
# 4. Results are published back to the broker so consumers can run can-i-deploy.
#
# REQUIRED ENVIRONMENT VARIABLES (set in CI, .env.local for local runs)
# ─────────────────────────────────────────────────────────────────────────────
# PACT_BROKER_USERNAME    Write credential — get from 1Password (vault: B2B/Backend QA Squad)
# PACT_BROKER_PASSWORD    Write credential — same vault
# GIT_COMMIT              Full git SHA (set automatically by GitHub Actions: github.sha)
# GIT_BRANCH              Branch name   (set automatically by GitHub Actions: github.ref_name)
# PACT_URL                (optional) Verify a specific pact URL — used by webhooks for targeted runs
#
# TO RUN LOCALLY
# ─────────────────────────────────────────────────────────────────────────────
# export PACT_BROKER_USERNAME=$(op read "op://vgqmyqubm2vck2s44uqi5xadny/Pact Broker - Write Auth/username")
# export PACT_BROKER_PASSWORD=$(op read "op://vgqmyqubm2vck2s44uqi5xadny/Pact Broker - Write Auth/password")
# export GIT_COMMIT=$(git rev-parse HEAD)
# export GIT_BRANCH=$(git branch --show-current)
# bundle exec rake pact:verify
# (or: bundle exec rspec spec/service_consumers/pact_helper.rb)

require 'pact/provider/rspec'

Pact.service_provider '{PROVIDER_NAME}' do

  # Replace {YourRackApp} with the class that boots your Rack-compatible app.
  # For Rails: use MyApp::Application
  # For Sinatra: use MyApp
  # For a plain Rack app: use MyApp
  # TODO: replace {YourRackApp}.new with your actual app class.
  app { {YourRackApp}.new }

  honours_pacts_from_pact_broker do
    pact_broker_base_url(
      'http://pact-broker.groupondev.com',
      {
        username: ENV.fetch('PACT_BROKER_USERNAME'),
        password: ENV.fetch('PACT_BROKER_PASSWORD')
      }
    )

    # Which consumer pacts to verify:
    #   { main_branch: true }        → verify consumer's main branch on every push
    #   { deployed_or_released: true } → verify versions deployed to any environment
    #
    # WHY BOTH MATTER:
    #   main_branch catches new consumer changes early (before they're deployed).
    #   deployed_or_released catches breakages to what's currently live.
    consumer_version_selectors([
      { main_branch: true },
      { deployed_or_released: true }
    ])

    # Pending pacts: new consumer pacts don't fail provider CI until the provider
    # has verified them at least once. Without this: when a consumer publishes their
    # first pact, provider CI fails immediately because there are no verification
    # results yet. With enable_pending, the broker suspends that failure until the
    # provider verifies it once — CI stays green during onboarding.
    # Note: webhook-triggered runs (PACT_URL set) bypass pending/WIP logic by design.
    enable_pending true

    # WIP pacts: include unverified pacts from new consumers published after this date.
    # This is a static cutoff, not a sliding window. Any WIP pact published after this date
    # is always included in future runs. Set it to when your service first registered on the
    # broker and leave it — new consumer pacts are captured automatically without changing it.
    # Only update if you intentionally want to exclude old abandoned consumer integrations.
    # Note: webhook-triggered runs (PACT_URL set) bypass WIP logic by design.
    include_wip_pacts_since '2026-01-01'

    # Publish verification results back to the broker.
    # Consumers need these results to run can-i-deploy.
    # Disable locally to avoid polluting the broker with non-CI results.
    publish_verification_results ENV['CI'] == 'true'

    # Version must be the git SHA — the broker uses this to track deployments.
    # can-i-deploy compares this SHA against versions recorded via record-deployment.
    provider_application_version ENV.fetch('GIT_COMMIT', nil)
    provider_version_branch       ENV.fetch('GIT_BRANCH', nil)

    # Support targeted verification via PACT_URL (used by webhooks for fast feedback).
    # When PACT_URL is set, only that specific pact is verified instead of all pacts.
    pact_urls [ENV['PACT_URL']].compact if ENV['PACT_URL']
  end
end


# ─── Provider States ───────────────────────────────────────────────────────────
#
# For each state string used in consumer pacts, add a provider_state block below.
# The string in provider_state '...' must EXACTLY match the string in the consumer's .given('...').
# Case-sensitive. Trailing spaces matter.
#
# PATTERN:
#   provider_state '{state description}' do
#     set_up   { # insert test data or configure mocks }
#     tear_down { # clean up if needed }
#   end
#
# EXAMPLES:
#
# provider_state '{RESOURCE_NAME} with id {RESOURCE_ID} exists' do
#   set_up do
#     # Create the test data your endpoint needs to return.
#     # Example for ActiveRecord:
#     # {ResourceModel}.create!(id: '{RESOURCE_ID}', name: 'Test {RESOURCE_NAME}')
#   end
#   tear_down do
#     # {ResourceModel}.destroy_all
#   end
# end
#
# provider_state '{RESOURCE_NAME} with id unknown-id does not exist' do
#   set_up do
#     # Ensure the resource does NOT exist (delete if needed).
#     # {ResourceModel}.where(id: 'unknown-id').destroy_all
#   end
# end
#
# NOTE: If a consumer pact references a state you haven't implemented,
# verification fails with: "No provider state found for: <state-name>"
# That's your signal to add the provider_state block above.
