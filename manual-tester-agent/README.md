# Manual Tester Agent

Autonomous QA agent that fetches TestRail test cases (natural language steps), executes them on a real iOS device via SauceLabs + WebDriverIO, and reports results back to TestRail - with a two-tier playbook system that replays passing flows deterministically at near-zero cost.

> **Not a portable plugin.** This skill only works inside the [`next-pwa-app`](https://github.yourcompany.com/Mobile-Next/next-pwa-app) repository, where the agent code lives at `apps/test/mobile-expo-e2e/ai-agent/`. It is listed here as a showcase of an agentic QA workflow, not as a marketplace-installable plugin.

## How It Works

```
TestRail run
    |
    v
Fetch test cases (title + natural language steps)
    |
    v
Start SauceConnect tunnel + SauceLabs iOS device session
    |
    v
For each test case:
    |
    +-- Tier 1: Playbook replay (if valid playbook exists)
    |       |
    |       +-- All steps pass --> PASS (zero AI cost)
    |       +-- Step fails --> recovery chain:
    |               wait+retry --> overlay dismiss --> scroll --> fall back to Tier 2
    |
    +-- Tier 2: AI execution (Claude Sonnet 4.6)
    |       |
    |       +-- Claude reasons through steps, calling WebDriverIO tools
    |       +-- Context compression every 15 iterations (sliding window)
    |       +-- On PASS --> generate playbook for next run
    |       +-- On timeout/max iterations --> RETEST
    |
    v
Report PASS / FAIL / RETEST to TestRail
    |
    v
Propose new learnings (app patterns) for user approval
```

## Features

### Playbook Generation and Reuse

When a test case passes via AI, the agent generates a deterministic **playbook** - a JSON recording of the minimal tool calls, selectors, and assertions needed to execute the test. On subsequent runs, the playbook replays without any Claude API calls ($0 cost, ~1-2 min).

**Generation pipeline:**
1. **Deterministic filtering** - strips noise (screenshots, page source, pauses) and failed/exploratory actions from the raw execution log
2. **AI-assisted happy path extraction** - Claude analyzes the cleaned log and identifies the minimal set of steps that directly satisfies the test requirements, removing popup recovery, redundant scrolls, and repeated verifications
3. **Deep link optimization** - post-processes the playbook to replace UI navigation clicks (e.g. tapping "Travel" tab) with direct deep links (`deep_link("travel")`), making replay faster and more reliable

**Invalidation:** Each playbook stores a SHA256 hash of the test case content. If the TestRail case steps change, the hash mismatches and the agent automatically runs a fresh AI execution, generating a new playbook on success.

**Fallback playbook regeneration:** When a playbook fails mid-replay and AI takes over, the successfully replayed steps are prepended to the AI's execution log before generating the new playbook - so the regenerated playbook captures the full flow, not just the AI's portion.

### Self-Healing and Retry

The agent is designed to handle the unpredictability of real device testing on cloud infrastructure where page loads vary, popups appear randomly, and elements scroll in and out of view.

**Playbook replay recovery chain** - when a step fails during deterministic replay, the agent tries recovery strategies in order of least disruption before falling back to AI:

| Recovery | What it handles | Side effects |
|----------|----------------|--------------|
| Wait 2s + retry | Slow page loads, network latency on SauceLabs | None - just waits |
| Overlay dismiss + retry | Promotional popups, permission dialogs, promo banners that appeared after the playbook was recorded | Clicks a close/dismiss button |
| Scroll + retry | Elements just below the fold, slight layout shifts between app versions | One small scroll up |
| Fall back to AI | Anything the above can't handle - the AI gets full context of what worked and what failed | Full AI reasoning from the failure point |

**Onboarding resilience** - after `skip_onboarding`, the replay waits 2s for late-arriving promotional popups, then sweeps with a second pass for stacked overlays. This handles the common case where a promo popup appears 1-2s after the app finishes loading.

**Login resilience** - the `login` tool proactively dismisses overlays (Close button, "Not now" prompts) before looking for the Email field, preventing the common failure where a popup covers the login screen.

**Verification settle time** - 500ms pause before every verification step (`find_by_text`, `is_displayed`, `get_text`) during replay, giving the UI time to stabilize after the preceding action.

**AI-level self-healing** - when running in AI mode (Tier 2), Claude follows behavioral rules in the system prompt:

- **Scroll recovery**: After 3-4 swipes without finding the target, scrolls back to the top and tries a different approach (broader search term, different selector strategy, `scroll_to`)
- **Example value flexibility**: When test steps say "e.g. Orlando", the agent uses any visible matching element instead of fixating on the specific example
- **Precondition bail-out**: If a precondition can't be met after 3-4 attempts (e.g. finding a deal with "Add to Cart"), reports RETEST immediately instead of burning through 80 iterations
- **Blocked state detection**: If the same action fails 2+ times, takes a screenshot to diagnose the actual screen state before retrying

### Token Optimization

Running an AI agent on a real device generates a lot of context. Without optimization, a single test case can cost $3+ in API calls. The agent uses several techniques to keep costs under control:

- **Context compression**: Every 15 iterations, old message history is compressed into a one-line-per-tool-call summary, keeping only the last 10 message pairs in full detail. Prevents the O(n^2) token growth that happens when Claude re-reads the entire conversation on every turn.
- **Screenshot pruning**: Only the most recent screenshot is kept as base64 in message history. Older screenshots are replaced with `[screenshot removed to save context]`. A single iPhone screenshot is ~500KB of base64 - pruning prevents context from ballooning.
- **Tool result truncation**: Compressed history summaries cap tool results at 60-120 chars. Page source results (often 10KB+) are replaced with `[page source, Xk chars]`.
- **Batched tool calls**: The system prompt instructs Claude to issue multiple tool calls per turn (e.g. 3-4 swipes + a find_by_text together), reducing the number of API round-trips.
- **Read-only parallelization**: The tool executor runs read-only tools (`is_displayed`, `find_by_text`, `get_text`, `take_screenshot`) in parallel when Claude batches them, reducing wall-clock time per iteration.

### Learnings System

After each run, the agent analyzes execution logs and proposes new **learnings** - reusable app behavior patterns that help future runs avoid known pitfalls. Examples:

- "The Close button accessibility_id `x` never resolves - use ios_predicate instead"
- "Goods deals mostly show 'Buy Now', not 'Add to Cart' - scroll to find physical goods"
- "After applying sort/filter, the confirm button is labeled 'Show X results', not 'Apply'"

Learnings are appended to the system prompt on every run, so the AI starts with institutional knowledge about the app's quirks. They're proposed interactively - the user approves or rejects each one before it's saved to `learnings.md`.

## Prerequisites

- **Repository**: [`next-pwa-app`](https://github.yourcompany.com/Mobile-Next/next-pwa-app) checked out locally
- **Runtime**: Node.js 22.14.0 (see `.nvmrc`) + Bun (see `.bun-version`)
- **Dependencies**: `bun install` in `apps/test/mobile-expo-e2e/`

### Credentials

Create `apps/test/mobile-expo-e2e/ai-agent/.env` with:

```env
# Anthropic - powers Claude Sonnet 4.6 reasoning
ANTHROPIC_API_KEY=sk-ant-...

# SauceLabs - cloud iOS device hosting
SAUCE_USERNAME=oauth-...
SAUCE_ACCESS_KEY=...
SAUCE_REGION=us-west-1
SAUCE_IOS_APP=storage:...       # App binary uploaded to SauceLabs storage

# TestRail - test case source and result destination
TESTRAIL_URL=https://your-instance.testrail.io
TESTRAIL_USER=your-email@example.com
TESTRAIL_API_KEY=...
```

All 7 variables are required. The agent validates them at startup and exits with a clear error if any are missing.

### Getting Credentials

| Credential | Where to get it |
|-----------|-----------------|
| `ANTHROPIC_API_KEY` | [Anthropic Console](https://console.anthropic.com/) - API Keys |
| `SAUCE_USERNAME` / `SAUCE_ACCESS_KEY` | SauceLabs > Account > User Settings |
| `SAUCE_IOS_APP` | Upload the `.ipa` via SauceLabs App Management, copy the `storage:` ID |
| `TESTRAIL_URL` / `TESTRAIL_USER` / `TESTRAIL_API_KEY` | TestRail > My Settings > API Keys |

## Installation

The skill is already configured in `next-pwa-app` at `.claude/skills/run-qa-agent/SKILL.md`.

If missing, copy from this repo:

```bash
mkdir -p ~/.claude/skills/run-qa-agent
cp skills/run-qa-agent/SKILL.md ~/.claude/skills/run-qa-agent/SKILL.md
```

## Skills

| Skill | Command | Description |
|-------|---------|-------------|
| `run-qa-agent` | `/run-qa-agent` | Run TestRail test cases on a real iOS device via SauceLabs |

### Usage

```bash
# Run all cases in a TestRail run
/run-qa-agent
> run 22

# Run specific cases
/run-qa-agent
> run 22, cases 63,78,99

# Force fresh AI run (ignore playbooks)
/run-qa-agent
> run 22 --fresh
```

### CLI (direct)

```bash
cd apps/test/mobile-expo-e2e

# All cases in run
bun run ai-test --run-id 22

# Specific cases
bun run ai-test --run-id 22 --case-ids 63,78,99

# Ignore playbooks, full AI reasoning
bun run ai-test --run-id 22 --fresh
```

## Cost

Typical cost per test case (Claude Sonnet 4.6 pricing):

| Mode | Iterations | Cost | Time |
|------|-----------|------|------|
| Playbook replay (valid) | 0 | $0.00 | 1-2 min |
| Playbook replay + AI fallback | 15-25 | $0.50-1.00 | 3-5 min |
| Fresh AI run | 40-55 | $1.50-2.00 | 7-10 min |

First run is always fresh (no playbook exists). Subsequent runs replay the playbook at zero AI cost unless the test case definition changes.

## Agent Architecture

```
apps/test/mobile-expo-e2e/ai-agent/
├── index.ts            # Entry point - CLI args, two-tier playbook/AI flow, session lifecycle
├── agent.ts            # Core agent loop - Claude API, context compression, tool log tracking
├── config.ts           # Environment validation, SauceLabs iOS capabilities
├── session.ts          # SauceConnect tunnel + WebDriver session management
├── testrail.ts         # TestRail API - fetch test cases, batch-log results
├── tool-schemas.ts     # Claude tool definitions (16 tools: click, swipe, find_by_text, etc.)
├── tool-handlers.ts    # Tool implementations - WebDriverIO device interactions
├── tool-executor.ts    # Batch execution, read-only parallelization, transient error retry
├── playbooks.ts        # Playbook generation, replay with recovery chain, tool log building
├── learnings.ts        # Post-run pattern extraction and interactive approval
├── metrics.ts          # Token counting, cost estimation, per-case and per-run summaries
├── types.ts            # Shared types (TestCase, Playbook, CleanedStep, CaseMetrics, etc.)
├── system-prompt.md    # Behavioral rules - tool usage, deep links, scroll recovery, bail-out
├── learnings.md        # App-specific patterns - selectors, overlays, navigation quirks
├── playbooks/          # Generated JSON playbooks per test case (gitignored)
└── logs/               # Timestamped execution logs per run (gitignored)
```

### Key Design Decisions

- **Playbook hash invalidation**: SHA256 of the formatted test case content. If the TestRail case steps change, the playbook is automatically ignored and a fresh AI run generates a new one.
- **Context compression**: Sliding window every 15 iterations, keeps last 10 message pairs. Prevents O(n^2) token growth.
- **Screenshot pruning**: Only the most recent screenshot is kept in message history - older ones are replaced with text placeholders.
- **Separate tool log**: `toolLog[]` array maintained alongside `messages[]`, never compressed - used for playbook generation after a successful run.
- **Onboarding resilience**: Playbook replay includes a settle phase after `skip_onboarding` (2s wait + overlay dismiss with stacked popup handling).
- **Login resilience**: The `login` tool handler proactively dismisses overlays before looking for the Email field.

## What's in the Box

```
manual-tester-agent/
├── README.md
└── skills/
    └── run-qa-agent/
        └── SKILL.md
```
