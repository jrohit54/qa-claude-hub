---
title: Java / Pact JVM 4.x Setup Guide — YourCompany Reference
---

# Java Setup Guide: Pact JVM 4.x

Stack: Java 17+, Maven, Dropwizard or Spring Boot, JUnit 4 (unit tests) + JUnit 5 (Pact tests).

---

## Maven Dependencies

Add to your `pom.xml` `<dependencies>` section:

```xml
<!-- Consumer tests -->
<dependency>
  <groupId>au.com.dius.pact.consumer</groupId>
  <artifactId>junit5</artifactId>
  <version>4.6.17</version>
  <scope>test</scope>
</dependency>

<!-- Provider verification -->
<dependency>
  <groupId>au.com.dius.pact.provider</groupId>
  <artifactId>junit5</artifactId>
  <version>4.6.17</version>
  <scope>test</scope>
</dependency>
```

Check for the latest 4.x patch version at: https://central.sonatype.com/artifact/au.com.dius.pact.consumer/junit5

**Version pinning rule:** Use the same version for all Pact JVM artifacts. Mixing minor versions causes runtime classpath conflicts that are difficult to diagnose.

---

## JUnit 4 + JUnit 5 Coexistence

Most YourCompany Java services (e.g. TPIS) use JUnit 4 with DataProviderRunner for unit tests. Pact JVM 4.x requires JUnit 5. Both can coexist in the same Maven build.

**Maven Surefire 3.x** (recommended) discovers both automatically with no additional configuration, as long as the JUnit Jupiter Engine is on the classpath:

```xml
<plugin>
  <groupId>org.apache.maven.plugins</groupId>
  <artifactId>maven-surefire-plugin</artifactId>
  <version>3.2.5</version>
</plugin>
```

If you're on Surefire 2.x and need JUnit 4 + JUnit 5 side by side, add the vintage engine:

```xml
<dependency>
  <groupId>org.junit.vintage</groupId>
  <artifactId>junit-vintage-engine</artifactId>
  <scope>test</scope>
</dependency>
```

---

## Authentication: Critical Property Names

Pact JVM 4.x changed the auth property names from 3.x. Using the wrong names silently fails — no error, no auth, just missing results in the broker.

| Version | Username property | Password property |
|---------|------------------|------------------|
| Pact JVM 3.x | `pact.broker.username` | `pact.broker.password` |
| Pact JVM **4.x** | `pactbroker.auth.username` | `pactbroker.auth.password` |

**Correct 4.x configuration via `@PactBrokerAuth`:**
```java
@PactBroker(
  url = "http://pact-broker.yourcompany.com",
  authentication = @PactBrokerAuth(
    username = "${PACT_BROKER_USERNAME}",  // reads from env var
    password = "${PACT_BROKER_PASSWORD}"   // reads from env var
  )
)
```

The `${ENV_VAR}` syntax resolves environment variables at runtime. Do not hardcode credentials.

---

## File Layout

For a Maven multi-module project, put Pact tests in the same module as the code they test:

```
{service-module}/
└── src/test/java/{your.package}/pact/
    ├── {ConsumerName}Pact{ProviderName}Test.java   ← consumer test
    └── {ProviderName}PactVerificationTest.java      ← provider verification
```

Generated pact files land in `{service-module}/target/pacts/`. In CI, mount this directory when publishing.

---

## Running Tests

```bash
# Run only pact tests (by naming convention)
mvn test -Dtest='*Pact*' -pl {module-name}

# Run a specific test class
mvn test -Dtest='{ClassName}' -pl {module-name}

# Run provider verification (often in failsafe/integration test phase)
mvn verify -Dtest='{ProviderName}PactVerificationTest' -pl {module-name}
```

---

## Provider Application Setup: Dropwizard

For Dropwizard applications, start the app using `DropwizardAppExtension` (JUnit 5) and point the Pact verifier at its port:

