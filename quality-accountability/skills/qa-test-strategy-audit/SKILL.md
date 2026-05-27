---
name: qa-test-strategy-audit
description: Audit a repository's test strategy — inventory all test levels, classify every test file, detect visual regression and component tests within Storybook stories, and produce a distribution report compared to industry reference models. Use when reviewing test maturity, onboarding to a repo, or when leadership asks about test coverage quality. Trigger phrases — "audit test strategy", "test health check", "what tests do we have", "assess test coverage", "test maturity review", "test level inventory"
user-invocable: true
argument-hint: One or more repository names or paths to audit (e.g. next-pwa-app)
---

# QA Test Strategy Audit

Scans a repository to produce a **Test Level Inventory & Distribution Report** — the primary deliverable. Every test file is classified by level, Storybook stories are analyzed for visual regression (Happo) and component tests (play functions), and the distribution is compared against industry reference models.

**Invocation:** `/qa-test-strategy-audit`

---

## What This Produces

Three sections:

### 1. Repository Summary Card
Project type, total/test file counts, test level counts per level, frameworks detected, stories breakdown (visual regression vs component tests — only for frontend projects), missing levels per the Test Level Decision Tree.

### 2. Test Level Inventory Table
Every test level found with file count and pyramid tier (Base/Middle/Top). Frontend-only levels (Component Test, Visual Regression) are hidden for backend projects. Storybook stories are subcategorized into:
- **Visual Regression** — stories with `happo: true` in parameters
- **Component Tests** — stories with Storybook `play:` functions
- **Stories (documentation)** — stories without play or happo (not counted in pyramid)

### 3. Distribution Bar Chart
Stacked bar showing Base / Middle / Top tier percentages compared to:
- **Google Test Pyramid** (Wacker, 2015): 70% unit / 20% integration / 10% E2E
- **Google SWE Book** (O'Reilly, 2020): 80% small / 15% medium / 5% large

---

## Test Levels Recognized

| Level | Display Name | Tier | Detection |
|---|---|---|---|
| `unit` | Unit | Base | `.test.*`, `.spec.*`, `__tests__/`, `*Test.java`, `*_spec.rb` |
| `component_test` | Component Test | Middle | `.stories.tsx` with `play:` function |
| `visual_regression` | Visual Regression | Middle | `.stories.tsx` with `happo: true` |
| `api` | API | Middle | `/api/*.test.*`, `*.api.test.*` |
| `contract` | Contract | Middle | Pact files (`*PactIT.java`, `/contracts/`, `.pact.`) |
| `e2e_web` | E2E Web | Top | `/e2e-web/`, `/web-e2e/`, Playwright E2E, BDD `.feature` files |
| `e2e_mobile_wdio` | E2E Mobile | Top | `/e2e-mobile/`, Appium/WebdriverIO, BDD `.feature` with mobile context |
| `e2e_mobile_detox` | UI Mobile | Top | Detox `.ui.test.ts`, `/ui-tests/` |
| `performance` | Performance | Supplementary | k6 files (`/k6/*.test.js`) |

**BDD `.feature` files** are folded into E2E Web or E2E Mobile — BDD is an abstraction layer over Playwright/WDIO, not a separate test level.

**Stories without play or happo** are shown in the inventory but excluded from the pyramid distribution — they are component documentation, not tests.

---

## Missing Level Analysis

Missing levels are identified by matching the project type against the **Test Level Decision Tree**:

| Project Type | Required | Recommended | Nice to Have |
|---|---|---|---|
| **Frontend** | Unit, Stories, E2E Web | Component Tests (play fn), Visual Regression (Happo) | API, Contract |
| **Mobile (RN)** | Unit | E2E Mobile (WDIO) and/or UI Mobile (Detox) | Stories |
| **Backend (Java)** | Unit | API (JUnit/Spring MockMvc/REST Assured) | Contract (Pact) |
| **Backend (Ruby)** | Unit | API (RSpec request specs) | Contract (Pact) |
| **Backend (Node.js)** | Unit | API (Supertest) | Contract |
| **Monorepo** | Unit | API | Contract, E2E Web |

Context matters: Merchant Center has mobile E2E tests because it's a PWA — the native Android/iOS wrapper apps are in separate repositories.

---

## How to Run

### Interactive (Claude Code skill)
```
/qa-test-strategy-audit
```
The skill will ask for the repository and run the audit interactively.

### Script (batch mode)
```bash
cd skills/qa-test-strategy-audit/scripts

# Single repo
python3 audit_repo.py --repo Mobile-Next/next-pwa-app \
  --github-base-url https://github.yourcompany.com \
  --output output/audit_next-pwa-app.json

# Generate HTML report from one or more JSON files
python3 generate_audit_report.py output/audit_*.json \
  --output output/test_strategy_audit_report.html
```

### Prerequisites
- GitHub CLI (`gh`) authenticated for github.com
- For GHE repos: `gh auth login --hostname github.yourcompany.com` (requires VPN)

---

## Industry References

| Reference | Source | Key Insight |
|---|---|---|
| **Google Test Pyramid** | Wacker, Google Testing Blog, 2015 | 70% unit / 20% integration / 10% E2E |
| **Google SWE Book** | O'Reilly, 2020 (Ch. 11) | 80% small / 15% medium / 5% large; tests classified by size |

---

## Constraints

- Never fabricates data — if a level isn't found, it reports 0
- Story analysis uses GitHub search code API for batch detection of `happo: true` and `play:` (2 API calls instead of N) — falls back to individual file reads if search API is unavailable
- BDD `.feature` files are counted as E2E (web or mobile), not as a separate level
- The distribution chart excludes plain stories (no play/happo) from the pyramid
- Missing levels are matched against the Test Level Decision Tree per project type
- Frontend-only levels (Component Test, Visual Regression) show N/A for backend projects — no false recommendations
- Contract test detection uses word-boundary matching to avoid false positives (e.g. `CompactDealCard` will not match as a Pact contract test)
- Project type detection uses file count thresholds (10+ files) to distinguish real stacks from utility scripts
- Monorepo detection considers apps/packages directory structure alongside multi-stack indicators
- Large frontend codebases with low visual regression coverage (<10% of stories with happo) get a recommendation even if Happo is technically configured
- Compatible with Python 3.9+

---

## Where This Fits

- **`/qa-project-report`** — measures per-engineer PR quality over time; this audit measures the repo's structural test health
- **Test Level Decision Tree** — defines what levels are expected per project type; this audit checks actual state against those expectations
- **Quality Accountability Model** — Stage 2 (PR Standards) references test levels; this audit provides the baseline inventory
