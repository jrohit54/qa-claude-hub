# frozen_string_literal: true

# Consumer contract tests: {CONSUMER_NAME} → {PROVIDER_NAME}
#
# HOW THIS WORKS
# ─────────────────────────────────────────────────────────────────────────────
# 1. This spec runs against a Pact mock server (not the real {PROVIDER_NAME}).
# 2. Each interaction defines what the consumer sends and what it expects back.
# 3. When the spec passes, a pact file is written to spec/pacts/.
# 4. That file is published to the Pact Broker in CI (see .github/workflows/).
# 5. {PROVIDER_NAME}'s CI fetches the pact, replays each interaction against
#    the real service, and publishes the verification result.
# 6. If the provider changes its API in a breaking way, their CI fails —
#    before any deployment. That is the contract testing safety net.
#
# RULES FOR WRITING GOOD CONSUMER TESTS
# ─────────────────────────────────────────────────────────────────────────────
# ✅ Use Pact matchers — not exact values.
#    Exact values make contracts brittle. The contract checks the SHAPE of the
#    response, not specific data. Available matchers:
#
#      Pact::SomethingLike.new('any-string')         → any value of the same type
#      Pact::SomethingLike.new(true)                 → any boolean
#      Pact::SomethingLike.new(42)                   → any integer
#      Pact::Term.new(matcher: /ACTIVE|INACTIVE/,
#                     generate: 'ACTIVE')             → regex match
#      [Pact::SomethingLike.new({ id: '...' })]      → array of objects
#
#    Use exact values only for IDs in paths or enum fields where the exact
#    value is part of the business rule (not just the data).
#
# ✅ Include ALL required headers in your interactions.
#    Missing a required header causes the provider to receive nil where it
#    expects a value — often a NullPointerException that is hard to diagnose.
#    If the provider requires Authorization, Content-Type, Accept-Language,
#    or a custom header, include it here.
#
# ✅ Use provider states to model different scenarios.
#    A provider state (e.g. "item with id X exists") tells the provider how
#    to set up its database or mocks before replaying the interaction.
#    The string must match the provider_state block in pact_helper.rb exactly —
#    including case and spacing.
#
# ✅ One describe block per interaction (endpoint + scenario).
#    Keep each interaction focused: one HTTP call, one expected response.
#    Add more describe blocks at the bottom for 404, 401, etc.
#
# RUN LOCALLY
# ─────────────────────────────────────────────────────────────────────────────
# bundle exec rspec spec/pact/{CONSUMER_NAME_SNAKE}_pact_{PROVIDER_NAME_SNAKE}_spec.rb
#
# After running, inspect the generated pact file to confirm interactions:
# cat spec/pacts/{CONSUMER_NAME}-{PROVIDER_NAME}.json

require 'spec_helper'
require 'pact/consumer/rspec'

Pact.service_consumer '{CONSUMER_NAME}' do
  has_pact_with '{PROVIDER_NAME}' do
    mock_service :{PROVIDER_NAME_SYMBOL} do
      # Choose a free port that does not conflict with the application server or
      # other mock services in this spec suite. Recommended range: 4000-4999.
      # Port 1234 is the Pact default — avoid it if your app also uses it.
      # Each provider mock in the same process must use a different port.
      port {MOCK_PORT}
    end
  end
end

RSpec.describe '{CONSUMER_NAME} → {PROVIDER_NAME} contract', pact: true do

  # ─── Client setup ────────────────────────────────────────────────────────────
  #
  # Point your HTTP client at the Pact mock server before each interaction.
  # The mock server URL is available via {PROVIDER_NAME_SYMBOL}.mock_service_base_uri.
  # This is the same client your production code uses — not a test double.
  before do
    # TODO: configure your client to point at the mock server.
    #
    # Example — Faraday-based client with configurable base URL:
    #   {YourClient}.base_url = {PROVIDER_NAME_SYMBOL}.mock_service_base_uri
    #
    # Example — module with a config block:
    #   {YourModule}.configure { |c| c.base_url = {PROVIDER_NAME_SYMBOL}.mock_service_base_uri }
  end

  # ─── Interaction 1: GET /{RESOURCE_PATH}/:id ─────────────────────────────────
  #
  # Pattern: one describe block per interaction (endpoint + scenario).
  # The interaction is registered in before, the assertion is in the it block.

  describe 'GET /{RESOURCE_PATH}/:id' do
    before do
      {PROVIDER_NAME_SYMBOL}
        # Provider state: what the provider must set up before replaying this
        # interaction. Must exactly match a provider_state block in pact_helper.rb.
        .given('{RESOURCE_NAME} with id {RESOURCE_ID} exists')

        # Description: shown in the Pact Broker UI and verification logs.
        # Must be unique within the same consumer-provider pair.
        .upon_receiving('a GET request for {RESOURCE_NAME} {RESOURCE_ID}')

        .with(
          method:  :get,
          path:    '/{RESOURCE_PATH}/{RESOURCE_ID}',
          headers: {
            'Accept' => 'application/json'
            # Add ALL headers your client sends that the provider requires.
            # Example: 'Authorization' => 'Bearer token',
            #          'Accept-Language' => Pact::SomethingLike.new('en-US')
          }
        )
        .will_respond_with(
          status:  200,
          headers: { 'Content-Type' => 'application/json' },
          body:    {
            # Use matchers for all fields — not exact values.
            # The contract captures the shape your code depends on, not the data.
            #
            # Available matchers:
            #   Pact::SomethingLike.new('value')  → any value of same type
            #   Pact::SomethingLike.new(42)        → any integer
            #   Pact::SomethingLike.new(true)      → any boolean
            #   Pact::Term.new(matcher: /pattern/, generate: 'example')  → regex
            #
            # TODO: add only the fields your code actually reads from this response.
            id:   Pact::SomethingLike.new('{RESOURCE_ID}'),
            name: Pact::SomethingLike.new('example-name'),
            # status: Pact::Term.new(matcher: /ACTIVE|INACTIVE/, generate: 'ACTIVE')
          }
        )
    end

    it 'returns the {RESOURCE_NAME}' do
      # TODO: call your actual client method and assert the response.
      # Point the client at the mock server URI configured in before do above.
      #
      # Example for a Faraday-based client:
      #   result = {YourClient}.get_{RESOURCE_NAME_SNAKE}('{RESOURCE_ID}')
      #   expect(result).not_to be_nil
      #   expect(result[:id]).not_to be_empty
      #
      # Assert only the fields your business logic actually uses — not the full
      # response. Over-asserting binds the consumer to provider internals.

      raise NotImplementedError,
        'Implement this test: call your client pointing at the mock server and assert the response.'
    end
  end


  # ─── Interaction 2: not found ─────────────────────────────────────────────────
  #
  # Add more interactions following the same pattern.
  # Each scenario (happy path, 404, 401, validation error) gets its own describe block.
  #
  # describe 'GET /{RESOURCE_PATH}/:id when item does not exist' do
  #   before do
  #     {PROVIDER_NAME_SYMBOL}
  #       .given('{RESOURCE_NAME} with id unknown-id does not exist')
  #       .upon_receiving('a GET request for a non-existent {RESOURCE_NAME}')
  #       .with(method: :get, path: '/{RESOURCE_PATH}/unknown-id',
  #             headers: { 'Accept' => 'application/json' })
  #       .will_respond_with(status: 404)
  #   end
  #
  #   it 'raises a not found error' do
  #     # TODO: assert your client raises the right error or returns nil
  #     raise NotImplementedError, 'Implement this test'
  #   end
  # end

end
