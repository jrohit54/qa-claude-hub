# Ticket Acceptance Criteria Examples — Before & After

**Audience**: Engineers, Product Managers, QAs
**Context**: These examples demonstrate how vague Acceptance Criteria can be transformed into specific, testable criteria that reduce ambiguity and catch issues earlier. Aligned with Stage 1 (Backlog Refinement) of the Quality Accountability Model.

---

## Example 1: Feature Ticket

### BEFORE

**ENC-4200: Add category filter to deal search**

**Description**: Users should be able to filter deals by category on the search results page.

**Acceptance Criteria**:
- User can filter deals
- Filter works on mobile and desktop

---

### AFTER

**ENC-4200: Add category filter to deal search results page**

**Description**: Add a multi-select category filter (Things To Do, Coupons, Goods, Travel) to the search results page. Selecting one or more categories should filter the displayed deals without a full page reload. This supports the Q1 search improvements initiative (EPIC-310).

**Acceptance Criteria**:

1. A category filter component is visible on the search results page, positioned below the existing distance filter
2. The filter displays all active deal categories returned by the `/api/v1/categories` endpoint
3. Selecting one category filters results to show only deals in that category; selecting multiple categories shows deals in ANY selected category (OR logic)
4. Deselecting all categories resets to showing all results (same as no filter applied)
5. Filter selections are reflected in the URL query parameters so filtered views are shareable/bookmarkable
6. Applying the filter does not trigger a full page reload (client-side filtering via API call)
7. If the filtered result set is empty, a "No deals found" empty state is displayed with a link to clear filters
8. The filter state persists across pagination within the same search session
9. On mobile (viewport < 768px), the filter is collapsed behind a "Filters" button, consistent with the existing distance filter pattern

**Edge Cases**:
- Category with zero deals in the current search context: category is still displayed but shows a count of (0)
- Slow network: a loading skeleton is shown while the filtered results load
- API error on filter application: existing results remain displayed with an inline error toast

**Test Scope**:
- Unit tests: filter component rendering, selection/deselection logic, URL parameter serialization
- API test: `/api/v1/search` with category filter parameters, including empty results and invalid category IDs
- E2E test: full filter flow on search results page (select, deselect, empty state, pagination)
- Visual regression: Storybook story for the filter component in all states (none selected, one selected, multiple selected, empty results)

---

### What Improved

| Aspect | Before | After |
|--------|--------|-------|
| **Testability** | "User can filter deals" is not objectively verifiable — filter how? Where? Which deals? | Each AC is a concrete pass/fail statement that can be directly tested |
| **Edge cases** | None mentioned — happy path only | Empty results, slow network, and API errors are all addressed |
| **Test scope** | Absent — testing is an afterthought | Specific test levels defined with what to cover at each level, making automation part of the ticket |
| **Ambiguity** | "Works on mobile and desktop" has no specifics | Mobile behavior is defined (breakpoint, collapsed pattern, consistency requirement) |
| **Scope clarity** | Could be interpreted as anything from a simple dropdown to a faceted search engine | Bounded to multi-select with OR logic, specific categories from an API, no page reload |

A developer picking up the BEFORE ticket would need to ask 5-10 clarifying questions or make assumptions. The AFTER ticket is ready for sprint commitment.

---

## Example 2: Bug Fix Ticket

### BEFORE

**ENC-3901: Fix the checkout bug**

**Description**: There's a bug in checkout. Sometimes the price is wrong when users apply a promo code.

**Acceptance Criteria**:
- Promo code works correctly
- No more wrong prices

---

### AFTER

**ENC-3901: Fix incorrect total price when applying percentage-based promo to multi-item cart**

**Description**: When a user applies a percentage-based promo code (e.g., SAVE20 for 20% off) to a cart containing 2+ items, the discount is applied to the pre-tax subtotal but the displayed total still uses the post-tax amount before discount. This results in the user seeing a total that is higher than what they are actually charged, causing confusion and support tickets (~30/week per CS team).

**Reproduction Steps**:
1. Add 2 or more deals to cart (e.g., a Local deal at $45 + a Goods deal at $25)
2. Apply promo code `SAVE20` (20% off, applicable to all deal types)
3. Observe the order summary section

**Expected**: Total = (subtotal - 20% discount) + tax on discounted amount
**Actual**: Total = (subtotal + tax on full amount) - 20% discount (discount applied after tax on full amount)

**Acceptance Criteria**:

1. When a percentage-based promo is applied, the discount is calculated on the pre-tax subtotal, and tax is computed on the discounted subtotal
2. The order summary displays: subtotal, discount amount, discounted subtotal, tax (on discounted subtotal), and final total — in that order
3. The calculation is consistent between the order summary UI and the POST `/checkout/calculate-total` API response
4. Existing behavior for fixed-amount promos ($10 off) is unchanged
5. Existing behavior for single-item carts is unchanged (this was already correct)

