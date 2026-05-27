---
name: plan
description: This skill should be used when the user wants to "plan contract testing between services", "map tickets for pact integration", "what needs to be done to add pact between X and Y", "which team does what for contract testing", "new pact integration plan", "contract testing roadmap for X and Y", "kickoff contract testing for service X". NOT for auditing an existing setup (use /pact:review), company-wide health reports (use /pact:health-report), live broker operations (use /pact:pact), or infrastructure changes (use /pact:infra).
allowed-tools: Read,Bash
user-invocable: true
argument-hint: <consumer-service> → <provider-service>, e.g. new-service → tpis
---

# Pact Integration Planning

Maps what needs to happen to stand up contract testing between one or more service pairs:
consumer/provider roles, required work per team, ticket breakdown by Nirvana step, and
milestone sequencing. Output is a markdown plan ready to paste into Jira or Confluence.

Follow phases in order, adapting scope to steps already complete. Never skip Phase 0; it prevents the most expensive mistakes.

---

## When to Use

✅ Planning a new consumer-to-provider integration from scratch
✅ Mapping ticket breakdown and milestone sequencing for Nirvana steps 1-8
✅ Aligning multiple teams (consumer, provider, QA) on roles and sequencing before work begins
✅ Discovering existing integration state before generating new tickets

❌ NOT for auditing an existing setup — use `/pact:review`
❌ NOT for company-wide health reports — use `/pact:health-report`
❌ NOT for live broker operations (publish, can-i-deploy, record-deployment) — use `/pact:pact`
❌ NOT for infrastructure changes — use `/pact:infra`

---

## Philosophy: Map Before Building

Contract testing integrations span 2-4 teams, 8 Nirvana steps, and 3-6 weeks. Without a shared
map upfront, teams create duplicate tickets, implement steps out of order, or discover halfway
through that the provider team has no context. This skill generates that map before anyone writes code.

**Think in edges, not services.** Every consumer→provider edge is an independent integration
with its own 8-step Nirvana journey. A service with two providers (e.g. GAPI calling both TPIS
and VIS) has two separate integration tracks, each with its own webhook, its own verification
CI, and its own gate. Conflating them produces plans that are impossible to assign and impossible
to track. Keep each edge as its own unit of work.

A complete plan does more than list tickets: it enables teams to start independently, unlock
parallel work where dependencies allow, and explore integration gaps that would otherwise stay
invisible until a deploy fails.

**The only question that matters at planning time**: for each edge, who calls whom?
Everything else — ticket owners, step sequence, dependencies — follows from that answer.

**The broker is the source of truth for integration state.** Local knowledge files
(`architecture.md`, `webhooks.md`) are point-in-time snapshots that go stale as new services
onboard and integrations progress without a plugin update. Always query the live broker to
determine whether a pair already has pacts, whether verification is running, and whether
environments are recorded. Use local files for team context (who owns the service) and
operational history (pitfalls, CI patterns) — not to determine current integration state.

**Adapt to what the user already knows.** If the user provides partial information (only service
names, no endpoint list), query the broker and `grpn` to fill in what is knowable before asking
follow-up questions. Reserve questions for what cannot be inferred. A plan with a few annotated
unknowns is more useful than no plan at all.

**QA tribe is the current owner** of steps 1-8 at your company. Each ticket in the plan is annotated
as QA-led for now, with a note that the future state is squad ownership: the consumer team
owns consumer-side steps (1-3), the provider team owns provider-side steps (4-6, 8), and both
teams own pipeline steps (7) for their own services.

---

## Prerequisites

| Requirement | Notes |
|---|---|
| Service names | User provides: canonical names as they should appear in the broker |
| `grpn` plugin | Required for automatic service discovery: team ownership, repo path, tech stack, and deploy method. Without it, the plan lacks team attribution and stack context. |
| VPN connected | For live broker checks (optional: verify no existing integration) |

**If `grpn` is not installed**, the plan degrades: team ownership, tech stack, and repo path cannot be resolved automatically. Prompt the user to install it before proceeding:

```bash
# Add the marketplace first (one-time setup)
/plugin marketplace add https://github.yourcompany.com/ai-foundry/claude-marketplace.git
/plugin install grpn@qa-marketplace
```

