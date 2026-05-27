package {YOUR_PACKAGE}.pact;

import au.com.dius.pact.consumer.MockServer;
import au.com.dius.pact.consumer.dsl.PactDslJsonBody;
import au.com.dius.pact.consumer.dsl.PactDslWithProvider;
import au.com.dius.pact.consumer.junit5.PactConsumerTestExt;
import au.com.dius.pact.consumer.junit5.PactTestFor;
import au.com.dius.pact.core.model.RequestResponsePact;
import au.com.dius.pact.core.model.annotations.Pact;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.extension.ExtendWith;

import java.util.Map;

import static org.assertj.core.api.Assertions.assertThat;

/**
 * Consumer contract tests: {CONSUMER_NAME} → {PROVIDER_NAME}.
 *
 * HOW THIS WORKS
 * ─────────────────────────────────────────────────────────────────────────────
 * 1. This test runs against a Pact mock server (not the real {PROVIDER_NAME}).
 * 2. When the test passes, a pact file is written to target/pacts/.
 * 3. That file is published to the Pact Broker in CI.
 * 4. {PROVIDER_NAME}'s CI picks up the file and verifies it against the real service.
 * 5. If the provider changes its API in a breaking way, their CI fails — before deployment.
 *
 * RULES FOR WRITING GOOD CONSUMER TESTS
 * ─────────────────────────────────────────────────────────────────────────────
 * ✅ Use TYPE matchers (stringType, integerType) — not exact values.
 *    Reason: exact values make tests brittle. The contract checks the SHAPE, not specific data.
 *    Example:  .stringType("id", "any-string")  ← correct
 *    Avoid:    .equalTo("id", "12345")           ← ties the contract to a specific ID
 *
 * ✅ Include ALL required headers in your interactions.
 *    Missing a required header causes a NullPointerException at the provider — hard to debug.
 *
 * ✅ Use provider states to set up different scenarios (e.g. "item exists", "item not found").
 *    The provider must register a @State handler for each state you use here.
 *
 * ✅ Test one interaction per @Pact method. Keep them focused and named clearly.
 *
 * RUN LOCALLY
 * ─────────────────────────────────────────────────────────────────────────────
 * mvn test -Dtest={CONSUMER_NAME}Pact{PROVIDER_NAME}Test -pl {MODULE}
 *
 * After running, check the generated pact file:
 * cat target/pacts/{CONSUMER_NAME}-{PROVIDER_NAME}.json
 */
@ExtendWith(PactConsumerTestExt.class)
@PactTestFor(providerName = "{PROVIDER_NAME}")
public class {CONSUMER_NAME}Pact{PROVIDER_NAME}Test {

  // ─── Interaction 1: GET /{RESOURCE} ────────────────────────────────────────
  //
  // Write one @Pact method per interaction (per API call you make to the provider).
  // The name here ("createGetResourcePact") is referenced in the @PactTestFor annotation below.

  @Pact(provider = "{PROVIDER_NAME}", consumer = "{CONSUMER_NAME}")
  public RequestResponsePact createGet{RESOURCE_NAME_PASCAL}Pact(PactDslWithProvider builder) {
    return builder
      // Provider state: sets up the scenario on the provider side.
      // The provider registers a @State handler with this exact string.
      .given("{RESOURCE_NAME} with id {RESOURCE_ID} exists")

      // Interaction description: human-readable name shown in the Pact Broker UI.
      .uponReceiving("a GET request for {RESOURCE_NAME} {RESOURCE_ID}")
        .path("/{RESOURCE_PATH}/{RESOURCE_ID}")
        .method("GET")
        // Add required headers. IMPORTANT: missing headers cause provider NPE.
        // .headers(Map.of("Accept", "application/json"))

      .willRespondWith()
        .status(200)
        .headers(Map.of("Content-Type", "application/json"))
        .body(new PactDslJsonBody()
          // Use type matchers, not exact values.
          // Common matchers:
          //   .stringType("fieldName", "example-value")
          //   .integerType("count", 1)
          //   .booleanType("active", true)
          //   .numberType("price", 9.99)
          //   .datetime("createdAt", "yyyy-MM-dd'T'HH:mm:ssZ", new Date())
          //   .stringMatcher("status", "ACTIVE|INACTIVE", "ACTIVE")
          //
          // TODO: add the fields your code actually reads from the response.
          .stringType("id", "{RESOURCE_ID}")
          .stringType("name", "example-name")
          // ... add more fields
        )
      .toPact();
  }

  @Test
  @PactTestFor(pactMethod = "createGet{RESOURCE_NAME_PASCAL}Pact")
  void shouldGet{RESOURCE_NAME_PASCAL}(MockServer mockServer) {
    // The mockServer is already started and listening on mockServer.getUrl().
    // Point your HTTP client or service at that URL instead of the real {PROVIDER_NAME}.
    //
    // Example with a Retrofit-based client:
    //   {ProviderClient} client = new {ProviderClient}(mockServer.getUrl());
    //   {ResponseType} result = client.get{RESOURCE_NAME_PASCAL}("{RESOURCE_ID}");
    //
    //   assertThat(result).isNotNull();
    //   assertThat(result.getId()).isNotEmpty();
    //   // Assert only fields your business logic uses — not the full response.

    // TODO: replace with your actual client call.
    throw new UnsupportedOperationException(
      "Implement this test: instantiate your client pointing at mockServer.getUrl() and assert the response."
    );
  }


  // ─── Add more interactions below ───────────────────────────────────────────
  //
  // Pattern: one @Pact method + one @Test per interaction.
  //
  // @Pact(provider = "{PROVIDER_NAME}", consumer = "{CONSUMER_NAME}")
  // public RequestResponsePact createNotFoundPact(PactDslWithProvider builder) {
  //   return builder
  //     .given("{RESOURCE_NAME} with id unknown-id does not exist")
  //     .uponReceiving("a GET request for a non-existent {RESOURCE_NAME}")
  //       .path("/{RESOURCE_PATH}/unknown-id")
  //       .method("GET")
  //     .willRespondWith()
  //       .status(404)
  //     .toPact();
  // }
  //
  // @Test
  // @PactTestFor(pactMethod = "createNotFoundPact")
  // void shouldReturn404ForMissing{RESOURCE_NAME_PASCAL}(MockServer mockServer) {
  //   // TODO: implement
  // }
}
