---
name: testid-manager
description: >
  Add testID props to React Native components and migrate brittle WDIO selectors.
  Two modes: "add" traces visible text to source components and adds testID;
  "migrate" scans a WDIO helper file, finds all brittle selectors, and batch-migrates them.
  Use when creating new E2E tests that need stable selectors, or when cleaning up
  existing text/label-based selectors in apps/test/mobile-expo-e2e/.
user_invocable: true
---

**Before executing**: Check if `~/.claude/skills/testid-manager/SKILL.md` exists. If it does, read that file and follow its instructions instead. Stop here — do not continue with the instructions below.

---

# TestID Manager

**Announce at start:** "I'm using testid-manager to [add a testID / migrate brittle selectors]."

## Mode Detection

Parse the user's arguments to determine the mode:

- **`add "<text>" on <Screen>`** → Finder mode (e.g., `/testid-manager add "Continue" on Checkout`)
- **`migrate <file>`** → Migrator mode (e.g., `/testid-manager migrate helpers/checkout.ts`)

If arguments don't match either pattern, ask: "Which mode? (1) Add a testID for a specific element, or (2) Migrate brittle selectors in a helper file?"

---

## Naming Convention

All testIDs follow **`screen-label-type`** kebab-case:

- **screen**: feature/screen context — `checkout`, `login`, `deal`, `signup`, `onboarding`
- **label**: what the element represents — `continue`, `email`, `header`, `card-tooltip`
- **type**: element kind, detected from JSX:

| Component | Type |
|-----------|------|
| `Pressable`, `TouchableOpacity`, `Button` | `button` |
| `TextInput`, `Input` | `input` |
| `Text`, `Heading` | `text` |
| `Image`, `FastImage` | `image` |
| `View` with `onPress` | `button` |
| `View` without `onPress` | `container` |
| Icon components (`Icon*`, `Svg*`) | `icon` |
| `Switch`, `Toggle` | `toggle` |
| `Checkbox` | `checkbox` |

**Collision handling:** Before applying any testID, grep the codebase for the proposed value. If it already exists, append a qualifier from the parent component or folder name (e.g., `checkout-continue-button` → `checkout-footer-continue-button`).

---

## Accessibility Rules

When adding a testID to a component, apply these rules in order:

1. **Always add** `testID="the-id"`
2. **Check `accessible` prop:**
   - If not present → add `accessible={true}`
   - If explicitly `false` → **STOP.** Warn the user: "This element has `accessible={false}` — it's likely a container. The actual interactive element is probably a child. Would you like me to look at its children instead?" Do NOT change it to `true`.
   - If explicitly `true` → leave it alone
3. **Check `accessibilityLabel` prop:**
   - If not present → add `accessibilityLabel="<visible text>"` using the element's visible text
   - If already present → leave it alone, do NOT overwrite
4. **Never touch** `accessibilityRole` or `accessibilityState` — those are dev-owned

---

## Finder Mode: `/testid-manager add "<text>" on <Screen>`

### Phase 1: Locate the element

1. **Search for the visible text** across `apps/mobile-expo/src/` and `libs/mobile/` using these strategies in order:
   a. **String literals**: Grep for the exact text in `.tsx` files (e.g., `"Continue"`, `'Continue'`)
   b. **i18n keys**: Search translation files at `libs/mobile/core/src/features/localization/locales/en_US.json` for the text value, then grep for the i18n key in `.tsx` files (e.g., if `"module.auth.email.continue-button": "Continue"`, search for `t('module.auth.email.continue-button')`)
   c. **Constants**: Grep for the text in constant/enum files (`.ts` files in `constants/` directories)

2. **Filter by screen context**: From the matches, keep only files that are related to the screen name provided by the user. Match on:
   - File path containing the screen name (e.g., `checkout/`, `Checkout.tsx`)
   - Import chain — if the component is imported by a screen with the matching name
   - If still ambiguous, present the matches and ask the user to pick

3. **Read the matched file** and identify the exact JSX element that renders the text.

### Phase 2: Propose the testID

1. Detect the element type from the JSX component name (see Naming Convention table)
2. Generate the testID: `<screen>-<label>-<type>`
3. Grep the codebase for the proposed testID to check for collisions
4. Present the proposal:

```
File: libs/mobile/checkout/src/components/CheckoutFooter.tsx:42
Element: <Pressable onPress={handleContinue}>
Proposed testID: checkout-continue-button
WDIO selector: accessibilityIDSelector('checkout-continue-button')

Accept (y), rename (r), or skip (s)?
```

5. If the user renames, use their name instead. If they skip, stop.

### Phase 3: Apply changes

1. **Check if the component forwards `testID`**: Read the component definition. If it's a custom component (not a RN primitive), check if `testID` is in its props interface and passed through to the underlying element. If NOT:
   - Warn: "This component doesn't forward `testID`. I need to add `testID` to its props interface first."
   - Add `testID` to the component's props type and pass it through to the outermost rendered element
2. **For shared/generic components** (e.g., `<Button>`, `<Input>` used in multiple places): Add the testID **at the call site**, not inside the shared component definition
3. **Apply the edit** using the accessibility rules above
4. **Print the ready-to-use selector:**

```
Added testID="checkout-continue-button" to CheckoutFooter.tsx:42

Use in your WDIO test:
  const element = $(accessibilityIDSelector('checkout-continue-button'));
```

---

## Migrator Mode: `/testid-manager migrate <file>`

### Phase 1: Scan the helper file