**Edge Cases**:
- Promo that exceeds subtotal (e.g., 100% off): total = tax only, discount capped at subtotal
- Cart with items in different tax jurisdictions: discount is distributed proportionally, tax computed per jurisdiction
- Promo applied, then item removed leaving single item: recalculate correctly

**Test Scope**:
- Unit tests: `CartPricingService.calculateTotal()` with percentage promos, multi-item carts, tax edge cases
- API test: POST `/checkout/calculate-total` — verify response matches expected calculation for multi-item + percentage promo
- E2E test: Full checkout flow with multi-item cart + percentage promo, verifying the displayed total matches API response

---

### What Improved

| Aspect | Before | After |
|--------|--------|-------|
| **Reproducibility** | "Sometimes the price is wrong" — when? How? Which promo? | Exact steps, inputs, and the specific mismatch explained |
| **Root cause clarity** | Bug is described as a mystery | The description pinpoints the calculation order issue (discount before vs. after tax) |
| **AC specificity** | "Promo code works correctly" cannot be tested — what does "correctly" mean? | Each AC defines a specific, verifiable calculation behavior |
| **Regression safety** | No mention of what should stay the same | AC #4 and #5 explicitly protect existing behavior (fixed-amount promos, single-item carts) |
| **Test scope** | Absent | Three test levels defined, each covering different aspects of the fix |

The BEFORE ticket would likely result in a fix that passes manual testing on one scenario but misses the tax jurisdiction edge case, leading to another bug report within a sprint.

---

## Example 3: Refactoring Ticket

### BEFORE

**ENC-4050: Refactor the auth module**

**Description**: The auth module is messy and hard to work with. Clean it up.

**Acceptance Criteria**:
- Code is cleaner
- Nothing breaks

---

### AFTER

**ENC-4050: Extract token refresh logic from AuthManager into dedicated TokenRefreshService**

**Description**: `AuthManager` (packages/auth/src/AuthManager.ts) is currently 1,400 lines and handles authentication, session management, token refresh, and OAuth callback processing. This ticket extracts the token refresh logic (~300 lines) into a new `TokenRefreshService` class to improve testability and reduce the blast radius of changes to refresh behavior.

This is part of a planned 3-ticket series:
1. **This ticket**: Extract `TokenRefreshService`
2. ENC-4051: Extract `OAuthCallbackHandler`
3. ENC-4052: Extract `SessionManager`

**Scope**:
- Extract `refreshAccessToken()`, `scheduleRefresh()`, `handleRefreshFailure()`, and related private methods into `TokenRefreshService`
- `AuthManager` delegates to `TokenRefreshService` — public API of `AuthManager` does not change
- No new features, no behavior changes

**What Should NOT Change**:
- `AuthManager` public interface (all existing imports and method calls remain valid)
- Token refresh timing (interval, jitter, retry backoff)
- Error handling behavior on refresh failure (redirect to login after 3 retries)
- Session persistence in localStorage

**Acceptance Criteria**:

1. `TokenRefreshService` exists as a separate class in `packages/auth/src/TokenRefreshService.ts`
2. `AuthManager` constructor creates a `TokenRefreshService` instance and delegates all refresh calls to it
3. All existing auth-related tests pass without modification (zero test changes = zero behavior changes)
4. `TokenRefreshService` has its own unit tests covering: successful refresh, refresh failure with retry, refresh failure after max retries (redirect), concurrent refresh deduplication
5. `AuthManager.ts` line count is reduced by at least 250 lines

**Test Scope**:
- Existing unit tests for `AuthManager` must pass unmodified (this is the primary verification that behavior is preserved)
- New unit tests for `TokenRefreshService` covering the 4 scenarios listed in AC #4
- No E2E changes needed — the public API is unchanged and existing E2E login/session tests cover the integration

---

### What Improved

| Aspect | Before | After |
|--------|--------|-------|
| **Scope definition** | "Refactor the auth module" could mean anything from renaming variables to a full rewrite | Precisely scoped to extracting one responsibility into one new class |
| **Success criteria** | "Code is cleaner" is subjective and untestable | Measurable criteria: specific class extracted, line count reduction, existing tests pass unmodified |
| **Regression safety** | "Nothing breaks" with no way to verify | The "What Should NOT Change" section explicitly lists preserved behaviors, and AC #3 uses existing test stability as the verification mechanism |
| **Proportionality** | No sense of how big or risky this change is | Positioned as ticket 1 of 3 in a series, with estimated scope (~300 lines extracted) |
| **Test approach** | Absent | Existing tests as regression gate + new targeted unit tests. No unnecessary E2E work. |

The BEFORE ticket invites scope creep ("while we're in here, let's also...") and provides no way to verify the refactoring preserved behavior. The AFTER ticket is safe to review because any unintended behavior change will show up as a test failure.
