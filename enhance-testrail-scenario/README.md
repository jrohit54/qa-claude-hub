# enhance-testrail-scenario

Rewrite TestRail test cases so they are unambiguously executable by both human testers and the `run-qa-agent` AI manual-test agent. The mobile codebase is the always-on grounding truth for UI labels, navigation, feature flags, and component scope; a video recording is an optional additional signal that improves visual fidelity when present.

## Prerequisites

- **TestRail API credentials** in `~/yourcompany/gp-testrail-creds`:
  ```dotenv
  TESTRAIL_URL=<your testrail host, no protocol — e.g. ecetest.testrail.io>
  TESTRAIL_EMAIL=<your email>
  TESTRAIL_API=<your api key>
  ```
  Restrict file permissions so only your user can read the secrets:
  ```bash
  chmod 600 ~/yourcompany/gp-testrail-creds
  ```
  Don't have credentials? Reach out to the **B2C QA Platform** team.
- **Codebase checkout** at `~/yourcompany/next-pwa-app/libs/mobile` (the skill greps it for UI labels and component scope on every run).
- **ffmpeg** installed locally only if you plan to provide a video recording (`sudo apt-get install -y ffmpeg`).

## Installation

First, add the QA Tribe marketplace (one-time):

```bash
/plugin marketplace add git@github.yourcompany.com:QA/claude-hub.git
```

Then install the plugin:

```bash
/plugin install enhance-testrail-scenario@qa-team
```

## Skills

### `/enhance-testrail-scenario`

Given a TestRail case ID (and optionally a video path), the skill fetches the case, explores the codebase for UI context, optionally extracts video frames, and writes a markdown proposal that rewrites the preconds and steps to a quality bar suitable for both human and AI execution. After your review and approval, it patches the case via the TestRail API.

**No TestRail writes** until you approve the markdown.

## How it works

1. You provide a TestRail case ID and (optionally) a video path
2. Claude loads credentials, verifies the codebase path exists, and — only if a video was provided — checks ffmpeg and video dimensions
3. Fetches the existing TestRail case (description, preconds, steps)
4. Scans preconds for test-data cues (logged in, saved card, deeplink, …) and prompts you for concrete values where they apply
5. If a video was provided, extracts scene-change frames with ffmpeg (post-filtered to ≤80 frames) and reads them natively
6. Greps the codebase to understand component scope, feature flags, and exact UI labels — this step always runs, regardless of whether a video was provided
7. Rewrites preconds and steps under a quality bar — exact quoted UI text, observable validations, no banned subjective words, deduplicated redundant checks, step count within ±2 of the original
8. Writes a markdown proposal to `~/claude/output/testrail-proposed-case-<caseId>.md` with a "Changes from Original" section
9. After your approval, applies `custom_steps_separated` and the rewritten `custom_preconds` to TestRail. `custom_description` is never modified.

## What's in the box

```text
enhance-testrail-scenario/
├── .claude-plugin/
│   └── plugin.json
├── README.md
└── skills/
    └── enhance-testrail-scenario/
        └── SKILL.md
```
