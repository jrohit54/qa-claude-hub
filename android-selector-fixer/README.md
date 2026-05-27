# Android Selector Fixer

Guided workflow to fix iOS-only WDIO/Appium E2E selectors by capturing Android XML page source and applying platform-branched equivalents. Works one selector at a time: identify, capture, analyze, fix.

> **Not a portable plugin.** This skill only works inside the [`next-pwa-app`](https://github.yourcompany.com/Mobile-Next/next-pwa-app) repository, where the WDIO/Appium tests live at `apps/test/mobile-expo-e2e/test/e2e/`. It is listed here as a showcase for knowledge sharing.

## How It Works

```
Scan test files for iosSelector() without platform guards
    |
    v
For each unguarded selector:
    |
    +-- Create temp test with getPageSource() injected
    |
    +-- User runs test on Android device/emulator
    |
    +-- Read XML from WDIO logs
    |
    +-- Analyze element attributes (content-desc, text, resource-id)
    |
    +-- Propose Android selector + platform branch
    |
    +-- User approves --> apply fix to real file
    |
    v
Delete temp file, run full test to verify
```

## Key Patterns

### Selector Priority

| Attribute | Android Selector | When to Use |
|-----------|-----------------|-------------|
| `content-desc` | `accessibilityIDSelector('value')` | Preferred — matches iOS accessibility pattern |
| `text` | `androidSelector('text("value")')` | When content-desc is missing |
| `resource-id` | `androidSelector('resourceId("value")')` | For native Android elements |
| Combination | Chain UiAutomator methods | When single attribute isn't unique |

### Platform Branching

```typescript
// Ternary
const locator = browser.isIOS
  ? iosSelector('value == "Email"')
  : androidSelector('text("Email")');

// If block
if (browser.isAndroid) {
  await fillInput(androidSelector('text("Email")'), email);
} else {
  await fillInput(iosSelector('value == "Email"'), email);
}
```

## Gotchas Learned

- `content-desc` may match multiple elements -- check uniqueness
- `text()` matches placeholder text -- breaks after focus clears placeholder
- `resourceId("clarityMaskedElement")` appears on multiple inputs -- use `.enabled(true)` or `.instance(N)`
- Native Android dialogs use `android:id/button1`, `android:id/button2`
- `UiScrollable` caching goes stale after navigation -- `waitForDisplayed` on a stable element first
- `browser.swipe` caches ScrollView xpath -- after navigation the ref goes stale

## Installation

The skill is configured in `next-pwa-app` at `~/.claude/skills/android-selector-fixer/SKILL.md`.

## Completed Migrations

| Test File | Status |
|-----------|--------|
| `deeplinkUniversalLink.e2e.ts` | 6/7 pass |
| `login.e2e.ts` | signIn, signOut, scrollUntilVisible, Close buttons fixed |
| `signup.e2e.ts` | Fixed |
| `checkout.e2e.ts` | In progress (7 selectors remaining) |

## What's in the Box

```
android-selector-fixer/
├── README.md
└── skills/
    └── android-selector-fixer/
        └── SKILL.md
```
