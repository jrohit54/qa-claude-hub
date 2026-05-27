# Refactor E2E File

Orchestrates the migration of E2E tests to appropriate testing pyramid levels. Coordinates analysis, user approval, and execution across multiple test creation skills.

## What it does

- **Phase 1 - Analysis:** Reads E2E test file, invokes `test-scenario-analyzer` and `craftsman-patterns`, maps scenarios to React components, identifies testing pyramid gaps (components with E2E-only coverage)
- **Phase 2 - Migration plan:** Presents a migration table and pyramid gaps table for explicit user approval before any changes
- **Phase 3 - Execution:** Creates unit tests, Storybook stories, component tests, and API tests as approved. Fills pyramid gaps for components that had no lower-level coverage. Updates or removes the original E2E file
- Respects protected tags (`@prod_monitoring`, `@monitoringINTL`, `@imoc_monitoring`) - these tests stay as E2E regardless of migration potential
- Recognizes what Storybook cannot test (URL params, real navigation, OAuth flows, cookie persistence) and keeps those as E2E

## Source

This skill lives in the `next-pwa-app` repository:

[View full skill on GitHub](https://github.yourcompany.com/Mobile-Next/next-pwa-app/tree/main/.claude/skills/refactor-e2e-file)
