---
name: mobile-release-changelog
description: >-
  Use when generating a changelog for a mobile release (e.g. mbnxt-app-release-26.5.0).
  Queries Jira fixVersion for the curated ticket list, verifies code impact via GitHub PRs,
  maps tickets to functional areas, and generates a regression scope report with discrepancies.
  Requires Atlassian MCP plugin and GitHub Enterprise CLI to be connected.
  Run after the mobile team's branch cut cleanup is complete (fixVersion set on tickets).
---

# Mobile Release Changelog

## Overview

This skill produces a structured changelog for a mobile release by querying Jira for tickets tagged with the release's `fixVersion`, then verifying each ticket's actual code impact by analyzing associated PRs in GitHub. It maps tickets to functional areas using code-derived signals as primary and Jira metadata as fallback, and generates a regression scope report with a discrepancies section.

**Prerequisites:**
- The mobile team's branch cut cleanup must be complete - all relevant MBNXT tickets must have their `fixVersion` set in Jira.
- GitHub Enterprise CLI (`gh`) must be authenticated with `github.yourcompany.com`.

**Announce at start:** "I'm using mobile-release-changelog to generate the changelog for `[CURRENT_BRANCH]`."

## Inputs

The user must provide:
- `CURRENT_BRANCH` - the branch being prepared for release (e.g. `mbnxt-app-release-26.5.0`)
- `PREVIOUS_BRANCH` (optional) - the last released branch (e.g. `mbnxt-app-release-26.4.0`), used only for the output header

If `CURRENT_BRANCH` is missing, ask for it before proceeding.

---

## Process

### Step 1: Query Jira for fixVersion Tickets

The fixVersion name matches the branch name exactly (e.g. branch `mbnxt-app-release-26.5.0` = fixVersion `mbnxt-app-release-26.5.0`).

Use the Atlassian MCP tool:

```
Tool: mcp__plugin_atlassian_atlassian__searchJiraIssuesUsingJql
cloudId: yourcompany.atlassian.net
jql: project = MBNXT AND fixVersion = "{CURRENT_BRANCH}"
fields: ["summary", "issuetype", "status", "labels", "components"]
maxResults: 100
```

**If zero results:** Warn the user: "No tickets found for fixVersion `{CURRENT_BRANCH}`. The fixVersion may not be set yet - check that branch cut cleanup is complete." Stop here.

**If MCP connection fails:** Suggest running `/mcp` to reconnect the Atlassian plugin.

**If result is large (saved to file):** Parse the JSON file. Extract ticket data using the structure: `data.issues.nodes[]` where each node has `.key`, `.fields.summary`, `.fields.issuetype.name`, `.fields.status.statusCategory.name`, `.fields.labels`, `.fields.components`.

**Pagination:** If `totalCount` exceeds the number of returned nodes, fetch additional pages using the `nextPageToken` field until all tickets are retrieved.

### Step 2: Filter by Status

Only include tickets with a done-category status. Check `.fields.status.statusCategory.name` - include only if it equals `"Done"`.

Exclude:
- Tickets with status category "To Do" or "In Progress"
- Sub-tasks with summary containing "Regression Testing"

Report to the user: "Found X tickets for fixVersion {CURRENT_BRANCH} (Y after status filter)."

### Step 3: Code Analysis

For each ticket that passed the status filter, search GitHub Enterprise for associated PRs and analyze file changes.

**3a. PR Discovery**

For each ticket key (e.g. MBNXT-31474), search for PRs in this repo:

```
Bash: GH_HOST=github.yourcompany.com gh api 'search/issues?q=MBNXT-31474+repo:Mobile-Next/next-pwa-app+is:pr' --jq '.items[] | {number: .number, title: .title}'
```

A ticket may have multiple PRs (feature + follow-up fix). Collect all PR numbers.

**If zero PRs found:** Mark the ticket as `unverified`. It will fall back to Jira metadata mapping in Step 4 and appear in the Discrepancies section.