As a fallback, ask the user for repo path, team name, and tech stack. Do not fabricate platform-specific answers.

---

## Phase 0: Scope the Integration

Ask the user:

1. **Which services?** "Name the services you want to integrate with contract testing."
2. **What are the API interactions?** "List the endpoints the consumer calls on the provider. Format: `METHOD /path — purpose`. One per line."
3. **Who is the primary contact per service team?** (Optional — for assigning Jira tickets correctly.)

**Resolve service names against the broker before continuing.** Users often provide aliases
(TPIS, GAPI), abbreviations, or names with typos. The broker is the canonical registry:

```bash
# List all known pacticipants (no auth required)
curl -s http://pact-broker.yourcompany.com/pacticipants \
  | jq -r '._embedded.pacticipants[].name' | sort
```

- If the user's name matches exactly: proceed
- If no exact match: show the 3-5 closest names from the list and ask the user to confirm
- If VPN is unavailable: fall back to the aliases table in `knowledge/yourcompany-context/architecture.md`
  (TPIS → `third-party-inventory-service`, GAPI → `api-lazlo-sox`, etc.) and note that the
  canonical name should be confirmed when VPN is restored

---

## Phase 1: Service Discovery

### 1a — Check existing integration state at the broker

Query the broker directly. No auth required for read operations.

```bash
BROKER=http://pact-broker.yourcompany.com
CONSUMER=<consumer-name>
PROVIDER=<provider-name>

# Does a pact already exist for this pair?
curl -s -o /dev/null -w "%{http_code}" \
  "$BROKER/pacts/provider/$PROVIDER/consumer/$CONSUMER/latest"
# 200 = pacts exist, 404 = no pacts yet

# What is the current verification state?
curl -s "$BROKER/matrix?pacticipant[]=$CONSUMER&pacticipant[]=$PROVIDER&latestby=cvp" \
  | jq '.matrix[] | {consumer: .consumer.name, provider: .provider.name, success: .verificationResult.success}'

# Are environments recorded for either service? (required for deployedOrReleased)
curl -s "$BROKER/environments" | jq -r '._embedded.environments[].name'
```

Interpret the results:
- Pact exists + verification passing: most of Nirvana steps 1-3 are done; start plan from step 4
- Pact exists + no verification: step 3 is missing (provider state handlers or CI not wired)
- No pact: greenfield — all 10 tickets apply
- No environments recorded: record-deployment not yet set up for either service

### 1b — Team, repo, and stack via grpn

```
grpn:query service <service-name>
```

Returns: repo path, team, tech stack, deployment method. Use this for ticket ownership and
to determine which CI pattern applies (Deploybot vs GitHub native `deployment_status`).

**Fallback (if grpn not installed):** ask the user for repo path, team, and tech stack.

### 1c — Known pitfalls for this stack

Read `knowledge/yourcompany-context/pitfalls.md` to identify stack-specific gotchas that should
be annotated in tickets (e.g. Pact JVM 4.x auth property names for Java, missing headers,
fork PR secrets setting).

### 1d — Webhook health pre-check

For each consumer-provider pair, check whether a webhook already exists and is healthy:

```bash
curl -s http://pact-broker.yourcompany.com/webhooks \
  | jq -r '._links["pb:webhooks"][].href'
# For each webhook href, fetch details:
curl -s <href> | jq '{uuid: .uuid, consumer: .consumer.name, provider: .provider.name, enabled: .enabled}'
```

Interpret the results:
- Webhook exists and is enabled: check its last execution status (`/webhooks/<uuid>/execute` response or broker UI). Flag expired PATs (401) or payload issues (422) as blocking before plan starts.
- Webhook exists but disabled: note in plan — it must be re-enabled before integration goes live.
- No webhook for the pair: include a webhook creation ticket in Milestone 2 (this is the common case for new integrations).
- Global TEST webhook `_mhkYvACOI6JaGQEc_xZtQ` showing success: this fires for all pairs indiscriminately. Do NOT count it as a per-pair webhook. Always check the specific webhook UUID.

---

## Phase 2: Determine Roles

For each service pair, identify who is **consumer** (calls the API) and who is **provider** (serves it).

If roles are not obvious from the user's description, read `references/role-detection-guide.md`.

Output a role map before generating any tickets:

