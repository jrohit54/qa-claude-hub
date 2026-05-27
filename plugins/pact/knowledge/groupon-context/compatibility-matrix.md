# Pact Compatibility Matrix

Review cadence: quarterly. Owner: QA Tribe.
Last reviewed: 2026-Q2.

This file defines the maximum achievable Pact Nirvana step per library version.
Used by /pact:assess, @pact-specialist, and /pact:health-report.

## Ruby — pact gem

| Version range | Max Nirvana step | Blocking constraint |
|---------------|-----------------|---------------------|
| pact >= 2.0 | 8 | None — all steps achievable |
| pact 1.x (< 2.0) | 4 | Steps 5–7 require consumerVersionSelectors and enable_pending, unavailable in 1.x. Upgrade blocked by Ruby < 2.5 (zeitwerk ~> 2.3 dependency). |

**Workarounds for pact 1.x:**
- Step 5 approximation: use `consumer_version_tags ['main', 'staging']`
- Step 6 approximation: use `continue-on-error: true` on verification step
- Step 7: achievable without upgrade (record-deployment is CLI, not library)
- Step 8: NOT achievable — requires pact >= 2.0

## JVM — pact-jvm

| Version range | Max Nirvana step | Blocking constraint |
|---------------|-----------------|---------------------|
| pact-jvm >= 4.3 | 8 | None — all steps achievable |
| pact-jvm 4.0–4.2 | 7 | consumerVersionSelectors available; enable_pending supported. Auth property names changed (see pitfalls.md). |
| pact-jvm 3.x | 4 | consumerVersionSelectors not available; use legacy pactBrokerTags |

## JS/TS — @pact-foundation/pact (Node)

| Version range | Max Nirvana step | Blocking constraint |
|---------------|-----------------|---------------------|
| @pact-foundation/pact >= 10 | 8 | None |
| @pact-foundation/pact 9.x | 6 | enable_pending supported but deployedOrReleased selector may require broker upgrade |
| @pact-foundation/pact < 9 | 4 | Legacy selectors only |

## Go — pact-go

| Version range | Max Nirvana step | Notes |
|---------------|-----------------|-------|
| pact-go >= 1.7 (v1 Pact API) | 7 | consumerVersionSelectors supported; enable_pending available |
| pact-go v2 (pact-go 2.x) | 8 | Full feature parity |

## How to read this file

- **Max Nirvana step**: the highest step achievable given only the library version. Infrastructure, CI, and team discipline may further limit what is achievable.
- **Blocking constraint**: the specific technical reason why higher steps are not achievable.
- Nirvana steps 1–8: see `knowledge/yourcompany-context/nirvana-flow.md` for the full step definitions.
