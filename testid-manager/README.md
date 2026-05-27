# testid-manager

Add `testID` props to React Native components and migrate brittle WDIO selectors to stable `accessibilityIDSelector()` calls.

## Installation

```bash
/plugin install testid-manager@qa-team
```

## Skills

### `/testid-manager`

Two modes:

**Add mode** — trace visible text to its source component, add `testID`, get a ready-to-use WDIO selector:

```
/testid-manager add "Continue" on Checkout
```

**Migrate mode** — scan a WDIO helper file, find brittle selectors, and batch-migrate them:

```
/testid-manager migrate helpers/checkout.ts
```

## How It Works

```
Add mode:
  You provide visible text + screen name
      |
      v
  Skill searches source components (string literals, i18n keys, constants)
      |
      v
  Proposes testID using screen-label-type convention
      |
      v
  You approve --> adds testID + accessibility props to component
      |
      v
  Prints ready-to-use WDIO selector

Migrate mode:
  You provide a WDIO helper file
      |
      v
  Skill scans and classifies all selectors (stable vs brittle)
      |
      v
  Traces each brittle selector back to source component
      |
      v
  Presents migration plan table
      |
      v
  You approve --> updates source components + test selectors
```

## Naming Convention

TestIDs follow `screen-label-type` kebab-case:

- `checkout-continue-button`
- `login-email-input`
- `deal-header-title`

## What's in the Box

```
testid-manager/
├── .claude-plugin/
│   └── plugin.json
├── README.md
└── skills/
    └── testid-manager/
        └── SKILL.md
```