```
Consumer: <service-name> (<team>) [<stack>]
Provider: <service-name> (<team>) [<stack>]
Interactions to cover: <count> (<endpoint list from Phase 0>)
```

---

## Phase 3: Ticket Breakdown

Generate tickets grouped by team. Use the templates in `references/ticket-templates.md`.

### Ticket structure per Nirvana step

For each **new** integration pair (steps that are not already complete):

**Consumer team:**

| Step | Ticket title | Owner annotation |
|------|-------------|-----------------|
| 1 | Write consumer pact tests: `<consumer>` → `<provider>` | QA tribe (future: consumer team) |
| 2 | Publish pacts to broker with branch + SHA: `<consumer>` | QA tribe (future: consumer team) |
| 2 | Add `can-i-deploy` gate (non-blocking) to `<consumer>` CI | QA tribe (future: consumer team) |

**Provider team:**

| Step | Ticket title | Owner annotation |
|------|-------------|-----------------|
| 3 | Add provider state handlers for `<consumer>` interactions in `<provider>` | QA tribe (future: provider team) |
| 3 | Run and publish provider verification results in CI: `<provider>` | QA tribe (future: provider team) |

**QA tribe (always owns these):**

| Step | Ticket title | Notes |
|------|-------------|-------|
| 4 | Register webhook: `<consumer>` → `<provider>` at Pact Broker | Requires machine-user PAT; coordinate with infra |
| 7 | Wire `record-deployment` after deploy: `<consumer>` + `<provider>` | Both services |
| 8 | Configure `deployedOrReleased` selector + pending/WIP pacts: `<provider>` | After record-deployment in place |

**Gate promotion (separate ticket, after Nirvana steps 1-8 are stable):**

| Ticket | Owner |
|--------|-------|
| Promote `can-i-deploy` to blocking in `<consumer>` CI | QA tribe |

---

## Phase 4: Milestone Sequence

Output a dependency-aware milestone plan. Use this default sequence (adjust if any steps are already done):

```
Milestone 1 — Consumer foundation (Steps 1-2)
  Tickets: write tests, add CI publish, can-i-deploy (non-blocking)
  Unblocks: provider can now start verifying once a pact is published

Milestone 2 — Provider verification (Steps 3-4)
  Tickets: state handlers, CI verification, webhook registration
  Requires: at least one pact published to broker (Milestone 1) for state handlers
  Note on webhook: webhook creation is INDEPENDENT of publishVerificationResults being
    configured. The webhook only needs a valid PAT, a workflow_dispatch trigger in the
    provider repo, and the provider registered in the broker. It can and should be
    created early — ideally before provider CI is complete — so it is ready to fire
    when the first pact is published.
  Unblocks: can-i-deploy gate has real verification results to check

Milestone 3 — Deployment tracking (Steps 5-7)
  Tickets: record-deployment wired for both services
  Requires: webhook stable, verification results appearing in broker
  Unblocks: deployedOrReleased selector has version data to work with

Milestone 4 — Full automation (Step 8 + gate promotion)
  Tickets: deployedOrReleased selector, pending/WIP pacts, promote can-i-deploy to blocking
  Requires: Milestones 1-3 complete, break-glass procedure documented (QAT-481)
```

**Note on Milestone 4 (gate promotion):** do not create a gate-promotion ticket without flagging QAT-481. Promoting `can-i-deploy` to a hard gate without a documented break-glass procedure blocks emergency deployments. The gate promotion must be preceded by that alignment.

---

## Phase 5: Output

Produce the plan using the format in `references/plan-output-template.md`.

Key rules for the output:
- One table per milestone, one row per ticket
- Owner column: "QA tribe*" for transferable tickets, "QA tribe" for permanent ones
- Include the ownership footnote at the bottom of every plan
- "Known Risks" section: pull only the pitfalls from `knowledge/yourcompany-context/pitfalls.md` that are relevant to this specific stack and pair; skip unrelated ones
- For multiple pairs: produce one plan block per edge, then a combined milestone summary showing where the tracks converge (e.g. both pairs need gate promotion before Phase 6)
- Link relevant Confluence pages from `knowledge/yourcompany-context/confluence-refs.md` in the Known Risks or Notes columns where useful

---

