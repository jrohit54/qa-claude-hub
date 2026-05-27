/**
 * Consumer contract tests: {CONSUMER_NAME} → {PROVIDER_NAME}
 *
 * HOW THIS WORKS
 * ─────────────────────────────────────────────────────────────────────────────
 * 1. This test runs against a Pact mock server (not the real {PROVIDER_NAME}).
 * 2. Each interaction defines what the consumer sends and what it expects back.
 * 3. When the test passes, a pact file is written to pacts/.
 * 4. That file is published to the Pact Broker in CI (see .github/workflows/).
 * 5. {PROVIDER_NAME}'s CI fetches the pact, replays each interaction against
 *    the real service, and publishes the verification result.
 * 6. If the provider changes its API in a breaking way, their CI fails —
 *    before any deployment. That is the contract testing safety net.
 *
 * RULES FOR WRITING GOOD CONSUMER TESTS
 * ─────────────────────────────────────────────────────────────────────────────
 * ✅ Use type matchers — not exact values.
 *    Exact values make contracts brittle. The contract checks the SHAPE of the
 *    response, not specific data. Available matchers (imported below):
 *
 *      like({ id: 'any-string' })           → any value of the same type (most common)
 *      string('{RESOURCE_ID}')              → any string (explicit alias for like() on strings)
 *      integer(1)                           → any integer
 *      boolean(true)                        → any boolean
 *      eachLike({ id: string() })           → array where each element matches the template
 *      regex('ACTIVE|INACTIVE', 'ACTIVE')   → string matching the regex pattern
 *
 *    Use exact values only for IDs in paths or enum fields where the specific
 *    value is part of the business rule (not just the data).
 *
 * ✅ Include ALL required headers in your interactions.
 *    Missing a required header causes the provider to receive undefined where it
 *    expects a value — often a NullPointerException that is hard to diagnose.
 *    If the provider requires Authorization, Accept-Language, or a custom header,
 *    include it here.
 *
 * ✅ Use provider states to model different scenarios.
 *    A provider state (e.g. "item with id X exists") tells the provider how to
 *    set up its database or mocks before replaying the interaction. The string
 *    must match the stateHandlers key in the provider verification test exactly —
 *    including case and spacing.
 *
 * ✅ One describe/it block per interaction (endpoint + scenario).
 *    Keep each interaction focused: one HTTP call, one expected response. Add
 *    more describe blocks below for 404, 401, validation errors, etc.
 *
 * RUN LOCALLY
 * ─────────────────────────────────────────────────────────────────────────────
 * npx jest {CONSUMER_NAME_SNAKE}.pact.spec
 *
 * After running, inspect the generated pact file to confirm interactions:
 * cat pacts/{CONSUMER_NAME}-{PROVIDER_NAME}.json
 */

import path from 'path';
import { PactV3, MatchersV3, SpecificationVersion } from '@pact-foundation/pact';

// Type matchers — import the ones you need.
// like()      → matches any value of the same type (most common — use for all response fields)
// string()    → matches any string (same as like() for string type, more explicit)
// integer()   → matches any integer
// boolean()   → matches any boolean
// eachLike()  → matches an array where every element matches the given template
// regex()     → matches a string against a regular expression
const { like, string, integer, boolean: bool, eachLike, regex } = MatchersV3;

// ─── Pact configuration ────────────────────────────────────────────────────────

const provider = new PactV3({
  consumer: '{CONSUMER_NAME}',
  provider: '{PROVIDER_NAME}',

  // Pact files are written here after the test runs.
  // The CI workflow uploads this directory to the Pact Broker.
  dir: path.join(__dirname, '../../pacts'),

  // V3 is the current standard. Use V4 only if you need async message contracts.
  spec: SpecificationVersion.SPECIFICATION_VERSION_V3,
});

// ─── Interaction 1: GET /{RESOURCE_PATH}/:id ─────────────────────────────────
//
// Pattern: one describe block per interaction (endpoint + scenario).

