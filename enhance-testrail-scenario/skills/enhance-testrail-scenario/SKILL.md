---
name: enhance-testrail-scenario
description: Use when a TestRail case needs to be made unambiguously executable by both human testers and the run-qa-agent AI tester. Triggering symptoms include vague tap targets ("tap the categories section"), subjective validations ("looks correct", "as expected"), and abstract test-data references in preconds ("user is logged in", "saved card on file"). Optional video recording is supported as an additional grounding signal.
---

# Enhance TestRail Scenario

Rewrite a TestRail test case so it is unambiguously executable by both human testers and the `run-qa-agent` AI manual-test agent (iOS on SauceLabs via WDIO + Claude Sonnet). The codebase is the grounding truth for UI labels, navigation, feature flags, and component scope. A video recording (Jam or screen capture) is an optional additional grounding signal — when present it enriches visual fidelity, when absent the skill falls back to TestRail + codebase only.

The skill outputs a reviewed markdown proposal first. **No TestRail writes** until the user approves the markdown.

**Invocation:** `/enhance-testrail-scenario`

---

## Config

| Item | Value |
|---|---|
| TestRail base URL | Loaded from `~/yourcompany/gp-testrail-creds` |
| Codebase grounding path | `~/yourcompany/next-pwa-app/libs/mobile` (hardcoded) |
| Default output directory | `~/claude/output/` |
| Max frames | 80 (when video provided) |
| Scene threshold | 0.12 (lower = more frames) |
| Min interval between frames | 1.5s |
| Frame resize width | 828px (portrait mobile - keeps height ≤1800px for Claude's multi-image limit) |

**Credentials** sourced from `~/yourcompany/gp-testrail-creds`:
```bash
# Load and map credentials (no eval - file content is never executed)
while IFS='=' read -r key value; do
  case "$key" in
    TESTRAIL_URL)
      value="${value#https://}"
      value="${value#http://}"
      export TESTRAIL_URL="https://$value"
      ;;
    TESTRAIL_EMAIL) export TESTRAIL_USER="$value" ;;
    TESTRAIL_API)   export TESTRAIL_API_KEY="$value" ;;
  esac
done < ~/yourcompany/gp-testrail-creds
```

---

## The Rewriting Discipline (quality bar)

Every rewritten step must meet these rules before the proposal is written.

### Actions (`content`)

- **Exact UI text, quoted.** `Tap "Continue"` — not `Tap the continue button`.
- **Explicit location/context.** Every tap target names its container: `Tap "Categories" in the bottom tab bar`, `Tap the back arrow in the upper-left corner`.
- **No unresolved pronouns.** `the deal` only after a prior step establishes which deal (by name, deeplink, or position).
- **Preserve deeplinks and dev-menu actions** from the original — these let the agent skip ambiguous navigation.
- **One user-observable action per step.** A bundled step may split when it improves clarity (within the ±2 bound).

### Validations (`expected`)

- **Enumerate observable elements/states.** `"Popular Gift" green label is displayed on the card; card shows image, title, price, and rating` — not `card looks correct`.
- **Ban subjective words.** Forbidden: `correctly`, `properly`, `as expected`, `looks right`, `appropriately`, `successfully`, `as designed`, `fine`, `without issue`. The list bans subjective judgment, not just these words — if the validation is "this thing is good" rather than "this thing is observably X, Y, Z", rewrite it.
- **Use `(if present)` or `(if applicable)`** for conditional UI. A conditional element never gates pass/fail.

### Preconditions (`custom_preconds`) — light rewrite

- Rewrite for clarity. Do NOT describe how to reach the precondition state.
- **Detect test-data cues.** Scan the original precond for: `logged in`, `signed in`, `user account`, `saved card`, `valid coupon`, `payment method`, `deeplink`, `test user`.
- **When cues match**, prompt the user at runtime for concrete values (email/password/card number/coupon URL/deeplink) and embed them verbatim in the rewritten precond.
- **When no cues match**, skip the test-data prompt.
- **If the user declines to provide a value**, fall back to a placeholder (`<qa_test_email>`, `<qa_test_card>`, etc.) and flag it under "Changes from Original → Preconds updated".

### Structural guardrails

- **Preserve every distinct validation** from the original steps. If something looks outdated, flag it under "Changes from Original → Flagged" — do not drop silently.
- **Deduplicate repetitions only.** If the original checks the same elements in multiple contexts (e.g., browse page then detail page both asserting the same card fields), consolidate into a single validation at the most thorough location and record the merge under "Changes from Original → Deduplicated". This is removing redundancy, not dropping validations.
- **Step count stays within ±2 of the original.** Splits from one-action-per-step and merges from deduplication both count toward this bound.
- `custom_description` is never modified.

---

## Red Flags - STOP and re-apply the quality bar

If you catch yourself thinking any of these while rewriting, stop and re-apply the relevant rule. Violating the letter of these rules violates the spirit.

| Rationalization | Reality |
|---|---|
| "Step 4 is genuinely outdated, dropping it is cleaner than flagging" | No. Flag it under "Changes from Original → Flagged". Dropping silently is loss of validation, not cleanup. |
| "`appropriately` / `successfully` / `as designed` / `fine` / `without issue` aren't in the banned list" | They are now — the banned list bans subjective judgment, not specific words. Enumerate observable elements instead. |
| "The deal" is fine, the prior step established context | No. Name the deal explicitly each time (by name, deeplink, or position). The agent reads steps one at a time and pronouns degrade fast. |
| "User declined the test data, just write `<email>`" | Use the canonical placeholder pattern (`<qa_test_email>`, `<qa_test_card>`, etc.) and flag the placeholder under "Preconds updated". Generic `<email>` is invisible at review time. |
| "I had to merge two validations to fit ±2" | The bound is for clarity-driven splits, not validation drops. If you can't fit in ±2 without dropping a validation, flag it for the reviewer instead. |
| "`(if present)` lets me leave this validation as optional" | `(if present)` is for genuinely conditional UI (feature flags, A/B variants), never to soften a real validation. |
| "Section 5 codebase exploration is obvious for this case, I'll skip it" | Always run Section 5. Codebase grounding is the primary signal in both video and no-video modes. |
| "The video showed a flow the original case didn't cover — I'll add it" | No. This skill is not a gap-finder. New validations from video observations are out of scope; flag the observation in Notes if it warrants a separate ticket. |

---

## Section 1 - Gather inputs and check prerequisites

Ask the user:
1. **TestRail case ID or URL** (required)
2. **Video path** (optional — press Enter to skip)
3. **Output path** (optional, defaults to `~/claude/output/testrail-proposed-case-<caseId>.md`)

Extract the numeric case ID from whatever form is provided.

Load credentials per the **Credentials** block in the Config section above, then verify env vars and the codebase path:

```bash
[ -n "$TESTRAIL_URL" ] && [ -n "$TESTRAIL_USER" ] && [ -n "$TESTRAIL_API_KEY" ] && echo "env OK" || echo "missing env vars"
test -d ~/yourcompany/next-pwa-app/libs/mobile && echo "codebase OK" || echo "codebase path missing"
```

**Only if a video path was provided**, additionally check ffmpeg + the video file:

```bash
ffmpeg -version 2>&1 | grep "ffmpeg version"
test -f "<video_path>" && echo "video OK" || echo "video file not found"
ffprobe -v error -select_streams v:0 -show_entries stream=width,height -of csv=p=0 "<video_path>"
```

If portrait video (height > width), confirm `828 * (height/width) < 2000`. If not, reduce frame width.

---

## Section 2 - Fetch TestRail case

```bash
curl -s \
  -u "$TESTRAIL_USER:$TESTRAIL_API_KEY" \
  -H "Content-Type: application/json" \
  "$TESTRAIL_URL/index.php?/api/v2/get_case/<caseId>"
```

Capture:
- `title` — the test case title
- `custom_description` — **source of truth for intent**. Never modified by this skill.
- `custom_preconds` — required state before execution. Will be lightly rewritten.
- `custom_steps_separated` — existing steps array (each has `content` + `expected`). **Validation baseline** — every distinct validation must be preserved or explicitly flagged.
- `custom_steps` / `custom_expected` — plain text fallback when `custom_steps_separated` is absent.

---

## Section 3 - Detect test-data needs and prompt user

Scan `custom_preconds` for the cues listed in the quality bar (`logged in`, `signed in`, `user account`, `saved card`, `valid coupon`, `payment method`, `deeplink`, `test user`).

**If any cue matches**, prompt the user for the concrete values it implies and capture them as key/value pairs for use in Section 6:
- `logged in` / `signed in` / `user account` / `test user` → ask for email + password
- `saved card` / `payment method` → ask for masked card details
- `valid coupon` → ask for coupon code or URL
- `deeplink` → ask for the deeplink URL

**If the user declines a value**, record a placeholder (e.g. `<qa_test_email>`) immediately, and write it into the "Preconds updated" bullet under "Changes from Original" when you generate the proposal in Section 6.

**If no cue matches**, skip this section entirely — no prompt to the user.

---

## Section 4 - Extract and read frames (skipped if no video)

If the user did not provide a video path in Section 1, skip this entire section and proceed to Section 5.

When a video is provided:

```bash
TMPDIR="/tmp/video-frames-<caseId>-$(date +%s)"
mkdir -p "$TMPDIR"

# Get duration
ffprobe -v error -show_entries format=duration -of default=noprint_wrappers=1:nokey=1 "<video_path>"

# Extract scene-change frames
ffmpeg -i "<video_path>" \
  -vf "select='gt(scene,0.12)',scale=828:-2" \
  -vsync vfr -q:v 3 \
  "$TMPDIR/frame-%04d.jpg" -y
```

If 0 frames extracted, fallback to 1fps:
```bash
ffmpeg -i "<video_path>" -vf "fps=1,scale=828:-2" -q:v 3 "$TMPDIR/frame-%04d.jpg" -y
```

**Post-filter:** If more than 80 frames, get timestamps via ffprobe, enforce 1.5s minimum interval between kept frames, then uniformly sample down to 80 if still over the cap. Delete unused frame files.

**Read frames:** Read the remaining JPG files via the Read tool. Claude sees them natively — no compression or API call needed.

---

## Section 5 - Explore codebase

**Always run this section, whether or not a video was provided.** The codebase is the primary grounding signal for understanding the user scenario — feature scope, UI labels, conditional rendering, A/B tests. A video can sharpen visual details when present, but it never replaces this step.

Grep `~/yourcompany/next-pwa-app/libs/mobile` for the feature's keywords:

```bash
grep -r "<feature keyword>" ~/yourcompany/next-pwa-app/libs/mobile --include="*.tsx" -l | head -10
```

Answer:
- Is this a **shared component** or does it have **category-specific implementations**?
- Are there **feature flags or A/B tests** that affect behaviour?
- What are the **exact UI labels**? Check `libs/mobile/core/src/features/localization/locales/en_US.json`.

Capture findings for the "Codebase Finding" paragraph in the proposal.

---

## Section 6 - Generate proposal markdown

Apply the rewriting discipline (quality bar) to every step. Lightly rewrite preconds; embed captured test data verbatim. Preserve all validations. Stay within ±2 step count of the original.

Write to the output path (default: `~/claude/output/testrail-proposed-case-<caseId>.md`):

```markdown
# TestRail Case #<caseId> — Proposed Update

**Case title:** <title>
**Source video:** <path or "(none — codebase + TestRail only)">
**Generated:** <date>
**TestRail URL:** <url>

---

## Codebase Finding
<one paragraph: what code exploration revealed, why steps are scoped this way>

---

## Proposed Preconditions
<rewritten preconds; concrete test data embedded verbatim where applicable>

---

## Proposed Steps (<N> steps)

| # | Step | Expected Result |
|---|------|----------------|
| 1 | ... | ... |

---

## Changes from Original
- **Preserved:** <validations kept verbatim in intent>
- **Rewritten:** <steps reworded for agent-executability; no validation dropped>
- **Preconds updated:** <what changed in preconds, what test data was embedded or left as placeholder; write "light clarity rewrite only" if no test data was involved>
- **Deduplicated:** <redundant validations merged, with rationale>
- **Flagged:** <original steps that seem outdated, with reasoning>

## Notes
- Rationale for category/scenario choices
- Conditional steps noted with "(if present)"
- How to apply to TestRail once approved
```

---

## Section 7 - Report to user

**Pre-report self-check.** Before reporting:
- If no video was provided in Section 1, scan the proposal you just wrote and confirm no step rationale, expected result, or note references frame numbers, timestamps, or any video-derived observation. If you find one, regenerate that step using only TestRail and codebase grounding.
- Confirm the proposed step count is within ±2 of the original.
- Confirm `custom_description` is not echoed anywhere in the proposal.

Then tell the user:
- Frame count (if video was provided), step count
- Output file path
- Summary of what changed vs the original (preserved / rewritten / preconds updated / deduplicated / flagged)
- Whether any precond placeholders were left for the user to fill in

---

## Section 8 - Apply to TestRail (after user approves)

Once the user approves the markdown, patch the case via `POST /api/v2/update_case/<caseId>` with:

- `custom_steps_separated` — the new step array
- `custom_preconds` — the **full rewritten preconds, replacing the original** (NOT appending a footer)

`custom_description` is NEVER sent.

If env vars are no longer set in the current shell (e.g. resumed session), reload them per the **Credentials** block in the Config section above.

**Build the payload as a JSON file, then POST with `--data @<file>`.** Per the quality bar every step contains quoted UI text (`Tap "Continue"`), so inline single-quoted shell JSON is fragile — quotes inside the steps will break the payload. The reliable pattern is to write the JSON to a temp file via the Write tool (Claude handles JSON escaping naturally) and reference that file from curl.

```bash
PAYLOAD=$(mktemp /tmp/testrail-payload-<caseId>.XXXXXX.json)
```

Use the Write tool to write valid JSON to `$PAYLOAD` with this shape:

```json
{
  "custom_steps_separated": [
    {"content": "Tap \"Continue\" in the bottom tab bar", "expected": "..."},
    {"content": "...", "expected": "..."}
  ],
  "custom_preconds": "<full rewritten preconds, with embedded newlines escaped as \\n>"
}
```

Then POST:

```bash
curl -s -X POST \
  -u "$TESTRAIL_USER:$TESTRAIL_API_KEY" \
  -H "Content-Type: application/json" \
  --data @"$PAYLOAD" \
  "$TESTRAIL_URL/index.php?/api/v2/update_case/<caseId>"

rm "$PAYLOAD"
```

After the patch, run `get_case` again and confirm the new values are present. If `curl` returns an HTTP error, inspect `$PAYLOAD` (before deletion) to verify the JSON is well-formed — a single unescaped quote inside a step content is the most common cause.

---

## Common Mistakes

| Mistake | Why it's wrong |
|---|---|
| Rewriting `custom_description` along with the steps | `custom_description` is the source of truth for the case's intent. Only `custom_steps_separated` and `custom_preconds` are written. |
| Adding new validations the original case didn't imply (e.g. from video observations) | This skill is not a gap-finder. New scenarios uncovered while rewriting belong in a separate ticket; do not bake them into the rewrite. |
| Expanding step count past +2 to "fully cover" the flow | The ±2 bound exists to prevent scope creep. If you genuinely cannot fit the original validations in ±2, flag it for the reviewer rather than expanding silently. |
| Substituting close synonyms for banned subjective words (`appropriately`, `successfully`, `fine`) | The ban is on subjective judgment. Replace with enumerated observable elements, not different words for the same vagueness. |
| Using `(if present)` to soften a real validation | `(if present)` is for genuinely conditional UI (feature flags, A/B variants), never to make a hard pass/fail check optional. |
| Skipping Section 5 codebase exploration because the case "feels obvious" | Always run Section 5. The codebase grounds UI labels and component scope; skipping it is the most common source of vague tap targets. |
| Embedding a generic placeholder (`<email>`, `<card>`) instead of the canonical pattern | Use `<qa_test_email>`, `<qa_test_card>`, `<qa_test_coupon>`, `<qa_test_deeplink>`. Generic placeholders are invisible at review time. |
| Letting Section 7 self-check pass without actually scanning for frame leakage when no video was provided | Read every step rationale and expected line — if the no-video proposal mentions frames, timestamps, or video-derived observations, regenerate the step. |

---

## Troubleshooting

| What failed? | Fix |
|---|---|
| 0 frames extracted | Scene filter too strict — try fallback `fps=1` extraction |
| Images exceed 2000px | Reduce frame width — for portrait: `828 * (h/w)` must be < 2000 |
| Step count drifts > ±2 | Re-apply quality bar guardrails — check whether merges/splits are justified |
| TestRail 401 | Check TESTRAIL_USER / TESTRAIL_API_KEY; enable API in TestRail → My Settings |
| No video provided but frame steps appear | The Section 7 pre-report self-check should have caught this — re-run it; remove the offending step rationale and regenerate using only TestRail and codebase grounding |