## After Generating the Plan

Offer to create Jira tickets via Atlassian MCP:

> "Create Jira tickets in QAT for these milestones? (yes/no)"

If yes:
- Resolve current user with `atlassianUserInfo` and set as assignee
- Create one ticket per row using `createJiraIssue` (project: QAT)
- Include the owner annotation and milestone number in each ticket description
- Warn the user: the Team field (customfield_10001) cannot be set via API; fill it in manually after creation

If no: skip silently.

---

## Anti-Patterns

### Generating tickets without checking live broker state

**Symptom:** Plan includes tickets for steps already done (consumer tests written, pacts
published, verification running). Teams receive tickets for months-old completed work.

**Problem:** `architecture.md` is a snapshot written at a point in time. Every Nirvana
step completed since the last plugin update is invisible in that file. The broker has the live
truth: it knows exactly which pacts exist, whether verification is passing, and which environments
have recorded deployments.

**Solution:** Always run the Phase 1 broker queries before generating any ticket. If pacts exist, check the matrix for verification state and `/environments` for deployment records. Only generate tickets for steps that are genuinely missing.

---

### Treating a service name as invalid without checking the broker for close matches

**Symptom:** User writes "tpis" or "third-party-inventory" and the skill responds "service not
found" without checking whether a close match exists in the broker's pacticipant list.

**Problem:** Service names are long, hyphenated, and easy to mistype. A user who writes
"third-party-inventory" almost certainly means "third-party-inventory-service". Rejecting it
outright forces the user to know the exact canonical name from memory.

**Solution:** When a name does not match exactly, list all pacticipants from the broker and surface
the 3-5 closest names. Ask the user to confirm before continuing. Only ask for clarification
after showing candidates — do not ask in a vacuum.

---

### Assigning all tickets to QA tribe without annotating future ownership

**Symptom:** Every ticket says "QA tribe" with no mention of which squad will eventually own it.

**Problem:** Future ownership never materialises. QA tribe stays as permanent owner by default, which is not the target state.

**Solution:** Every ticket generated by this skill must include the future-ownership annotation. Not every team will action it immediately, but the expectation is on record.

---

### Planning consumer and provider in parallel from day one

**Symptom:** Consumer team writes tests, provider team starts adding state handlers, both submit PRs simultaneously. Consumer publishes an interaction the provider has no handler for. Verification fails on the first CI run.

**Problem:** Pact is consumer-driven. The consumer writes the contract first (Milestone 1). The provider cannot implement state handlers without knowing which states the consumer needs (from the generated pact file).

**Solution:** Milestone 2 (provider) starts after the first pact is published to the broker, not in parallel with Milestone 1. The dependency is explicit in the milestone plan.

---

### Skipping the webhook ticket

**Symptom:** Plan includes consumer tests, provider verification, and can-i-deploy, but not the webhook that connects them.

**Problem:** Without the webhook, provider CI is never triggered when a consumer publishes a new pact. Verification stays `unknown`. `can-i-deploy` passes silently while the contract is never actually verified.

**Solution:** A webhook ticket must always be in the plan for every new consumer-provider pair. It belongs in Milestone 2, before can-i-deploy gate promotion.

---

### Planning gate promotion without break-glass procedure

**Symptom:** Milestone 4 includes "promote can-i-deploy to blocking" with no mention of the break-glass procedure.

**Problem:** An unblocked emergency deploy becomes impossible if the gate is hard and there is no documented bypass. See pitfalls.md (QAT-481) and the break-glass discussion in the contract testing docs.

**Solution:** The gate-promotion ticket always includes: "Requires: break-glass procedure documented and team-aligned (ref: QAT-481)."

---

## Variation Guidance

Adapt the plan based on these dimensions. The phases are the same; the scope, emphasis, and
ticket count change.

**Greenfield vs brownfield**
- Greenfield (no Pact setup at all): all 10 tickets apply; emphasise Phase 0 orientation since the teams have no context
- Brownfield (partial setup): skip tickets for completed steps, start milestones at the first gap; query the broker matrix and `/environments` to identify exactly where each pair is — do not rely on `architecture.md` as it may be months out of date

