# Role Detection Guide — Consumer vs Provider

Use this guide when the consumer/provider roles are not explicitly stated by the user.
The question to answer: for a given service pair A and B, which one calls which?

---

## The Core Question

**Consumer**: makes HTTP requests to another service's API.
**Provider**: serves an API that others call.

The consumer writes the Pact test (it defines what it expects from the provider).
The provider verifies the Pact (it proves it can fulfil what the consumer expects).

---

## Detection Methods (in priority order)

### 1. Ask the user directly

If there is any ambiguity, ask:

> "Does `<service A>` call `<service B>`, or does `<service B>` call `<service A>`?"

This is the fastest path. Most engineers know the call direction for their own services.

### 2. Query grpn

```
grpn:query service <service-name>
```

Look for: "depends on", "calls", "upstream dependencies". Services listed as dependencies
are providers. Services that list the current service as a dependency are consumers.

Also try:

```
grpn:query relationships <service-name>
```

This returns explicit upstream/downstream service relationships.

### 3. Read architecture.md

`knowledge/yourcompany-context/architecture.md` contains the current YourCompany integration map:

```
GAPI (consumer) → TPIS (provider)
GAPI (consumer) → VIS  (provider)
BRS  (consumer) → TPIS (provider)
BRS  (consumer) → VIS  (provider)
```

If the service pair is already in this map, roles are already known.

### 4. Read the service code

Look for HTTP client declarations or API call patterns:

**Java (Dropwizard/Spring):**
- Classes named `*Client.java` in the consumer — indicate outbound calls
- `@Path` or `@RestController` annotations in the provider — indicate inbound endpoints
- Retrofit interfaces, OkHttp builders, or RestTemplate usage in a service = that service is a consumer

**Ruby/Rails:**
- `Faraday`, `HTTParty`, `Net::HTTP` client classes = consumer indicators
- `routes.rb`, `*_controller.rb`, Rack middleware = provider indicators

**Node.js:**
- `axios`, `node-fetch`, `got` client setup in `src/clients/` = consumer indicators
- Express routes, Fastify routes, NestJS controllers = provider indicators

### 5. API surface analysis

If neither grpn nor code is accessible:

1. Ask for the OpenAPI/Swagger spec for both services
2. The service that exposes endpoints matching what the other service needs to call is the provider
3. The service making those calls is the consumer

---

## Common Patterns at your company

| Pattern | Likely consumer | Likely provider |
|---------|----------------|----------------|
| Frontend BFF → backend | BFF | backend |
| Orchestrator → domain service | orchestrator | domain |
| Aggregator → inventory/catalog | aggregator | inventory/catalog |
| "Checks availability" in description | the checker | the availability service |
| "Reserves/fulfils" in description | the orchestrator | the inventory service |

---

## Bidirectional Services

Some services call and are called. In this case:

1. Create one integration per direction: A→B and B→A are separate pact integrations
2. A is consumer for the A→B pact; B is provider for the A→B pact
3. B is consumer for the B→A pact; A is provider for the B→A pact
4. Generate separate milestone plans for each direction — they can run in parallel

Bidirectional integrations are uncommon at your company but not impossible. Check architecture.md
first before assuming bidirectionality.

---

## When You Cannot Determine Roles

If none of the above methods produce a clear answer:

1. Generate the plan with roles marked as `[TO CONFIRM]`
2. Note in the plan: "Confirm call direction with the engineering leads of both teams before starting consumer tests"
3. Do not generate consumer test tickets until roles are confirmed — writing consumer tests for the wrong service direction is a significant rework

Annotate the plan:

> ⚠️ **Role confirmation needed:** the call direction between `<A>` and `<B>` was not confirmed.
> Milestone 1 tickets are generated assuming `<A>` is the consumer. Validate this with both teams
> before beginning work.
