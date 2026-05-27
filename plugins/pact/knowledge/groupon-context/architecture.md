# Contract Testing — Architecture

> Team-shareable: no personal paths or credentials.
> Source: contract-testing coordination hub (last synced 2026-04-11)

---

## Services and Roles

| Service | Alias | Language | Role in Pact | Pact spec version |
|---|---|---|---|---|
| api-lazlo-sox | GAPI | Java 11 (Vert.X) | **Consumer** → VIS, TPIS, orders | V3 (lib 4.5.13) |
| third-party-inventory-service | TPIS | Java 21 (Dropwizard) | **Provider** ← GAPI, BRS | ~V4 (lib 4.0.10 old API) |
| voucher-inventory-service | VIS | Ruby/Rails | **Provider** ← GAPI, BRS | ~V1 default (pact gem 1.9.2) |
| breakage-reduction-service | BRS | Node.js | **Consumer** → VIS, TPIS | V2 (upgrade to V3 pending) |
| orders | orders | Ruby 2.4.6 / Rails 3.2 | **Provider** ← GAPI | pact gem 1.32.0 (max 1.67.5; pact 2.x blocked by Ruby < 2.5) |

**BRS is the reference implementation** for Pact Nirvana: blocking `can-i-deploy` and `record-deployment` are both in place.

**orders is the first Rails 3.2 + pact 1.x provider onboarded.** Its limitations are documented in `pitfalls.md` and `ci.md` (section 5).

---

## Integration Map

```
GAPI (consumer) ──── pacts ───→ TPIS (provider)   5 interactions  ✅ webhook 204 (fixed 2026-04-25, token from 1P "Pact Broker token (sox-inscope)")
GAPI (consumer) ──── pacts ───→ VIS  (provider)  10 interactions  ✅ generic webhook (204)
GAPI (consumer) ──── pacts ───→ orders (provider) pending         ⚠️ webhook created 2026-04-25 (7h_eP6B); 404 until PR #2628 merges
BRS  (consumer) ──── pacts ───→ TPIS (provider)   3 interactions  ✅ webhook 204 (fixed 2026-04-15)
BRS  (consumer) ──── pacts ───→ VIS  (provider)   4 interactions  ✅ webhook 204 (fixed 2026-04-15)
```

> Webhook status validated on 2026-04-15 via `/execute` endpoint. See `webhooks.md` for details and fix instructions.

---

## Repo Layout

The contract-testing coordination hub is a directory with symlinks to each service repo:

| Alias | GHE org/repo |
|---|---|
| GAPI | `sox-inscope/api-lazlo-sox` |
| TPIS | `sox-inscope/tpis` |
| VIS | `sox-inscope/voucher-inventory-service` |
| BRS | `redemption/breakage-reduction-service` |

Commits go to each service's own repo (via fork branches), never to the coordination hub.

---

## Pact Broker

- **URL:** http://pact-broker.yourcompany.com/ *(preferred; `pact-broker-staging.yourcompanydev.com` is an alias that also works — both resolve to the same instance)*
- **HTTP only:** HTTPS not supported; HTTP warnings in CI are informational
- **Credentials:** stored in 1Password at `op://vgqmyqubm2vck2s44uqi5xadny/Pact Broker - Write Auth/`

---

## CI Pattern: record-deployment

```
Deploybot webhook (on deploy event)
  └─ custom webhook → GHA workflow_dispatch
       └─ QA/pact-broker-actions/record-deployment@main
            └─ POST to Pact Broker API
```

Key parameters:
- **Environment value:** `deploy.config_key` (Deploybot target name, e.g. `staging-us-central1`) — NOT `deploy.kube_cluster`
- **SHA:** resolved via `git rev-parse` from short SHA (requires `fetch-depth: 0` in checkout)

---

## Pact Nirvana Checklist (current state)

> Last updated: 2026-04-24

| Check | GAPI→TPIS | GAPI→VIS | BRS→TPIS | BRS→VIS | GAPI→orders |
|---|---|---|---|---|---|
| Consumer tests written | ✅ | ✅ | ✅ | ✅ | ✅ (PR #2605) |
| Pacts published to broker | ✅ | ✅ | ✅ | ✅ | ⚠️ PR #2605 pending |
| Provider state handlers | ✅ | ✅ (PR #2182) | ✅ | ✅ | ✅ (PR #2628) |
| Provider verification in CI | ✅ non-blocking | ⚠️ PR #2182 pending | ✅ non-blocking | ✅ | ✅ non-blocking (PR #2628, pact 1.x) |
| Webhook triggers provider CI | ✅ 204 (fixed 2026-04-25) | ✅ 204 | ✅ 204 (fixed 2026-04-15) | ✅ 204 (fixed 2026-04-15) | ⚠️ created (7h_eP6B); 404 until #2628 merges |
| `can-i-deploy` blocking | ❌ | ❌ | ❌ | ✅ | ❌ |
| `record-deployment` | ❌ | ❌ | ❌ | ✅ | ❌ |

For current PR status and active work, check the open PRs in each service repo (linked in the Nirvana checklist above).

---

## TPIS: Call Order During Reservation (Dynamic Pricing)

When a reservation request contains a UUID-format `quoteId`, TPIS triggers dynamic pricing.
The downstream HTTP call order is fixed — provider mock queue must match exactly:

1. **Pricing** — `PricingClient.getDynamicPrices()` (HTTP)
2. **CustomFields** — `CustomFieldsService.validateAndAdjustCustomFields()` (HTTP)
3. **Users** — `usersClient.getUserEmailById()` (HTTP, only when `yourcompanyApi=true`)
4. **Partner Reserve** — `partner.adapter().reserve()` (HTTP)

`AvailabilityService.checkAvailability()` is NOT called during reservation flow.
