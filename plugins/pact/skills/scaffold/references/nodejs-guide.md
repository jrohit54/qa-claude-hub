---
title: Node.js / TypeScript Pact Setup Guide — YourCompany Reference
---

# Node.js / TypeScript Setup Guide: @pact-foundation/pact

Stack: Node.js 18+, TypeScript, Jest (or Vitest), Express / Fastify / NestJS / serverless.

---

## Package Dependencies

Add to your `package.json`:

```json
{
  "devDependencies": {
    "@pact-foundation/pact": "^13.1.0"
  },
  "scripts": {
    "test:pact:consumer": "jest --testPathPattern=pact.spec --runInBand",
    "test:pact:provider": "jest --testPathPattern=pact.provider.spec --runInBand"
  },
  "jest": {
    "testTimeout": 30000
  }
}
```

Run `npm install` (or `yarn` / `pnpm install`) after adding.

Check for the latest version at: https://www.npmjs.com/package/@pact-foundation/pact

**If using TypeScript with ts-jest:**
```bash
npm install --save-dev ts-jest @types/jest
```
And add to `jest.config` or `package.json`:
```json
"jest": {
  "preset": "ts-jest",
  "testTimeout": 30000
}
```

**Why `--runInBand`?** Pact starts a mock server per test suite. Parallel workers may bind to the same port and fail intermittently. `--runInBand` runs suites sequentially — slower but reliable.

---

## File Layout

```
{service-root}/
├── src/
│   └── pact/
│       ├── {consumer_name}.pact.spec.ts     ← consumer tests (writes to pacts/)
│       └── {provider_name}.pact.provider.spec.ts  ← provider verification
└── pacts/
    └── {Consumer}-{Provider}.json           ← generated (gitignore recommended)
```

Add `pacts/` to `.gitignore` — pact files are generated artefacts. They travel via the Pact Broker.

---

## Running Tests

```bash
# Consumer: generate pact files
npm run test:pact:consumer

# Check generated pact file
cat pacts/{Consumer}-{Provider}.json

# Provider: verify against broker pacts
# (set env vars first — see below)
npm run test:pact:provider
```

---

## Provider Application Setup

The verifier replays each consumer interaction against a **running** application. You must start the app before the test and stop it after.

**Express:**
```typescript
let server: http.Server;

beforeAll(async () => {
  server = app.listen(3000);
});

afterAll(async () => {
  await new Promise<void>((resolve) => server.close(() => resolve()));
});
```

**Fastify:**
```typescript
let fastifyApp: FastifyInstance;

beforeAll(async () => {
  fastifyApp = buildApp();
  await fastifyApp.listen({ port: 3000 });
});

afterAll(async () => {
  await fastifyApp.close();
});
```

**NestJS:**
```typescript
let app: INestApplication;

beforeAll(async () => {
  const moduleRef = await Test.createTestingModule({
    imports: [AppModule],
  }).compile();
  app = moduleRef.createNestApplication();
  await app.listen(3000);
});

afterAll(async () => {
  await app.close();
});
```

The app must be runnable without external services. Use jest mocks or test doubles for downstream calls, and an in-memory store or test database for state handlers.

---

## Provider States

State handlers set up the data your endpoint needs to return the expected response. Each handler is an async function keyed by the exact state string from the consumer test.

```typescript
stateHandlers: {
  'a product with id option-123 exists': async () => {
    // Insert test data — use your repository, ORM, or in-memory store.
    await productRepository.save({
      id: 'option-123',
      name: 'Test Product',
      active: true,
    });
  },
  'no products exist': async () => {
    await productRepository.deleteAll();
  },
}
```

**State handler tips:**
- Reset shared state between interactions if your provider runs statefully.
- Use an in-memory store keyed by test run ID if running provider tests in parallel.
- State handlers run in the same process as the test — they can import your app's repositories directly.

---

## Authentication

The broker is publicly readable. Credentials are required only for publishing pacts and verification results.

**Correct setup (environment variables):**
```typescript
pactBrokerUsername: process.env.PACT_BROKER_USERNAME,
pactBrokerPassword: process.env.PACT_BROKER_PASSWORD,
```

**Never hardcode credentials.** Use `.env.local` locally (gitignored) and GitHub Actions secrets in CI.

---

## Pact File Location

By default, `@pact-foundation/pact` writes pact files to `pacts/` relative to where the test runs (usually the project root). Configure it explicitly:

```typescript
const provider = new PactV3({
  consumer: 'my-service',
  provider: 'their-service',
  dir: path.join(__dirname, '../../pacts'),  // explicit path — never rely on defaults
  spec: SpecificationVersion.SPECIFICATION_VERSION_V3,
});
```

**In CI**, the publish step mounts this directory:
```yaml
- name: Publish pacts
  run: |
    docker run --rm \
      -v "$(pwd)/pacts:/pacts" \
      ...
      pact-broker publish /pacts \
        --consumer-app-version="${{ github.sha }}" \
        --branch="${{ github.ref_name }}"
```

---

## Common Errors and Fixes

| Error | Cause | Fix |
|-------|-------|-----|
| `EADDRINUSE: address already in use` | Two test suites started mock servers on the same port | Use `--runInBand`; or assign unique ports per suite |
| `No pact files found` | Test failed before writing file | Check Jest output for errors before the pact expectation |
| `Provider state ... not found` | Missing `stateHandlers` entry | Add a handler matching the exact state string |
| `401 Unauthorized` on publish | Wrong credentials | Verify `PACT_BROKER_USERNAME` / `PACT_BROKER_PASSWORD` are set |
| `providerVersion is null` | `GIT_COMMIT` not set | `export GIT_COMMIT=$(git rev-parse HEAD)` before running |
| Verification passes locally but fails in CI | App starts without test data seed | Ensure state handlers cover all states the consumer test uses |
| `Cannot find module '@pact-foundation/pact'` | Package not installed | `npm install --save-dev @pact-foundation/pact` |
| `testTimeout exceeded` | Pact mock server startup taking longer than Jest default (5s) | Add `"testTimeout": 30000` to Jest config |

---

## Minimal Local Environment File

Create `.env.local` (gitignored):

```bash
# .env.local — never commit this file
export PACT_BROKER_USERNAME=$(op read "op://vgqmyqubm2vck2s44uqi5xadny/Pact Broker - Write Auth/username")
export PACT_BROKER_PASSWORD=$(op read "op://vgqmyqubm2vck2s44uqi5xadny/Pact Broker - Write Auth/password")
export GIT_COMMIT=$(git rev-parse HEAD)
export GIT_BRANCH=$(git branch --show-current)
# source .env.local before running provider verification
```
