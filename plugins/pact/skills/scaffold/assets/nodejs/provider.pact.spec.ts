/**
 * Provider contract verification for {PROVIDER_NAME}.
 *
 * HOW THIS WORKS
 * ─────────────────────────────────────────────────────────────────────────────
 * 1. This test fetches all consumer pacts from the Pact Broker.
 * 2. For each pact, it starts the real {PROVIDER_NAME} application (or a test instance).
 * 3. It replays each consumer interaction against the running service.
 * 4. If the service response matches the contract, the interaction passes.
 * 5. Results are published back to the Pact Broker.
 * 6. Consumers can then run can-i-deploy knowing their contracts are satisfied.
 *
 * REQUIRED ENVIRONMENT VARIABLES (set in CI, .env.local for local runs)
 * ─────────────────────────────────────────────────────────────────────────────
 * PACT_BROKER_USERNAME    Write credential — get from 1Password (vault: B2B/Backend QA Squad)
 * PACT_BROKER_PASSWORD    Write credential — same vault
 * GIT_COMMIT              Full git SHA (set automatically by GitHub Actions: github.sha)
 * GIT_BRANCH              Branch name   (set automatically by GitHub Actions: github.ref_name)
 * PACT_URL                (optional) Verify a specific pact URL — used by webhooks for targeted runs
 *
 * TO RUN LOCALLY
 * ─────────────────────────────────────────────────────────────────────────────
 * # Set credentials (never hardcode — use .env.local or op run)
 * export PACT_BROKER_USERNAME=$(op read "op://vgqmyqubm2vck2s44uqi5xadny/Pact Broker - Write Auth/username")
 * export PACT_BROKER_PASSWORD=$(op read "op://vgqmyqubm2vck2s44uqi5xadny/Pact Broker - Write Auth/password")
 * export GIT_COMMIT=$(git rev-parse HEAD)
 * export GIT_BRANCH=$(git branch --show-current)
 *
 * npx jest {PROVIDER_NAME_SNAKE}.pact.provider.spec
 *
 * NOTE: when running locally, publishVerificationResult is disabled by default
 * (CI env var is not set) to avoid polluting the broker with local results.
 *
 * PROVIDER STATES
 * ─────────────────────────────────────────────────────────────────────────────
 * For each state string used in consumer pacts (e.g. "resource with id X exists"),
 * add an entry to stateHandlers below. The key must match EXACTLY — case-sensitive.
 *
 * State handlers typically:
 *   - Insert test data into a test database or in-memory store
 *   - Configure mocks for downstream services
 *   - Return data that will be passed to the app as startup config
 */

import { Verifier } from '@pact-foundation/pact';

// ─── Environment variable validation ─────────────────────────────────────────
//
// Fail immediately if required env vars are missing rather than passing undefined
// to the Verifier (which silently produces auth failures or missing results).
// Set these in CI automatically; locally use a .env.local file (see TO RUN LOCALLY above).

function requireEnv(name: string): string {
  const value = process.env[name];
  if (!value) {
    throw new Error(
      `${name} is required for provider verification. ` +
      'In CI it is set automatically. Locally: see the TO RUN LOCALLY section at the top of this file.'
    );
  }
  return value;
}

// ─── Provider application setup ───────────────────────────────────────────────
//
// The verifier needs the provider to be running and listening on a port.
// Start your application before the test runs and shut it down after.
//
// For Express/Fastify/Hapi: start the server in beforeAll, stop it in afterAll.
// For serverless handlers: wrap the handler in a lightweight HTTP server (e.g. @hapi/shot).
//
// WHY start the real app (not a mock)?
//   Provider verification is an integration test. Running a mock instead of the real
//   app defeats the purpose — you need the real request pipeline (auth, validation,
//   serialization) to catch contract violations.

// TODO: import and configure your application startup.
// Example:
//   import { startServer } from '../src/server';
//   let server: { port: number; stop: () => Promise<void> };
//   beforeAll(async () => { server = await startServer(); });
//   afterAll(async () => { await server.stop(); });

const PROVIDER_PORT = process.env.PROVIDER_TEST_PORT
  ? parseInt(process.env.PROVIDER_TEST_PORT, 10)
  : 3000; // TODO: set to the port your test server listens on