```java
@RegisterExtension
static final DropwizardAppExtension<AppConfiguration> APP =
  new DropwizardAppExtension<>(YourApplication.class, "config/test.yml");

@BeforeEach
void configureTarget(PactVerificationContext context) {
  context.setTarget(new HttpTestTarget("localhost", APP.getLocalPort()));
}
```

If your application registers JAX-RS resources, inject test data in `@State` methods via the application's injector:

```java
@State("a resource with id X exists")
public void resourceExists() {
  YourRepository repo = APP.getApplication().getInjector().getInstance(YourRepository.class);
  repo.insert(/* test data */);
}
```

---

## PACT_URL: Targeted Verification

When triggered by a webhook, the CI passes `PACT_URL` as an input. This lets the provider verify only the new pact instead of all pacts — faster feedback for the consumer.

In the verification test, support PACT_URL via a system property:

```java
@BeforeAll
static void setUp() {
  // ...
  String pactUrl = System.getenv("PACT_URL");
  if (pactUrl != null && !pactUrl.isBlank()) {
    System.setProperty("pactbroker.pacturl", pactUrl);
  }
}
```

This is already in the `ProviderPactVerificationTest.java` template.

---

## Step 5 — Pending pacts and WIP pacts

The scaffolded template already includes `enablePendingPacts = "true"` and `includeWipPactsSince`
on the `@PactBroker` annotation. If you added pact tests to an existing service without using the
scaffold, add both attributes manually.

**Pending pacts** suspend pipeline failures for newly published consumer contracts until the
provider verifies them at least once. Without this, every consumer team onboarding breaks
provider CI the moment they publish their first pact — even though no agreement was violated.

**WIP pacts** include all unverified pacts published after the given date. The provider verifies
them and publishes results (FAIL is acceptable), but the pipeline does not break. This allows
consumer teams to iterate on their contract in parallel without coordinating timing with the
provider team.

**Choosing the date:** use the date your service first registered on the Pact Broker, then leave
it. `includeWipPactsSince` is a static cutoff, not a sliding window: any WIP pact published after
that date is always included in future verification runs. You do not need to update this date as
time passes; new consumer pacts are captured automatically. Only change it if you intentionally
want to exclude a period of abandoned WIP pacts from a specific consumer team.

**Webhook runs bypass pending/WIP logic by design.** When the CI is triggered by a webhook
(i.e. `PACT_URL` is set), the provider verifies only the specific pact at that URL. Pending and
WIP filtering does not apply to those targeted runs — they are intentionally out-of-band.

---

## Common Errors and Fixes

| Error | Cause | Fix |
|-------|-------|-----|
| `No pact files found` | Test didn't run or errored before generating file | Check for test compilation errors; verify class name matches `-Dtest` pattern |
| `Provider: null` in pact file | `@PactTestFor(providerName = ...)` not set | Add `providerName` to the annotation |
| `401 Unauthorized` on broker | Wrong or missing auth properties | Check env vars are set; use `@PactBrokerAuth` not system properties |
| `pact.provider.version is null` | `GIT_COMMIT` not set | Set `export GIT_COMMIT=$(git rev-parse HEAD)` before running locally |
| `No state handler found for state: X` | Provider missing `@State` method | Add `@State("X")` method with exact matching string |
| Provider verification passes locally but fails in CI | Missing required header in consumer test | Consumer must include ALL headers the provider requires (e.g. `Accept-Language`) |
| `IllegalArgumentException: Invalid pact authentication specified` on fork PRs | Secrets not available to fork workflows | Enable "Send secrets and variables to workflows from fork pull requests" in repo settings |

---

## Minimal Local Environment File

Create `.env.local` (gitignored) for local verification runs:

```bash
# .env.local — never commit this file
export PACT_BROKER_USERNAME=$(op read "op://vgqmyqubm2vck2s44uqi5xadny/Pact Broker - Write Auth/username")
export PACT_BROKER_PASSWORD=$(op read "op://vgqmyqubm2vck2s44uqi5xadny/Pact Broker - Write Auth/password")
export GIT_COMMIT=$(git rev-parse HEAD)
export GIT_BRANCH=$(git branch --show-current)
# source .env.local before running verification tests
```