**3b. Fetch File Lists**

For each PR found:

```
Bash: GH_HOST=github.yourcompany.com gh pr view {number} --json files --jq '.files[].path'
```

Collect the union of all file paths across all PRs for the ticket.

**3c. Classify File Paths**

Classify each file path as **clear** or **ambiguous** using the Directory-to-Area Mapping tables below. Then apply the tiered strategy:

1. **All files in clear directories** - map directly to areas using the lookup table. No diff needed.
2. **Mix of clear + ambiguous** - map clear paths to their areas. Then fetch the diff and read only the hunks for ambiguous files to check if additional areas are in scope.
3. **All files in ambiguous directories** - fetch the full PR diff. LLM reads the diff and classifies which area(s) are affected based on function names, component names, screen references, and import paths.

To fetch a diff when needed:

```
Bash: GH_HOST=github.yourcompany.com gh pr diff {number}
```

When reading diffs for ambiguous files in a mixed PR, focus only on the hunks for the ambiguous file paths - skip the clear ones.

**3d. Multi-PR Tickets**

When a ticket has multiple PRs, union all code-derived areas from all PRs.

**3e. Output**

Produce a per-ticket record:
- `code_areas`: list of functional areas derived from code analysis (may be empty if unverified)
- `pr_numbers`: list of PR numbers found
- `unverified`: true if no PRs found in this repo

Report to the user: "Code analysis complete. X tickets verified via PRs, Y unverified (no PR found)."

#### Directory-to-Area Mapping - Clear

These directories map directly to a single area without reading the diff:

| Directory | Area |
|---|---|
| `libs/mobile/onboarding/` | Sign Up |
| `libs/mobile/browse/` | Search / Explore |
| `libs/mobile/browse-boosted/` | Search / Explore |
| `libs/mobile/homepage/` | Search / Explore |
| `libs/mobile/homepage-boosted/` | Search / Explore |
| `libs/mobile/landing-pages/` | Search / Explore |
| `libs/mobile/wishlist/` | Search / Explore |
| `libs/mobile/recent-deals/` | Search / Explore |
| `libs/mobile/my-yourcompanys/` | My YourCompanys |
| `libs/mobile/axs/` | My YourCompanys |
| `libs/mobile/gifts/` | Gifts |
| `libs/mobile/gift-card/` | Gifts |
| `libs/mobile/travel/` | Travel Deal Page |
| `libs/mobile/booking/` | Travel Deal Page |
| `libs/mobile/calendar/` | Travel Deal Page |
| `libs/mobile/locations/` | User's Location |
| `libs/mobile/push-notifications/` | Notifications |
| `libs/mobile/navigation-linking/` | Deeplinks |
| `libs/mobile/signifyd/` | Checkout |
| `libs/mobile/legacy-integration/` | General |
| `libs/mobile/legacy-data/` | General |

#### Directory-to-Area Mapping - Ambiguous

These directories serve multiple areas. When files land here, read the diff to determine which area(s) are affected:

| Directory | Why ambiguous |
|---|---|
| `libs/mobile/auth/` | Covers Login, Sign Up, and checkout auth |
| `libs/mobile/cart/` | Contains cart UI AND full checkout flow |
| `libs/mobile/payments/` | Checkout payment + My Account card management |
| `libs/mobile/react-native-payments/` | Native payment bridge, checkout-adjacent |
| `libs/mobile/deal/` | Deal detail for ALL deal types (Local, Travel, Goods, Other) |
| `libs/mobile/deal-card/` | Shared card component across all listing screens |
| `libs/mobile/deal-feeds/` | Carousel component used in Homepage, Deal pages, Browse |
| `libs/mobile/search/` | Shared container for Browse, Homepage, Landing Pages |
| `libs/mobile/advertising/` | Ad placements across Home, Browse, Deal, Search, Receipt |
| `libs/mobile/user/` | Account screens, notifications, menu |
| `libs/mobile/recaptcha/` | Auth flows + app-wide security |
| `libs/mobile/core/` | 140+ shared exports, used everywhere |
| `libs/mobile/global/` | App-wide state and persistence |
| `libs/mobile/data-access/` | GraphQL queries organized by domain (33+ subdirs) |
| `libs/mobile/network-logger/` | Infrastructure, iOS debugging |
| `libs/mobile/rn-keychain/` | Secure storage, auth-adjacent |
| `libs/mobile/referrer/` | Attribution infrastructure |
| `libs/core/*` | Backend/shared layers |
| `libs/api/*` | Backend/shared layers |
| All `libs/mobile/expo-*` | Native module infrastructure |