describe('{PROVIDER_NAME} provider verification', () => {
  it('validates the pacts with consumers', () => {
    return new Verifier({
      // ─── Provider identity ───────────────────────────────────────────────
      provider: '{PROVIDER_NAME}',

      // Where the provider application is running during this test.
      // Must be reachable from the test process.
      providerBaseUrl: `http://localhost:${PROVIDER_PORT}`,

      // ─── Pact Broker connection ──────────────────────────────────────────
      pactBrokerUrl: 'http://pact-broker.yourcompany.com',

      // requireEnv() fails immediately with a clear message if the variable is not set.
      // This prevents silent auth failures where undefined is passed to the broker.
      pactBrokerUsername: requireEnv('PACT_BROKER_USERNAME'),
      pactBrokerPassword: requireEnv('PACT_BROKER_PASSWORD'),

      // ─── Which pacts to verify ───────────────────────────────────────────
      // mainBranch:        verify consumer's main branch on every provider push
      // deployedOrReleased: verify versions currently deployed to any environment
      //
      // WHY BOTH MATTER:
      //   mainBranch catches new consumer changes early (before they're deployed).
      //   deployedOrReleased catches breakages to what's currently live in production.
      consumerVersionSelectors: [
        { mainBranch: true },
        { deployedOrReleased: true },
      ],

      // ─── Pending and WIP pacts ───────────────────────────────────────────
      // enablePending: new consumer pacts don't fail provider CI until the provider
      // has verified them at least once. Without this: when a consumer publishes
      // their first pact, provider CI fails immediately because there are no
      // verification results yet. With pending=true, the broker suspends that
      // failure until the provider verifies it once — CI stays green during onboarding.
      enablePending: true,
      // includeWipPactsSince: static cutoff date, not a sliding window. Any WIP pact
      // published after this date is always included in future runs. Set it to when your
      // service first registered on the broker and leave it; new consumer pacts are
      // captured automatically without changing it. Only update if you intentionally want
      // to exclude old abandoned consumer integrations.
      // Note: webhook-triggered runs (PACT_URL set) bypass pending/WIP logic by design.
      includeWipPactsSince: '2026-01-01',

      // ─── Targeted verification via webhook ──────────────────────────────
      // When the Pact Broker sends a webhook after a consumer publishes a new pact,
      // it passes PACT_URL so only that specific pact is verified (fast feedback loop).
      // When PACT_URL is not set (regular push/PR), all matching pacts are verified.
      ...(process.env.PACT_URL ? { pactUrls: [process.env.PACT_URL] } : {}),

      // ─── Verification results ────────────────────────────────────────────
      // Only publish results in CI. Local runs should not pollute the broker.
      // Consumers need these results to run can-i-deploy before their own deployments.
      publishVerificationResult: process.env.CI === 'true',

      // Version MUST be a git SHA — not a build number or timestamp.
      // The broker uses this to track which version is deployed where.
      // can-i-deploy compares this SHA against versions recorded via record-deployment.
      providerVersion: requireEnv('GIT_COMMIT'),
      providerVersionBranch: process.env.GIT_BRANCH,

      // ─── State handlers ──────────────────────────────────────────────────
      // For each state string in consumer pacts, add a key here.
      // The key must EXACTLY match the string in the consumer's states[] — case-sensitive.
      //
      // If a consumer pact references a state you haven't implemented,
      // verification fails with: "Provider state ... not found"
      // That's your signal to add it here.
      stateHandlers: {

        // Pattern: async function that sets up the state your endpoint needs.
        // Return value is ignored unless you're passing data to the provider app.
        //
        // '{RESOURCE_NAME} with id {RESOURCE_ID} exists': async () => {
        //   // Insert test data so the endpoint can return a valid response.
        //   // Use your DAO, ORM, or a test fixture loader.
        //   //
        //   // Example (TypeORM):
        //   //   await {ResourceRepository}.save({ id: '{RESOURCE_ID}', name: 'Test' });
        //   //
        //   // Example (in-memory store):
        //   //   testStore.set('{RESOURCE_ID}', { id: '{RESOURCE_ID}', name: 'Test' });
        // },
        //
        // '{RESOURCE_NAME} with id unknown-id does not exist': async () => {
        //   // Ensure the resource does NOT exist. Clean up if needed.
        //   //   await {ResourceRepository}.delete({ id: 'unknown-id' });
        // },

        // TODO: add state handlers for all states referenced in consumer pacts.
        // Start with an empty object and add entries as verification reveals missing states.
      },

      // ─── Log output ─────────────────────────────────────────────────────
      // 'DEBUG' is noisy but useful when diagnosing failures.
      // Use 'INFO' in CI after the setup is stable.
      logLevel: 'INFO',
    }).verifyProvider();
  });
});
