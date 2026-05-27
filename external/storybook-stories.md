# Storybook Stories

Entry point for creating Storybook stories for any component. Handles component analysis, variant identification, Happo visual testing configuration, and orchestrates provider setup and component tests.

## What it does

- Mandatory component analysis before any story creation (read source, identify all variants, confirm with user)
- Assesses component complexity and suggests refactoring when components are too coupled for effective stories
- Creates showcase stories that display all variants in a single view (saves Happo screenshot budget)
- Handles dark background detection for transparent/light variants
- Orchestrates add-on skills: provider setup for context/hook dependencies, play functions for interactive elements
- Enforces deterministic mock data (no Math.random or Date.now) for reliable visual regression

## Source

This skill lives in the `next-pwa-app` repository:

[View full skill on GitHub](https://github.yourcompany.com/Mobile-Next/next-pwa-app/tree/main/.claude/skills/storybook-stories)
