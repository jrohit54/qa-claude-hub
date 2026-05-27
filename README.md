# QA Claude Hub — Claude Code Skill Marketplace

A portable collection of Claude Code plugins built for QA teams.
Covers the full QA lifecycle: test planning, time logging, CI ownership, release readiness, bug triage, and more.

> **New here?** Run `./configure.sh` to set up credentials and push to your company's GitHub in minutes. See [SETUP.md](SETUP.md) for the full guide.

## Quick Start

1. Run the setup wizard (first time only):
   ```bash
   ./configure.sh
   ```

2. Add the marketplace (after pushing to your GitHub):
   ```bash
   /plugin marketplace add https://github.com/<your-org>/qa-claude-hub.git
   ```

3. Install any plugin:
   ```bash
   /plugin install <plugin-name>@qa-team
   ```

## Available Plugins

| Plugin | Description | Skills | Version |
|--------|-------------|--------|---------|
| [`asana-formatting`](asana-formatting/README.md) | Enforces Asana HTML formatting rules for task descriptions, subtask descriptions, and comments | `/asana-formatting` | 1.1.0 |
| [`claude-shell-tools`](claude-shell-tools/README.md) | Shell tools for Claude Code — session browser (`claude-sessions`) and live tool call watcher (`claude-watch`) | `/claude-shell-tools:setup`, `/claude-shell-tools:help` | 1.0.1 |
| [`e2e-monitoring-report`](e2e-monitoring-report/README.md) | Generate E2E production monitoring HTML reports from Grafana metrics — suite health, flaky tests, repeat offenders, and key takeaways | `/generate-report` | 1.0.0 |
| [`e2e-skip-audit`](e2e-skip-audit/README.md) | Audit test.skip and test.fail in E2E tests — checks linked Jira/Asana ticket statuses, flags resolved/untracked issues | `/e2e-skip-audit` | 1.0.0 |
| [`enc-markerio-triage`](enc-markerio-triage/README.md) | Automated bug triage via Marker.io — AI-generated steps-to-reproduce and Jira tagging *(adapt project names for your company)* | `/triage-encore-markerio-open-bugs`, `/generate-markerio-steps-to-reproduce`, `/validate-jira-issue-comment-and-tag` | 1.1.0 |
| [`gbr-ticket-creator`](gbr-ticket-creator/README.md) | Create B2B bug reports in Jira Service Desk from Claude Code — no browser needed *(adapt Jira project key for your company)* | `/create-gbr-ticket` | 1.0.0 |
| [`git-guidelines`](git-guidelines/README.md) | Git conventions — WHY-not-WHAT commits and hygiene rules for branches, staging, and push | `/commit-guidelines`, `/git-hygiene` | 1.0.0 |
| [`lead-5-15`](lead-5-15/README.md) | Weekly 5/15 report drafting from Tempo, Calendar, Drive, Asana | `/lead-5-15-setup`, `/lead-5-15-report` | 1.0.0 |
| [`memory-setup`](memory-setup/README.md) | Interactive guide to set up Claude Code memory structure | `/memory-setup` | 1.0.0 |
| [`mobile-release-changelog`](mobile-release-changelog/README.md) | Compare mobile release branches for QA regression scope | `/mobile-release-changelog` | 1.0.0 |
| [`pact`](plugins/pact/README.md) | Contract testing knowledge assistant — Q&A, day-to-day operations, per-service audit, company-wide health report, and pact-broker infrastructure | `/pact:pact`, `/pact:review`, `/pact:health-report`, `/pact:infra` | 2.3.3 |
| [`park-and-resume`](park-and-resume/README.md) | Bookmark and resume Claude Code conversations across projects | `/park`, `/continue` | 1.0.0 |
| [`qa-test-plan-b2b`](qa-test-plan-b2b/README.md) | Generate comprehensive B2B test plans with risk assessment, test level mapping, and automation strategy | `/qa-test-plan-b2b` | 1.0.0 |
| [`quality-accountability`](quality-accountability/README.md) | AI-assisted quality accountability across the full SDLC — backlog refinement, PR standards, CI ownership, release readiness, monitoring, incidents | `/backlog-refinement`, `/pr-standards`, `/ci-ownership`, `/release-readiness`, `/production-monitoring`, `/incident-management` | 2.3.0 |
| [`second-opinion`](second-opinion/README.md) | Critique subagent to review approaches before committing | `/second-opinion` | 1.0.0 |
| [`share-skill`](share-skill/README.md) | Wizard to promote personal skills into team plugins | `/share-skill` | 1.0.1 |
| [`tempo`](tempo/README.md) | Log time in Jira Tempo from git commits, GitHub PRs, Google Calendar, and Confluence — with duplicate protection and interactive confirmation | `/tempo` | 1.0.0 |
| [`testid-manager`](testid-manager/README.md) | Add testID props to React Native components and migrate brittle WDIO selectors | `/testid-manager` | 1.0.0 |
| [`enhance-testrail-scenario`](enhance-testrail-scenario/README.md) | Rewrite TestRail cases to a quality bar so both humans and AI testers can execute them, optionally enriched by a video | `/enhance-testrail-scenario` | 3.0.0 |

## Showcases (Repo-Specific)

Skills and agents that are tied to a specific repository and cannot be installed via the marketplace. Listed here for reference and knowledge sharing.

| Entry | Description | Repository |
|-------|-------------|------------|
| [`manual-tester-agent`](manual-tester-agent/README.md) | Autonomous QA agent that executes TestRail test cases on real iOS devices via SauceLabs, with deterministic playbook replay | `next-pwa-app` |
| [`android-selector-fixer`](android-selector-fixer/README.md) | Guided workflow to fix iOS-only WDIO/Appium selectors by capturing Android XML and applying platform-branched equivalents | `next-pwa-app` |

## External Skills Reference

Skills from other repositories that are relevant to the QA Tribe. Each links to the original source for knowledge sharing.

| Skill | Description | Source Repo |
|-------|-------------|-------------|
| [`unit-test-creator`](external/unit-test-creator.md) | Jest unit tests for pure functions and utilities | `next-pwa-app` |
| [`storybook-stories`](external/storybook-stories.md) | Storybook story creation with Happo visual testing | `next-pwa-app` |
| [`storybook-component-tests`](external/storybook-component-tests.md) | Interactive component tests via Storybook play functions | `next-pwa-app` |
| [`refactor-e2e-file`](external/refactor-e2e-file.md) | Orchestrates E2E test migration to lower pyramid levels | `next-pwa-app` |

## Personal Setups

Individual Claude Code configurations for QA Tribe members are stored under the `personal/` directory.

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md).

## Secrets / Credentials

Copy `.env.example` to `.env` and fill in your credentials. See [SETUP.md](SETUP.md) for where to get each token.