**Skip entirely:** `libs/mobile/test-utils/` (testing infrastructure, not a functional change).

**Root-level files** (`package.json`, `bun.lock`, `.github/*`, config files): Map to General. No diff needed.

#### App-Level Screen Directories

For files under `apps/mobile-expo/src/`, use subdirectory to classify:

| Subdirectory | Area |
|---|---|
| `signIn/` | Login (read diff to distinguish Sign Up) |
| `browse/` | Search / Explore |
| `home/` | Search / Explore |
| `search/` | Search / Explore |
| `wishlist/` | Search / Explore |
| `category/` | Search / Explore |
| `cart/` | Cart + Checkout (read diff to distinguish) |
| `detail/` | Ambiguous - could be any deal type (read diff) |
| `gifts/` | Gifts |
| `redeem/` | My YourCompanys |
| `booking*/` | Travel Deal Page |
| `locationSearch/` | User's Location |
| `onboarding/` | Sign Up |
| `userMenu/` | General |

Files directly under `apps/mobile-expo/src/` (e.g. navigation, app setup) or in `apps/mobile-expo/src/core/`, `apps/mobile-expo/src/dev/`: treat as ambiguous.

### Step 4: Map to Functional Areas

Map each ticket to one or more functional areas using this priority chain:

**Signal Priority:**
1. **Code analysis** (highest) - areas derived from PR file paths and diffs in Step 3
2. **Jira labels** - fallback only, used when no PR was found for the ticket
3. **Jira components** - secondary fallback
4. **Summary text** (lowest) - LLM interprets the ticket summary as last resort

For tickets with `code_areas` from Step 3, use those areas directly. For `unverified` tickets (no PR found), fall through to labels -> components -> summary.

**Scope expansion rule:** When code analysis reveals areas beyond what Jira metadata suggests, the testing scope follows the code. The ticket appears under ALL code-derived areas in the Detail table, and the extra scope is noted in the Discrepancies section.

**Discrepancy collection:** For each ticket, compare the Jira-metadata-derived area (what labels/components/summary would have mapped to) against the code-derived areas. Record any differences:
- **Area mismatch** - Jira said X, code said Y
- **Scope expansion** - code touched additional areas beyond Jira's mapping
- **Unverified** - no PR found, using Jira metadata as fallback

**Label-to-Area Mapping:**

| Label pattern | Area |
|---------------|------|
| `MBNXT_App_Checkout` | Checkout |
| `MBNXT_App_Postpurchase` | My YourCompanys |
| `MBNXT_APP_Location` | User's Location |
| `MBNXT_App_Other` | General |
| `gifting` | Gifts |
| `regression_testing` | Skip (not a functional change) |

**Component-to-Area Mapping:**

| Component | Area |
|-----------|------|
| `Cart & Checkout` | Cart + Checkout |
| `Gifting` | Gifts |
| `Search & Autocomplete` | Search / Explore |
| `Booking` | Travel Deal Page |
| `Advertisement` | Search / Explore |
| `Browse (category) page` | Search / Explore |
| `Browse (category) page & Landing pages` | Search / Explore |
| `Mobile app` | (no signal - fall through to summary) |

