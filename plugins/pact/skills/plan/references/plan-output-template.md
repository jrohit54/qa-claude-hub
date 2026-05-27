# Plan Output Template

Use this template to produce the contract testing plan in Phase 5.
Fill in all `<placeholders>` with values gathered in Phases 0-4.

---

```markdown
## Contract Testing Plan: <consumer> → <provider>

**Date:** YYYY-MM-DD
**Consumer:** <service> (<team>) — <stack>
**Provider:** <service> (<team>) — <stack>
**Interactions:** <count> (<endpoint list>)
**Existing Nirvana progress:** <steps already done, or "none">

---

### Milestone 1 — Consumer Foundation

| # | Ticket | Owner | Notes |
|---|--------|-------|-------|
| 1 | Write consumer pact tests: <consumer> → <provider> | QA tribe* | See Nirvana step 1 |
| 2 | Publish pacts to broker with branch + SHA: <consumer> | QA tribe* | Pact CLI in CI |
| 3 | Add can-i-deploy (non-blocking) to <consumer> CI | QA tribe* | `continue-on-error: true` initially |

### Milestone 2 — Provider Verification

| # | Ticket | Owner | Notes |
|---|--------|-------|-------|
| 4 | Add provider state handlers for <consumer>: <provider> | QA tribe* | One handler per interaction state |
| 5 | Publish provider verification results in CI: <provider> | QA tribe* | `publishVerificationResults=true` in CI only |
| 6 | Register webhook: <consumer> → <provider> | QA tribe | Requires Pact Broker write access |

### Milestone 3 — Deployment Tracking

| # | Ticket | Owner | Notes |
|---|--------|-------|-------|
| 7 | Wire record-deployment: <consumer> | QA tribe* | Triggered after deploy event |
| 8 | Wire record-deployment: <provider> | QA tribe* | Same pattern |

### Milestone 4 — Full Automation

| # | Ticket | Owner | Notes |
|---|--------|-------|-------|
| 9  | Configure deployedOrReleased selector + pending/WIP: <provider> | QA tribe* | After record-deployment is stable |
| 10 | Promote can-i-deploy to blocking: <consumer> | QA tribe | Requires break-glass procedure (QAT-481) |

---

*QA tribe owns these now. Future state: consumer-side tickets (1-3, 5, 7, 10) transfer to
`<consumer team>`; provider-side tickets (4-5, 8-9) transfer to `<provider team>`.

### Known Risks

<relevant pitfalls from knowledge/yourcompany-context/pitfalls.md for this stack and pair>
```

---

## Multi-pair plans

When planning more than one edge (e.g. new-service → tpis AND new-service → vis), produce
one plan block per edge using the template above, then append a combined summary:

```markdown
## Combined Milestone Summary

Both tracks share the same milestone structure and can run in parallel after M1.

| Milestone | new-service → tpis | new-service → vis | Dependency |
|-----------|-------------------|-------------------|------------|
| M1 Consumer foundation | independent | independent | none |
| M2 Provider verification | independent | independent | M1 of each track |
| M3 Deployment tracking | independent | independent | M2 of each track |
| M4 Gate promotion | **shared gate** | **shared gate** | Both M3s + QAT-481 |

Note: gate promotion (Milestone 4) applies to the consumer (<new-service>) once.
It covers all provider relationships simultaneously — do not create two gate-promotion tickets.
```
