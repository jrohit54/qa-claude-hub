# PR Description Examples — What Good Looks Like

**Audience**: Engineers, EMs, QAs
**Context**: These examples are scored 1-5, matching the `pr-standards` skill's PR description quality metric. Use them as a reference when writing your own PR descriptions.

**Scoring rubric**:
- **1** — Missing or empty (no useful information)
- **2** — Auto-generated only (CodeRabbit summary with no human-authored context)
- **3** — Brief but adequate (human explanation + ticket reference, proportional to change size)
- **4** — Clear and structured (what/why, testing approach mentioned, well-organized)
- **5** — Thorough and exemplary (summary, root cause or rationale, test plan, screenshots for UI)

---

## Score 1 — Missing or Empty

**PR title**: `fix`

**PR description**:
```
(empty)
```

**Commentary**: No description, no ticket reference, no explanation of what changed or why. Reviewers must read every line of the diff to understand the purpose. The title itself is a single word that tells you nothing about scope or intent. This is the most common pattern that wastes reviewer time and creates risk when changes need to be reverted later.

---

## Score 2 — Auto-Generated Only

**PR title**: `Update deal card price display logic`

**PR description**:
```
<!-- This is an auto-generated comment by CodeRabbit -->

## Summary by CodeRabbit

- **Bug Fixes**
  - Updated price formatting logic in the deal card component to correctly handle
    currency display for international markets.

- **Refactor**
  - Simplified conditional rendering in PriceDisplay component.

- **Tests**
  - Updated snapshot tests to reflect price display changes.
```

**Commentary**: The CodeRabbit summary describes what changed at the code level, but provides no human context. Why was the price display wrong? Which markets were affected? Was this a production issue or caught in QA? There is no Jira reference, no explanation of the business impact, and no mention of how the fix was validated beyond snapshots. Auto-generated summaries are a useful supplement, not a replacement for engineer-authored context.

---

## Score 3 — Brief but Adequate

**PR title**: `Fix deal search radius filter not applying on mobile [ENC-3847]`

**PR description**:
```
Fixes ENC-3847.

The distance filter component was reading the radius value before the
geolocation callback resolved, so it always fell back to the default 25mi.
Moved the filter application to fire after the location promise settles.

Tested manually on iOS Safari and Android Chrome. Unit test added for the
timing fix.
```

**Commentary**: This is a solid description for a focused bug fix. It identifies the ticket, explains the root cause in one sentence, describes the fix, and mentions how it was tested. It is proportional to the change size — a small, targeted fix does not need a multi-section writeup. This meets the bar for most non-trivial PRs.

---

## Score 4 — Clear and Structured

**PR title**: `Add merchant payout summary endpoint [MERCH-2104]`

**PR description**:
```
## What

New GET /api/v1/merchants/{id}/payout-summary endpoint that returns
aggregated payout data for the merchant dashboard redesign (MERCH-2104).

## Why

The current dashboard makes 4 separate API calls to build the payout view,
causing slow load times (p95 > 3s) and race conditions when data arrives
out of order. This single endpoint aggregates the data server-side.

## Changes

- New PayoutSummaryController with input validation
- PayoutAggregationService that queries the existing payout tables
- Response schema matches the agreed contract in the Merchant Dashboard RFC

## Testing

- Unit tests for PayoutAggregationService (edge cases: no payouts,
  single payout, mixed currencies)
- API tests via Playwright for the endpoint (happy path + 404 + 403)
- No E2E changes — frontend integration is in MERCH-2110

## Notes

- The endpoint is behind the `merchant-payout-v2` feature flag
- Query performance validated against staging data (~50k rows): p99 < 200ms
```

**Commentary**: This PR clearly separates what, why, changes, and testing into scannable sections. The rationale explains the performance problem being solved, not just what code was added. The testing section specifies which test levels were used and why E2E was explicitly excluded (it belongs to a different ticket). The notes section calls out the feature flag and performance validation. A reviewer can understand the full context without reading the diff first.

---

## Score 5 — Thorough and Exemplary

**PR title**: `Fix checkout 500 error when applying expired promo code on Travel deals [ENC-4521]`

**PR description**:
```
## Summary

Fixes a production 500 error that occurs when a user applies an expired
promotional code to a Travel deal during checkout. The error affects
approximately 150 users/day based on the past week of Datadog error logs.

Jira: ENC-4521
Incident: INC-892 (P3, detected via MBNXT NA production monitoring)

## Root Cause

The PromoValidationService checks promo expiry against UTC midnight, but
the Travel checkout flow passes the deal's local timezone (e.g.,
America/Chicago). When the promo is expired in UTC but still valid in the
deal's timezone, the validation throws an unhandled DateTimeException
instead of returning an appropriate error response.

The issue was introduced in PR #8734 (2026-02-18) when timezone handling
was refactored for the multi-currency initiative.

## Fix

- PromoValidationService.validateExpiry() now normalizes both timestamps to
  UTC before comparison
- Added explicit error handling for DateTimeException with a user-facing
  error message ("This promo code has expired")
- No behavioral change for valid promo codes or non-Travel deals

## Test Plan

- [x] Unit tests: PromoValidationService with timezone edge cases
      (UTC+14, UTC-12, DST transition dates)
- [x] API test: POST /checkout/apply-promo with expired promo in
      multiple timezone scenarios
- [x] E2E test: Full checkout flow with expired promo on a Travel deal
      (verifies the user sees the error message, not a 500 page)
- [x] Regression: Ran existing promo and checkout suites — all green
- [x] Manual: Reproduced the original error on staging, confirmed fix

## Screenshots

Error page before fix:
(see attached screenshot — staging, Travel deal checkout with expired promo)

User-facing error after fix:
(see attached screenshot — inline error message on promo input field)

## Rollout

- No feature flag needed — this is a pure bug fix
- Safe to deploy immediately; monitoring alert for INC-892 will
  auto-resolve once the error rate drops
```

**Commentary**: This is the gold standard. The summary quantifies the production impact and links both the Jira ticket and the incident. The root cause section traces the bug to a specific prior PR and explains the exact failure mechanism. The fix section is precise about what changed and what did not. The test plan uses checkboxes across multiple test levels (unit, API, E2E, regression, manual) so reviewers can verify coverage at a glance. Screenshots are referenced for the UI change. The rollout section addresses deployment risk. A reviewer, an EM, or a future engineer investigating a regression can all get what they need from this description alone.