**Summary-based Mapping Rules:**
- **Auth tickets**: Distinguish Sign Up (registration, account creation) vs Login (authentication, session, SSO, social login). If ambiguous, default to Login.
- **GRP keywords**: "GRP", "YourCompany Reward Points", "rewards" -> GRPs area.
- **Notifications**: Must explicitly mention "push notification", "notification center", or "alerts". "user" alone is not a signal.
- **Platform prefixes**: `[Android]`, `[iOS]`, `[Mobile]` are platform tags - look past them to the actual description.
- **`[ TESTED ]` prefix**: Ignore this marker when interpreting the summary.
- **Vague summaries** (e.g. "Fix crash on startup"): Map to General. Don't guess.
- **Multi-area tickets**: Assign to the most prominent area based on ticket intent. A ticket can appear in multiple areas if it genuinely spans them (e.g. a ticket touching both Cart and Checkout), but don't fan one ticket across every area it incidentally touches.

**Change type**: Derive from the issue type field:
- Story / Improvement -> `feat`
- Bug -> `fix`
- Task -> `chore`
- Spike -> `research`
- Sub-task -> derive from summary context

### Step 5: Detect Infrastructure Signals

Scan ticket summaries for infrastructure keywords:
- SDK version changes: "SDK", "Akamai", "Exponea", "Bloomreach", "FBSDK", "Firebase"
- OTA / build: "OTA", "over-the-air", "build", "AAB", "APK"
- React Native / Expo: "Expo", "React Native", "RN", "upgrade Expo"
- Payment systems: "Adyen", "Braintree", "CashApp", "Apple Pay", "Google Pay"
- Auth libraries: "Keychain", "biometric", "OAuth"

If any infra signals are found, collect them for the warning banner.

### Step 6: Generate Output

**Save to:** `~/claude/output/changelogs/mbnxt-{CURRENT_VERSION}-vs-{PREVIOUS_VERSION}.md`
(e.g. `mbnxt-26.5.0-vs-26.4.0.md`). If `PREVIOUS_BRANCH` is omitted, use `mbnxt-{CURRENT_VERSION}.md`.
Create the directory if it doesn't exist.

Extract version from branch name by stripping the `mbnxt-app-release-` prefix.

**Output template:**

