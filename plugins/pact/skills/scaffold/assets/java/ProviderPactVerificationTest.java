package {YOUR_PACKAGE}.pact;

import au.com.dius.pact.provider.junit5.HttpTestTarget;
import au.com.dius.pact.provider.junit5.PactVerificationContext;
import au.com.dius.pact.provider.junit5.PactVerificationInvocationContextProvider;
import au.com.dius.pact.provider.junitsupport.Provider;
import au.com.dius.pact.provider.junitsupport.State;
import au.com.dius.pact.provider.junitsupport.loader.PactBroker;
import au.com.dius.pact.provider.junitsupport.loader.PactBrokerAuth;
import au.com.dius.pact.provider.junitsupport.loader.PactBrokerConsumerVersionSelectors;
import au.com.dius.pact.provider.junitsupport.loader.SelectorBuilder;
import org.junit.jupiter.api.BeforeAll;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.TestTemplate;
import org.junit.jupiter.api.extension.ExtendWith;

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
 * mvn verify -Dtest={PROVIDER_NAME}PactVerificationTest -pl {MODULE}
 *
 * NOTE: when running locally, publishVerificationResults is disabled by default
 * (see setUp() below) to avoid polluting the broker with local results.
 *
 * PROVIDER STATES
 * ─────────────────────────────────────────────────────────────────────────────
 * For each state string used in consumer pacts (e.g. "product with id 123 exists"),
 * add a @State method below. The string must match EXACTLY — case-sensitive.
 *
 * Provider states typically:
 *   - Insert test data via a repository or DAO
 *   - Set up mocks for downstream services
 *   - Reset state in a tearDown block if needed
 */
@Provider("{PROVIDER_NAME}")
@PactBroker(
  url = "http://pact-broker.groupondev.com",
  authentication = @PactBrokerAuth(
    // Auth property names for Pact JVM 4.x. These are different from 3.x.
    // WRONG (silently ignored): pact.broker.username / pact.broker.password
    // CORRECT: read from environment variables via @PactBrokerAuth
    username = "${PACT_BROKER_USERNAME}",
    password = "${PACT_BROKER_PASSWORD}"
  ),
  // PENDING PACTS — provides a safety buffer for newly published consumer pacts.
  // Without this: when a consumer publishes their first pact, provider CI fails immediately
  // because there are no verification results yet. With pending=true, the broker suspends
  // that failure until the provider verifies it once — CI stays green during onboarding.
  enablePendingPacts = "true",
  // WIP PACTS — includes unverified pacts from new consumers published after this date.
  // The provider verifies them and publishes results, but a FAIL does not break the pipeline.
  // This lets consumer teams iterate on their contract without blocking provider CI.
  //
  // Set this to the date your service first registered on the Pact Broker and leave it.
  // This is a static cutoff, not a sliding window: any WIP pact published after this date
  // is always included, regardless of when you run verification. You do NOT need to update
  // this date as time passes; new consumer pacts are captured automatically.
  // Only change it if you intentionally want to stop verifying a specific period of
  // abandoned WIP pacts (a deliberate cleanup decision, not routine maintenance).
  //
  // NOTE: webhook-triggered runs (PACT_URL set) bypass pending/WIP logic by design; this
  // only affects scheduled or PR-triggered verification that fetches all pacts from the broker.
  includeWipPactsSince = "2026-01-01"
)
public class {PROVIDER_NAME}PactVerificationTest {

  @BeforeAll
  static void setUp() {
    // Version MUST be a git SHA — not a build number or timestamp.
    // The broker uses this to track which version is deployed where.
    // can-i-deploy compares this version against deployed versions.
    String gitSha = System.getenv("GIT_COMMIT") != null
      ? System.getenv("GIT_COMMIT")
      : System.getenv("GIT_SHA");

    if (gitSha == null || gitSha.isBlank()) {
      throw new IllegalStateException(
        "GIT_COMMIT environment variable is required for provider verification. " +
        "In CI it is set automatically. Locally: export GIT_COMMIT=$(git rev-parse HEAD)"
      );
    }

    System.setProperty("pact.provider.version", gitSha);
    System.setProperty("pact.provider.branch", System.getenv("GIT_BRANCH"));

    // Only publish results in CI. Local runs should not pollute the broker.
    boolean isCI = "true".equalsIgnoreCase(System.getenv("CI"));
    System.setProperty("pact.verifier.publishResults", String.valueOf(isCI));

    // Support targeted verification via PACT_URL (used by webhooks).
    // When set, only the specific pact at that URL is verified instead of all pacts.
    String pactUrl = System.getenv("PACT_URL");
    if (pactUrl != null && !pactUrl.isBlank()) {
      System.setProperty("pactbroker.pacturl", pactUrl);
    }
  }

  // Which consumer pacts to verify:
  //   mainBranch()        → verify the consumer's main branch on every provider push
  //   deployedOrReleased() → verify versions currently deployed to any environment
  //
  // WHY BOTH MATTER:
  //   mainBranch catches new consumer changes early.
  //   deployedOrReleased catches breakages to what's live in production.
  @PactBrokerConsumerVersionSelectors
  public static SelectorBuilder consumerVersionSelectors() {
    return new SelectorBuilder()
      .mainBranch()
      .deployedOrReleased();
  }

  @BeforeEach
  void configureTarget(PactVerificationContext context) {
    // Point the verifier at the running application.
    //
    // Option A (recommended for integration tests — matches your ApplicationIT pattern):
    //   Use @DropwizardAppExtension (JUnit 5) or @RegisterExtension to start the app,
    //   then set: context.setTarget(new HttpTestTarget("localhost", dropwizardApp.getLocalPort()))
    //
    // Option B (quick local test against a running instance):
    //   context.setTarget(new HttpTestTarget("localhost", 8080));
    //
    // TODO: configure target. Remove this exception once done.
    throw new UnsupportedOperationException(
      "Configure the test target: either start the Dropwizard app via @DropwizardAppExtension " +
      "and set context.setTarget(new HttpTestTarget(...)), or point at a running local instance."
    );
  }

  @TestTemplate
  @ExtendWith(PactVerificationInvocationContextProvider.class)
  void pactVerificationTestTemplate(PactVerificationContext context) {
    context.verifyInteraction();
  }


  // ─── Provider States ───────────────────────────────────────────────────────
  //
  // Add one @State method per state string referenced in consumer pacts.
  // The string in @State("...") must EXACTLY match the string in the consumer's .given("...").
  //
  // Pattern: set up the data your endpoint needs to return the expected response.
  //
  // EXAMPLES:
  //
  // @State("{RESOURCE_NAME} with id {RESOURCE_ID} exists")
  // public void {resourceName}Exists() {
  //   // Insert test data so the endpoint can return a valid response.
  //   // Use your DAO/repository directly — do NOT use @Autowired services here (JUnit 5 lifecycle).
  //   //
  //   // Example:
  //   // jdbi.useHandle(h -> h.execute(
  //   //   "INSERT INTO {table} (id, name) VALUES (?, ?)", "{RESOURCE_ID}", "Test {RESOURCE_NAME}"
  //   // ));
  // }
  //
  // @State("{RESOURCE_NAME} with id unknown-id does not exist")
  // public void {resourceName}DoesNotExist() {
  //   // Nothing to set up — the table should be empty for this state.
  //   // If your test DB has data, clean it here.
  // }
  //
  // NOTE: If a consumer pact references a state you haven't implemented yet,
  // the verification will fail with: "No state handler found for state: <state-name>"
  // That's the signal to add the @State method here.
}