**Single pair vs multiple pairs**
- Single pair: one plan block, straightforward milestone sequence
- Multiple pairs: one plan block per edge, then a combined milestone summary (see `references/plan-output-template.md`); consumer tests for multiple providers can share a single ticket if the test files live in the same repo

**Consumer-only service (no provider role)**
- All 10 tickets apply on the consumer side
- Provider-side milestones belong to separate plans owned by the receiving services
- Use judgment: if the user only asks about the consumer side, scope the plan accordingly and note that provider plans are separate

**Provider-only service (first consumer not yet known)**
- Skip Milestones 1-2 (no consumer exists yet); start at M2 with a placeholder: "consumer team TBD"
- M3 and M4 cannot proceed until a consumer publishes at least one pact
- Annotate the plan: "Start here once a consumer service commits to the integration"

**Bidirectional services (A calls B and B calls A)**
- Treat each direction as a separate edge: A→B and B→A are independent integrations
- Each edge has its own set of 10 tickets and its own milestone sequence
- Gate promotion is per-consumer: A promotes its own gate when A→B is stable, B promotes its own gate when B→A is stable

**Cross-stack integrations (e.g. Java consumer, Ruby provider)**
- Pact spec version compatibility matters: confirm the consumer and provider libraries are compatible before planning verification tickets
- Flag this in the plan if stacks differ; `knowledge/yourcompany-context/pitfalls.md` documents known cross-stack gotchas

**User provides minimal context**
- Use `grpn` and `architecture.md` to infer what is knowable; annotate inferred values clearly
- Ask only about what cannot be inferred (primary contact, endpoint list if not documented)
- Deliver a partial plan with `[TO CONFIRM]` annotations rather than blocking until everything is known

---

## Reference Files

- `references/plan-output-template.md` — markdown template for the plan output (Phase 5); includes single-pair and multi-pair formats
- `references/ticket-templates.md` — Jira ticket templates per Nirvana step (description, acceptance criteria, owner annotation)
- `references/role-detection-guide.md` — How to determine consumer vs provider when it is not obvious

## Knowledge Files

Read files in this order as each phase requires them:

**Phase 0-1 (name resolution and discovery):**
- Broker `/pacticipants` — canonical service names; use for fuzzy matching (primary, live)
- Broker `/pacts/provider/{p}/consumer/{c}/latest` — whether a pact pair exists (primary, live)
- Broker `/matrix` — current verification state per pair (primary, live)
- Broker `/environments` — deployed environment records (primary, live)
- `grpn:query service <name>` — team ownership, repo path, tech stack (primary, live)
- `knowledge/yourcompany-context/architecture.md` — alias table (TPIS, GAPI, etc.) when VPN is unavailable; do not use as primary integration state source
- `knowledge/yourcompany-context/pitfalls.md` — stack-specific gotchas to annotate in tickets

**Phase 3 (milestone sequence):**
- `knowledge/yourcompany-context/nirvana-flow.md` — full ASCII Nirvana flow diagram; use to verify milestone ordering and dependencies

**Phase 4 (ticket breakdown):**
- `knowledge/yourcompany-context/ci.md` — CI configuration per service: workflow structure, PACT_URL support, can-i-deploy status, gaps tracker
- `knowledge/yourcompany-context/webhooks.md` — webhook status per consumer-provider pair, PAT requirements, correct payload format; read before generating the webhook ticket to avoid duplicating a working webhook or repeating known failure patterns
- `knowledge/pact-broker-actions/record-deployment/action.yml` — actual GitHub Actions composite action; read when generating record-deployment tickets to give accurate usage instructions

**Phase 5 (output with links):**
- `knowledge/yourcompany-context/confluence-refs.md` — Confluence page URLs by topic; use to link internal docs in the plan output

## Where This Fits

| Skill | When to use |
|-------|------------|
| **`/pact:plan`** (this skill) | Plan a new contract testing integration: roles, tickets, milestones |
| **`/pact:scaffold`** | Generate working test files into a service repo |
| **`/pact:review`** | Audit an existing setup against the 10-dimension checklist |
| **`/pact:pact`** | Q&A, live broker operations, publish, can-i-deploy, record deployment |
| **`/pact:health-report`** | Company-wide picture: all participants, Nirvana scores, trend history |
| **`/pact:infra`** | Broker infrastructure: secrets rotation, deployment, config changes |