describe('{CONSUMER_NAME} → {PROVIDER_NAME} contract', () => {
  describe('GET /{RESOURCE_PATH}/{RESOURCE_ID}', () => {
    it('returns the {RESOURCE_NAME}', () => {
      return provider
        .addInteraction({
          // Provider state: what the provider must set up before replaying this
          // interaction. Must exactly match a stateHandlers key in the provider
          // verification test — including case and spacing.
          states: [{ description: '{RESOURCE_NAME} with id {RESOURCE_ID} exists' }],

          // Description: shown in the Pact Broker UI and verification logs.
          // Must be unique within the same consumer-provider pair.
          uponReceiving: 'a GET request for {RESOURCE_NAME} {RESOURCE_ID}',

          withRequest: {
            method: 'GET',
            path: '/{RESOURCE_PATH}/{RESOURCE_ID}',
            headers: {
              // Include ALL headers your client sends that the provider requires.
              // Missing a header here causes the provider to receive undefined —
              // often a NullPointerException that is difficult to diagnose.
              Accept: 'application/json',
              // Add other required headers here, for example:
              //   Authorization: 'Bearer token',
              //   'Accept-Language': string('en-US'),
            },
          },

          willRespondWith: {
            status: 200,
            headers: {
              'Content-Type': 'application/json',
            },
            body: like({
              // Use matchers for all fields — not exact values.
              // Describe only the fields your business logic actually reads.
              // Over-asserting binds the consumer to provider internals.
              //
              // Examples:
              //   id:        string('{RESOURCE_ID}'),     // any string
              //   count:     integer(1),                  // any integer
              //   active:    bool(true),                  // any boolean
              //   items:     eachLike({ id: string() }),  // array of objects
              //   status:    regex('ACTIVE|INACTIVE', 'ACTIVE'),
              //
              // TODO: replace with the actual fields your code reads from this response.
              id:   string('{RESOURCE_ID}'),
              name: string('example-name'),
              // ... add more fields
            }),
          },
        })
        .executeTest(async (mockServer) => {
          // The mockServer is already started and listening on mockServer.url.
          // Call the same client your production code uses — not a test double.
          // Point it at mockServer.url instead of the real {PROVIDER_NAME} base URL.
          //
          // WHY use the real client?
          //   The point of this test is to verify that YOUR client code produces the
          //   request the provider expects. A test double bypasses that check.
          //
          // Example with fetch:
          //   const response = await fetch(`${mockServer.url}/{RESOURCE_PATH}/{RESOURCE_ID}`, {
          //     headers: { Accept: 'application/json' }
          //   });
          //   const body = await response.json();
          //   expect(response.status).toBe(200);
          //   expect(body.id).toBeDefined();
          //
          // Example with Axios:
          //   const client = new {ProviderClient}(mockServer.url);
          //   const result = await client.get{RESOURCE_NAME_PASCAL}('{RESOURCE_ID}');
          //   expect(result).toBeDefined();
          //   expect(result.id).toBeTruthy();
          //
          // Assert only the fields your business logic uses — not the full response.

          // TODO: replace with your actual client call.
          throw new Error(
            'Implement this test: call your client pointing at mockServer.url and assert the response.'
          );
        });
    });
  });


  // ─── Interaction 2: not found ──────────────────────────────────────────────
  //
  // Add more interactions following the same pattern.
  // Each scenario (happy path, 404, 401, validation error) gets its own describe block.
  //
  // describe('GET /{RESOURCE_PATH}/unknown-id when item does not exist', () => {
  //   it('returns 404', () => {
  //     return provider
  //       .addInteraction({
  //         states: [{ description: '{RESOURCE_NAME} with id unknown-id does not exist' }],
  //         uponReceiving: 'a GET request for a non-existent {RESOURCE_NAME}',
  //         withRequest: {
  //           method: 'GET',
  //           path: '/{RESOURCE_PATH}/unknown-id',
  //           headers: { Accept: 'application/json' },
  //         },
  //         willRespondWith: {
  //           status: 404,
  //         },
  //       })
  //       .executeTest(async (mockServer) => {
  //         // TODO: assert your client raises an error or returns null
  //         throw new Error('Implement this test');
  //       });
  //   });
  // });
});
