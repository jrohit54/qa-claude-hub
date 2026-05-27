# Storybook Component Tests

Creates interactive component tests using Storybook play functions. Tests user workflows only - clicks, typing, toggles, navigation - not internal logic.

## What it does

- Adds play functions to Storybook stories for real user interaction testing
- Uses nested `step()` functions for organized, hierarchical test output (preferred over inline comments)
- Handles async elements with `waitFor` for animations and delayed rendering
- Supports portal-rendered elements (Radix Select, Dropdown, Tooltip) by searching `document.body`
- Requires `component-test` tag at story level (not Meta level) for CI filtering
- Mandatory CLI verification loop - tests must pass via `bun test:storybook` before completion
- Selector priority: `getByRole` > `getByLabelText` > `getByTestId` > `getByText`

## Source

This skill lives in the `next-pwa-app` repository:

[View full skill on GitHub](https://github.yourcompany.com/Mobile-Next/next-pwa-app/tree/main/.claude/skills/storybook-component-tests)