```markdown
# Mobile Release Changelog
## {CURRENT_BRANCH} {vs PREVIOUS_BRANCH if provided}
**Tickets in release:** X

---

## Regression Scope

> ⚠️ **Infrastructure changes detected** - {list what changed}. A full regression may be warranted.

> **Omit this banner entirely if no infra signals found.**

| Area | Status | TestRail |
|------|--------|----------|
| Sign Up | ✅ Changed / ⛔ Not Changed | [->](https://yourcompanydev.testrail.io/index.php?/sections/view/39707) |
| Login | ✅ Changed / ⛔ Not Changed | [->](https://yourcompanydev.testrail.io/index.php?/sections/view/39708) |
| Search / Explore | ✅ Changed / ⛔ Not Changed | [->](https://yourcompanydev.testrail.io/index.php?/sections/view/39709) |
| Local Deal Page | ✅ Changed / ⛔ Not Changed | [->](https://yourcompanydev.testrail.io/index.php?/sections/view/39767) |
| Travel Deal Page | ✅ Changed / ⛔ Not Changed | [->](https://yourcompanydev.testrail.io/index.php?/sections/view/39768) |
| Goods Deal Page | ✅ Changed / ⛔ Not Changed | [->](https://yourcompanydev.testrail.io/index.php?/sections/view/39769) |
| Other Deal Types | ✅ Changed / ⛔ Not Changed | [->](https://yourcompanydev.testrail.io/index.php?/sections/view/39770) |
| Cart | ✅ Changed / ⛔ Not Changed | [->](https://yourcompanydev.testrail.io/index.php?/sections/view/39712) |
| Checkout | ✅ Changed / ⛔ Not Changed | [->](https://yourcompanydev.testrail.io/index.php?/sections/view/39713) |
| My YourCompanys | ✅ Changed / ⛔ Not Changed | [->](https://yourcompanydev.testrail.io/index.php?/sections/view/39714) |
| Gifts | ✅ Changed / ⛔ Not Changed | *(no dedicated section - test under Search / Explore and Deals)* |
| GRPs | ✅ Changed / ⛔ Not Changed | [->](https://yourcompanydev.testrail.io/index.php?/sections/view/39777) |
| Notifications | ✅ Changed / ⛔ Not Changed | [->](https://yourcompanydev.testrail.io/index.php?/sections/view/39780) |
| Deeplinks | ✅ Changed / ⛔ Not Changed | [->](https://yourcompanydev.testrail.io/index.php?/sections/view/39781) |
| User's Location | ✅ Changed / ⛔ Not Changed | [->](https://yourcompanydev.testrail.io/index.php?/sections/view/39879) |
| General (install/upgrade) | ✅ Changed / ⛔ Not Changed | [->](https://yourcompanydev.testrail.io/index.php?/sections/view/40136) |

> Fill each row with exactly one status. ⛔ Not Changed = safe to skip or reduce.

---

## What Changed - Detail

> Only areas marked ✅ Changed above. One row per ticket.

| Area | Ticket | Type | What Changed | Jira |
|------|--------|------|--------------|------|
| {Area} | MBNXT-XXXXX | {type} | {one-line from ticket summary, cleaned up by LLM} | [->](https://yourcompany.atlassian.net/browse/MBNXT-XXXXX) |

---

## Discrepancies

> Tickets where code analysis disagreed with Jira metadata, or no PR was found in this repo.
> Omit this section entirely if there are no discrepancies.

| Ticket | Jira Said | Code Says | Notes | Jira |
|--------|-----------|-----------|-------|------|
| MBNXT-XXXXX | {area from Jira metadata} | {area(s) from code analysis} | {brief explanation - which libs/dirs were touched} | [->](https://yourcompany.atlassian.net/browse/MBNXT-XXXXX) |
```

---

## Jira Link Format

`https://yourcompany.atlassian.net/browse/MBNXT-XXXXX`

## TestRail Suite Reference

Suite: **MBNXT Regression** (suite 3585, project 46)
Base URL: `https://yourcompanydev.testrail.io/index.php?/sections/view/SECTION_ID`

| Section | ID |
|---------|-----|
| Sign Up | 39707 |
| Login | 39708 |
| Search / Explore | 39709 |
| Deals | 39711 |
| Local Deal Page | 39767 |
| Travel Deal Page | 39768 |
| Goods Deal Page | 39769 |
| Other Deal Types | 39770 |
| Cart | 39712 |
| Checkout | 39713 |
| My YourCompanys | 39714 |
| GRPs | 39777 |
| Notifications | 39780 |
| Deeplinks | 39781 |
| User's Location | 39879 |
| General (install/upgrade) | 40136 |

---

## Output Checklist

Before finishing:

- [ ] Jira query returned results and was validated
- [ ] Tickets filtered by done-category status
- [ ] Code analysis: PRs searched for all tickets via GitHub Enterprise
- [ ] Code analysis: file paths classified using directory-to-area tables
- [ ] Code analysis: diffs read for ambiguous paths (tiered strategy applied)
- [ ] Area mapping: code-derived areas used as primary signal
- [ ] Area mapping: Jira metadata used as fallback for unverified tickets only
- [ ] Infra signals scanned - warning banner included if any found, omitted if not
- [ ] Regression Scope table: every area has exactly one status with TestRail link
- [ ] Detail table: one row per ticket per affected area, only for Changed areas
- [ ] Discrepancies section: all mismatches, expansions, and unverified tickets listed (or section omitted if none)
- [ ] Jira links constructed for all MBNXT tickets
- [ ] Output saved to ~/claude/output/changelogs/mbnxt-{CURR}-vs-{PREV}.md
- [ ] Output is SHORT
