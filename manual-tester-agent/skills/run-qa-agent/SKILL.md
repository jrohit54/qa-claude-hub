---
name: run-qa-agent
description: Run the AI QA agent to execute TestRail test cases on a real iOS device via SauceLabs. Use when the user wants to run TestRail test cases, execute mobile regression tests, or mentions the AI QA agent.
---

# Run AI QA Agent

Execute TestRail test cases autonomously on a real iOS device via SauceLabs + WebDriverIO.

Uses a two-tier system: replays deterministic playbooks when available (zero AI cost), falls back to Claude Sonnet 4.6 reasoning when needed.

## Required Input

- **Run ID** (required): TestRail run ID (e.g. 22)
- **Case IDs** (optional): Comma-separated list of specific case IDs to run (e.g. 63,78,99). If omitted, runs all cases in the run (max 10).
- **Fresh mode** (optional): `--fresh` flag to ignore playbooks and force full AI reasoning.

## Command

Run from the repository root:

```bash
cd apps/test/mobile-expo-e2e && bun run ai-test --run-id <RUN_ID> [--case-ids <ID1,ID2,...>] [--fresh]
```

## Examples

Run all cases in run #22:
```bash
cd apps/test/mobile-expo-e2e && bun run ai-test --run-id 22
```

Run specific cases:
```bash
cd apps/test/mobile-expo-e2e && bun run ai-test --run-id 22 --case-ids 63,78,99
```

Force fresh AI reasoning (ignore playbooks):
```bash
cd apps/test/mobile-expo-e2e && bun run ai-test --run-id 22 --fresh
```

## Notes

- The agent starts a SauceConnect tunnel and a SauceLabs device session automatically
- Each test case has a 15-minute timeout and 80-iteration limit
- If a valid playbook exists, it replays deterministically (zero AI cost, ~1-2 min)
- If the playbook fails or doesn't exist, Claude Sonnet 4.6 reasons through the test (~$1.50-2.00)
- On PASS, a new playbook is generated for future runs
- Results are logged back to TestRail automatically in one batch
- After the run, the agent proposes new learnings for interactive approval
- Ctrl+C gracefully shuts down (closes session + tunnel, force-exits after 5s if stuck)
- Logs are saved to `apps/test/mobile-expo-e2e/ai-agent/logs/`
