# pact

Contract tests at your company catch breaking changes before they reach production. This plugin is the operational layer: eight skills covering the full contract testing lifecycle from zero to Pact Nirvana, including integration planning, developer Q&A, per-service audit, company-wide health reporting, and pact-broker infrastructure maintenance.

## What this plugin helps you achieve

Contract testing at your company follows the [Pact Nirvana](https://docs.pact.io/pact_nirvana) maturity model — an 8-step journey from writing the first consumer test to having a fully automated, deployment-safe contract gate. The diagram below shows the complete flow:

```mermaid
flowchart TD
    subgraph CON["Consumer"]
        direction TB
        c1([PR opened]) --> c2
        c2[Run consumer pact tests] --> c3
        c3["Publish pacts\n--branch + --version SHA"] --> c4
        c4{"can-i-deploy\nto staging?"}
        c4 -- "verified" --> c5
        c4 -. "retrying\n--retry-while-unknown=30" .-> c4
        c5([Merge PR]) --> c6
        c6[Deploy to staging] --> c7
        c7[record-deployment staging]
    end

    subgraph BRK["Pact Broker (pact-broker.yourcompany.com)"]
        direction TB
        b1[("pacts stored")]
        b2[/"webhook fired\non contract change"/]
        b3[("verification results")]
        b4[("deployment records")]
    end

    subgraph PRO["Provider"]
        direction TB
        p1([PR opened]) --> p2
        p2["Verify pacts\nconsumerVersionSelectors:\nmainBranch + deployedOrReleased"] --> p3
        p3["Publish results\nsoft gate to hard gate"] --> p4
        p4([Merge PR]) --> p5
        p5[Deploy to staging] --> p6
        p6[record-deployment staging]

        pw1(["workflow_dispatch\nPact Broker webhook"]) --> pw2
        pw2["Verify PACT_URL\ntargeted verification"] --> pw3
        pw3[Publish result]
    end

    c3 -- "pact published" --> b1
    b1 --> b2
    b2 -- "POST /dispatches" --> pw1
    pw3 -- "result stored" --> b3
    p3 -- "result stored" --> b3
    b3 -- "matrix check" --> c4
    c7 -- "deploy tracked" --> b4
    p6 -- "deploy tracked" --> b4
    b4 -. "feeds deployedOrReleased" .-> p2

    classDef testStep     fill:#dbeafe,stroke:#1d4ed8,color:#1e3a8a
    classDef publishStep  fill:#e0e7ff,stroke:#4f46e5,color:#312e81
    classDef verifyStep   fill:#dcfce7,stroke:#15803d,color:#14532d
    classDef deployStep   fill:#ffedd5,stroke:#c2410c,color:#7c2d12
    classDef recordStep   fill:#ccfbf1,stroke:#0d9488,color:#134e4a
    classDef gateDecision fill:#fef3c7,stroke:#d97706,color:#92400e
    classDef webhookNode  fill:#fae8ff,stroke:#9333ea,color:#581c87
    classDef brokerData   fill:#fef9c3,stroke:#a16207,color:#78350f
    classDef brokerAction fill:#fed7aa,stroke:#c2410c,color:#7c2d12
    classDef terminalNode fill:#0f172a,stroke:#334155,color:#f1f5f9

    class c1,c5,p1,p4 terminalNode
    class c2 testStep
    class c3,p3,pw3 publishStep
    class c4 gateDecision
    class c6,p5 deployStep
    class c7,p6 recordStep
    class p2,pw2 verifyStep
    class pw1 webhookNode
    class b1,b3,b4 brokerData
    class b2 brokerAction

    style CON fill:#eff6ff,stroke:#3b82f6,color:#1e3a8a
    style PRO fill:#f0fdf4,stroke:#16a34a,color:#14532d
    style BRK fill:#fefce8,stroke:#ca8a04,color:#78350f
```

The 8 Nirvana steps and which skill covers each:

| Step | Who | What | Skill |
|------|-----|------|-------|
| 1 | Consumer | Write consumer pact tests, generate pact files | `/pact:scaffold`, `/pact:pact` |
| 2 | Consumer | Publish pacts with `--branch` and `--version SHA` | `/pact:scaffold`, `/pact:pact` |
| 3 | Provider | Verify consumer pacts in CI, publish results | `/pact:scaffold`, `/pact:pact` |
| 4 | Both | Webhook: consumer publish triggers provider verification | `/pact:scaffold`, `/pact:pact` |
| 5 | Both | `can-i-deploy` gate active — pipeline cannot merge without it | `/pact:review` |
| 6 | Both | Deploy to staging after gate passes | `/pact:review` |
| 7 | Both | `record-deployment` after every deploy | `/pact:review`, `/pact:pact` |
| 8 | Provider | `{ deployedOrReleased: true }` in `consumerVersionSelectors` + pending/WIP pacts | `/pact:review` |

Use `/pact:review` to audit where a service currently sits in this journey.

> **Diagram source:** [`assets/nirvana-flow.mmd`](assets/nirvana-flow.mmd) — single source of truth.
> To generate a PNG for Confluence or presentations: `bash scripts/generate-diagram.sh`.
> When the flow changes, see [SOURCES.md](SOURCES.md) for the full update steps.

## Installation

```bash
/plugin install pact@qa-team
```

## Skills

| Skill | Command | When to use |
|-------|---------|-------------|
| [`help`](skills/help/SKILL.md) | `/pact:help` | Starting point: navigate to the right skill for any contract testing task |
| [`plan`](skills/plan/SKILL.md) | `/pact:plan` | Plan a new contract testing integration: determine consumer/provider roles, generate Jira ticket breakdown per Nirvana step, produce a milestone roadmap with dependencies |
| [`assess`](skills/assess/SKILL.md) | `/pact:assess` | Pre-implementation readiness assessment: detect stack and pact library version, map to compatibility matrix, report which Nirvana steps are achievable |
| [`scaffold`](skills/scaffold/SKILL.md) | `/pact:scaffold` | Generate consumer/provider test boilerplate into a service repo based on its stack and Nirvana target |
| [`pact`](skills/pact/SKILL.md) | `/pact:pact` | Developer entry point: Q&A, concepts, onboarding guidance, publish pacts, can-i-deploy, record deployment, webhooks |
| [`review`](skills/review/SKILL.md) | `/pact:review` | Formal audit of a single service's contract testing setup: 10-dimension checklist + Nirvana progress, read-only, produces a report |
| [`health-report`](skills/health-report/SKILL.md) | `/pact:health-report` | Company-wide HTML report: all participants, verification status, can-i-deploy blocks, environment matrix, gap analysis, Nirvana scores |
| [`infra`](skills/infra/SKILL.md) | `/pact:infra` | Pact-broker infrastructure maintenance: secrets rotation, deployment, config changes, incident response, Kibana log queries |

## Environment

- **Pact Broker:** `http://pact-broker.yourcompany.com` (VPN required for write ops; open for reads)
- **Auth:** 1Password vault "B2B/Backend QA Squad" via `op run`
- **Docker image:** `docker.yourcompany.com/pactfoundation/pact-cli`
- **Internal docs:** [BE Contract Testing Index](https://yourcompany.atlassian.net/wiki/spaces/QAT/pages/82289262779/BE+Contract+testing+-+Index)
- **Plugin docs:** [Pact Plugin for Claude Code](https://yourcompany.atlassian.net/wiki/spaces/QAT/pages/82707841031/Pact+Plugin+for+Claude+Code)
- **Kibana:** [Pact Broker dashboard](https://stable-kibana-unified.us-central1.logging.stable.gcp.yourcompanydev.com/app/dashboards#/view/597842dc-b77f-4b38-9d73-8bf0651a6c7b?_g=())

## Typical flow

```
/pact:help            ← not sure where to start? find the right skill
/pact:assess          ← check stack and library version before scaffolding
/pact:plan            ← starting a new integration? map roles, tickets, and milestones first
/pact:scaffold        ← generate test boilerplate into a service repo
/pact:pact            ← ask questions, understand context, run day-to-day operations
/pact:review          ← formal audit before onboarding or after troubleshooting
/pact:health-report   ← get the big picture across all company services
/pact:infra           ← maintain the pact-broker deployment
```

## Prerequisites

### grpn plugin (required for automatic service discovery)

The `grpn` plugin is the live knowledge layer for Your company's platform. `/pact:plan` and `/pact:scaffold` require it for automatic service discovery: team ownership, repo path, tech stack, and deployment method. Without it, these skills ask for manual input instead of resolving platform details automatically.

```bash
# Add the marketplace first (one-time setup)
/plugin marketplace add https://github.yourcompany.com/ai-foundry/claude-marketplace.git

# Then install grpn
/plugin install grpn@qa-marketplace
```

Plugin repository: [ai-foundry/claude-marketplace](https://github.yourcompany.com/ai-foundry/claude-marketplace)

Without `grpn`, core contract testing functionality (Q&A, operations, audit, health report) still works. Skills that depend on it (`/pact:plan`, `/pact:scaffold`, `/pact:review`) fall back to asking for manual input.

### Other prerequisites by skill

| Requirement | `help` | `assess` | `plan` | `scaffold` | `pact` | `review` | `health-report` | `infra` |
|-------------|:------:|:--------:|:------:|:----------:|:------:|:--------:|:---------------:|:-------:|
| VPN | — | — | optional | — | ✅ (operations only) | optional (D8 only) | ✅ required | ✅ required |
| `op` CLI | — | — | — | optional (local runs) | ✅ (operations only) | — | optional | ✅ |
| `grpn` plugin | — | optional | ✅ required | ✅ required | — | ✅ recommended | — | optional |
| `gh` CLI (GHE) | — | — | — | — | — | — | optional (gap analysis) | — |
| `python3` + `jinja2` | — | — | — | — | — | — | ✅ | — |
| Docker | — | — | — | — | ✅ (operations only) | — | — | — |
| kubectl (optional) | — | — | — | — | — | — | — | optional |
| Atlassian MCP | — | — | optional (Jira) | — | — | — | optional | — |
| `mvn` | — | — | — | ✅ Java only | — | — | — | — |
| `bundle` | — | — | — | ✅ Ruby only | — | — | — | — |
| Node.js + npm | — | — | — | ✅ Node.js only | — | — | — | — |

## Keeping the plugin up to date

See [`SOURCES.md`](SOURCES.md) for the full update workflow — knowledge base refresh, diagram regeneration, Confluence sync, and version bump. That file is the single reference for plugin maintainers.

## Enforcement

Three layers ensure this plugin is used when contract testing work begins, even when developers don't remember to invoke it manually.

### Layer 1: grpn routing rule

When merged, the companion PR in `QA/claude-marketplace` adds a routing block to `plugins/grpn/CLAUDE.md` that activates when contract testing keywords appear in a task:
- Keywords: `pact`, `contract testing`, `pact-broker`, `can-i-deploy`, QAT-* tickets about contract testing
- Effect: Claude routes to the `/pact:*` skills or `@pact-specialist` automatically

Until that PR is merged, invoke `/pact:help` manually to find the right skill.

### Layer 2: CLAUDE.md template for adopting teams

Copy `plugins/pact/templates/CLAUDE.md` to your service repo's `.claude/CLAUDE.md` (or append to an existing file). This triggers the plugin whenever Claude is asked to work on that repo and the context matches contract testing.

### Layer 3: @pact-specialist agent

The agent is loaded from `plugins/pact/agents/pact-specialist.md`. It reads all files in `knowledge/yourcompany-context/` on every invocation, guaranteeing current YourCompany knowledge is applied to every autonomous task.

Use `@pact-specialist` for: multi-step CI diagnosis, cross-repo audits, PR review, batch `.claude/pact-context.md` generation.