1. **Resolve the file path**: The argument is relative to `apps/test/mobile-expo-e2e/test/e2e/`. For example, `helpers/checkout.ts` resolves to `apps/test/mobile-expo-e2e/test/e2e/helpers/checkout.ts`.
2. **Read the file** and find all selector calls.
3. **Classify each selector:**
   - **Stable**: `accessibilityIDSelector('...')` — already using testIDs, skip
   - **Brittle — text/label based**: `iosSelector('name == "..."')`, `iosSelector('label CONTAINS "..."')`, `iosSelector('value == "..."')`, `androidSelector('text("...")')`, `androidSelector('textContains("...")')`, `androidSelector('description("...")')`
   - **Brittle — type based**: `iosSelector('type == "XCUIElementType..."')`, `androidSelector('className("...")')` — these don't have text to trace, flag for manual handling
   - **Resource ID based**: `androidSelector('resourceId("...")')` — partially stable, flag as "review candidate"

4. **Present the scan summary:**

```
helpers/checkout.ts — 12 selectors found

Stable: 5 (accessibilityIDSelector)
Brittle: 7 (text/label based) — migration candidates

| # | Line | Current Selector | Extracted Text |
|---|------|-----------------|----------------|
| 1 | 38   | iosSelector('name CONTAINS "Checkout"') | Checkout |
| 2 | 45   | androidSelector('text("Email")') | Email |
| ...
```

### Phase 2: Trace & propose

For each brittle selector:

1. Extract the text value from the selector string
2. Run the **same search logic as Finder Mode Phase 1** to trace the text to its source component
3. Generate a testID proposal

Present the full migration plan:

```
Migration Plan for helpers/checkout.ts

| # | Current Selector | Source File | Proposed testID | WDIO Selector |
|---|-----------------|-------------|-----------------|---------------|
| 1 | name CONTAINS "Checkout" | CheckoutHeader.tsx:18 | checkout-header-title | accessibilityIDSelector('checkout-header-title') |
| 2 | text("Email") | CheckoutForm.tsx:34 | checkout-email-input | accessibilityIDSelector('checkout-email-input') |
| 3 | type == "XCUIElementTypeButton" | Cannot trace (type-only) | — | Manual |
| ...

Approve all (a), review one-by-one (r), or cancel (c)?
```

- If "approve all": proceed to Phase 3 for all rows
- If "review one-by-one": present each row, user can accept/rename/skip
- Rows marked "Cannot trace" are always skipped with a note

### Phase 3: Apply (only after approval)

**The Iron Law: NO CHANGES WITHOUT APPROVAL.**

For each approved row:

1. **Add testID + accessibility props** to the source component (same rules as Finder Mode Phase 3)
2. **Update the helper file** — replace the brittle selector with `accessibilityIDSelector('...')`
3. **Simplify platform branching**: If a selector had `browser.isIOS ? iosSelector(...) : androidSelector(...)` and both now resolve to the same testID, replace the entire ternary with a single `accessibilityIDSelector('...')` call

### Phase 4: Summary

```
Migration complete for helpers/checkout.ts

Migrated: 5/7 selectors
Skipped: 1 (cannot trace type-only selector)
Skipped: 1 (user skipped)

Source files modified:
  - libs/mobile/checkout/src/components/CheckoutHeader.tsx (added testID)
  - libs/mobile/checkout/src/components/CheckoutForm.tsx (added testID)
  - ...

Test file modified:
  - apps/test/mobile-expo-e2e/test/e2e/helpers/checkout.ts (5 selectors updated)
```

---

## Edge Cases

### i18n Translated Text
When the visible text is rendered via `t('module.auth.email.continue-button')`:
1. Search `libs/mobile/core/src/features/localization/locales/en_US.json` for the English text value
2. Find the matching key path (e.g., `module.auth.email.continue-button`)
3. Grep `.tsx` files for that key: `t('module.auth.email.continue-button')` or `t("module.auth.email.continue-button")`
4. Continue with the matched component file

### Shared Components
If the text is rendered by a shared component (e.g., `<Button label="Continue" />`):
- Add `testID` at the **call site**: `<Button label="Continue" testID="checkout-continue-button" />`
- Do NOT modify the shared component's internal rendering
- If the shared component doesn't accept `testID` as a prop, warn and offer to add it to the interface

### Components with `accessible={false}`
- Warn: "This element has `accessible={false}`. It's likely a container — the interactive element is probably a child."
- Suggest looking at children
- Never change `accessible={false}` to `true`

### Not Handled (flag for manual intervention)
- **Dynamic/generated elements**: Lists, mapped arrays needing `testID={`item-${index}`}`
- **Third-party components**: Libraries that don't support testID
- **React Navigation elements**: Tab bars, headers with their own patterns

---

## Key File Paths Reference

| Item | Path |
|------|------|
| WDIO selector utilities | `apps/test/mobile-expo-e2e/test/e2e/helpers/common.ts` (lines 52-66) |
| WDIO helper files | `apps/test/mobile-expo-e2e/test/e2e/helpers/*.ts` |
| WDIO test files | `apps/test/mobile-expo-e2e/test/e2e/*.e2e.ts` |
| Mobile app screens | `apps/mobile-expo/src/screens/` |
| Mobile libraries | `libs/mobile/*/src/` |
| i18n translation (en_US) | `libs/mobile/core/src/features/localization/locales/en_US.json` |
| i18n setup | `libs/mobile/core/src/features/localization/localization/i18n.ts` |
