---
name: android-selector-fixer
description: Use when E2E test files have iOS-only selectors that need Android equivalents. Triggers on iosSelector() calls without browser.isIOS/browser.isAndroid guards, or when user says "fix selectors", "add Android selectors", "make tests cross-platform". Works with WDIO/Appium tests in apps/test/mobile-expo-e2e/.
---

# Android Selector Fixer

## Overview

Automates fixing iOS-only E2E selectors by adding Android equivalents. Works one selector at a time: identify iOS-only selector, capture Android XML via temp test, analyze element attributes, apply platform-branched fix.

## When to Use

- Test files have `iosSelector()` calls without `browser.isIOS` / `browser.isAndroid` guards
- User asks to make E2E tests work on Android
- User asks to fix/add Android selectors
- **NOT for:** Detox tests (those use `by.id`/`by.label`), only for WDIO/Appium tests

## Codebase Context

**Test location:** `apps/test/mobile-expo-e2e/test/e2e/`
**Helpers:** `apps/test/mobile-expo-e2e/test/e2e/helpers/`
**Run command:** `bun run e2e-android -- --spec test/e2e/<file>`

### Selector Helpers (from `helpers/common.ts`)

```typescript
accessibilityIDSelector(id)    // ~id — matches content-desc
androidSelector(sel)           // android=new UiSelector().sel
iosSelector(pred)              // -ios predicate string:pred
```

### Platform Branching Conventions

```typescript
// Pattern 1: Ternary
const locator = browser.isIOS
  ? iosSelector('value == "Email"')
  : androidSelector('text("Email")');

// Pattern 2: If block
if (browser.isAndroid) {
  await fillInput(androidSelector('text("Email")'), email);
} else {
  await fillInput(iosSelector('value == "Email"'), email);
}
```

## Workflow

### Entry Point 1: Analyze Codebase

Scan all test files and helpers for `iosSelector()` calls without platform guards. Output a prioritized list grouped by file.

```bash
# Find iOS-only selectors
grep -rn "iosSelector" apps/test/mobile-expo-e2e/test/e2e/ | grep -v "browser.isIOS" | grep -v "browser.isAndroid"
```

### Entry Point 2: Fix Selectors in a Specific File

User specifies a file. Scan it and its imported helpers for iOS-only selectors.

### Fix Cycle (per `it()` block)

```dot
digraph fix_cycle {
  rankdir=TB;
  "Identify iOS-only selectors in it() block" -> "Create temp test with getPageSource()";
  "Create temp test with getPageSource()" -> "User runs test on Android";
  "User runs test on Android" -> "Read XML from WDIO logs";
  "Read XML from WDIO logs" -> "Find target element attributes";
  "Find target element attributes" -> "Check existing patterns in codebase";
  "Check existing patterns in codebase" -> "Propose Android selector + platform branch";
  "Propose Android selector + platform branch" -> "User approves";
  "User approves" -> "Apply fix to real file";
  "Apply fix to real file" -> "Move to next selector or next it() block";
}
```

**Step 1 — Identify:** List iOS-only selectors in the target `it()` block.

**Step 2 — Create temp test:** Create `__temp-capture.e2e.ts` with:
- Full `describe` setup (`before`/`beforeEach` from original file)
- Only the target `it()` block
- `getPageSource()` injected before the first iOS-only selector, guarded by `if (browser.isAndroid)`

```typescript
// Inject before the iOS-only selector line:
if (browser.isAndroid) {
  const xml = await browser.getPageSource();
  console.log('=== PAGE SOURCE ===');
  console.log(xml);
  console.log('=== END PAGE SOURCE ===');
}
```

**Step 3 — User runs test:**
```bash
bun run e2e-android -- --spec test/e2e/__temp-capture.e2e.ts
```

**Step 4 — Analyze XML:** Read WDIO logs, find the target element by matching text, content-desc, or resource-id to what the iOS selector targets.

**Step 5 — Reference patterns:** Check existing platform-branched selectors in the codebase (`checkoutScreen()`, `commonSelectors()`, `dealDetailsScreen()`) to match conventions.

**Step 6 — Propose fix:** Present the Android selector and platform-branched code. Wait for user approval.

**Step 7 — Apply fix:** Write to the real helper/test file. Update temp file to target next selector.

**Step 8 — Repeat** steps 3-7 for remaining selectors. When done with the `it()` block, delete temp file and move to next block.

## Selector Analysis Strategy

When reading captured XML, choose Android selector by available attributes:

| Attribute | Android Selector | When to Use |
|-----------|-----------------|-------------|
| `content-desc` | `accessibilityIDSelector('value')` | Preferred — matches iOS accessibility pattern |
| `text` | `androidSelector('text("value")')` | When content-desc is missing |
| `resource-id` | `androidSelector('resourceId("value")')` | For native Android elements |
| Combination | Chain UiAutomator methods | When single attribute isn't unique |

### Gotchas

- `content-desc` may match multiple elements — check uniqueness
- `text()` matches placeholder text too — breaks after focus clears placeholder
- `resourceId("clarityMaskedElement")` appears on multiple inputs — use `.enabled(true)` or `.instance(N)` to disambiguate
- Native Android dialogs use `android:id/button1`, `android:id/button2`
- `UiScrollable` caching can go stale after navigation — `waitForDisplayed` on a stable element first

## Cleanup

After all selectors in a file are fixed:
1. Delete `__temp-capture.e2e.ts`
2. Run the full test file on Android to verify: `bun run e2e-android -- --spec test/e2e/<file>`
