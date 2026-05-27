---
name: help
description: Discovery index for the pact@qa-team plugin. Invoke when unsure which skill to use. Routes to the right skill based on what you want to do. Does not contain knowledge — it routes to skills that do. NOT for contract testing operations or Q&A (use /pact:pact), per-service audits (use /pact:review), broker infrastructure (use /pact:infra), or company-wide health (use /pact:health-report) — this skill routes only, it does not act.
allowed-tools: Read
user-invocable: true
---

# /pact:help — Pact Plugin Discovery Index

## When to Use

✅ When you don't know which skill to invoke for your current task
✅ When starting a new contract testing session without a clear goal
✅ When handing this plugin to someone unfamiliar with the skill set

❌ NOT for contract testing operations (publish, can-i-deploy, record-deployment) — use `/pact:pact`
❌ NOT for auditing a specific service's setup — use `/pact:review`
❌ NOT for generating test files — use `/pact:scaffold`
❌ NOT for company-wide health reporting — use `/pact:health-report`
❌ NOT for broker infrastructure changes — use `/pact:infra`

---

## Philosophy: Navigate Before Acting

Running the wrong skill produces wrong output. `/pact:review` on a greenfield service generates
9 ❌s that are expected gaps, not actionable findings. `/pact:health-report` for a single-service
question costs a full HTML generation for a 30-second answer. Two minutes with this skill saves
ten minutes of cleanup.

**The shibboleth for this skill**: experienced users start with the task ("what do I want to
achieve?") and let the routing table pick the skill. Inexperienced users start with the skill name
they remember and get stuck when the output doesn't match. Use this skill to choose, then leave
it — do not ask it to act.

---

## Anti-Patterns

### Invoking the wrong skill and expecting useful output

**Symptom**: Running `/pact:review` on a service with no pact tests yet, or `/pact:health-report`
when the question is about one specific service's gaps.
**Problem**: Each skill has a specific scope. The wrong skill produces misleading output.
`/pact:review` on a greenfield service generates 9 ❌s that are expected, not gaps worth filing
tickets for. `/pact:health-report` for a single question runs a multi-minute pipeline. The wrong
skill also pollutes the session context with irrelevant detail.
**Solution**: Answer questions 1-7 below to identify the right skill first. The 30-second routing
check prevents the cost of running the wrong skill and interpreting its output.

### Asking help to perform an operation instead of route

**Symptom**: Prompting `/pact:help` to "publish the pacts" or "check can-i-deploy" — expecting
it to act.
**Problem**: This skill is read-only and contains no operational knowledge. It cannot run
pact commands, read broker state, or generate files. Asking it to act produces no output and
wastes the invocation slot.
**Solution**: Use this skill to decide WHICH skill to run, then invoke that skill. For operations,
the answer is always `/pact:pact`. For generation, `/pact:scaffold`. For audits, `/pact:review`.

---

Not sure where to start? Answer the question that matches your situation.

---

## What do you want to do?

**1. I'm starting from scratch — new service, no pact tests yet**
→ Run `/pact:assess` first to understand what your stack can achieve.
→ Then run `/pact:scaffold` to generate consumer tests, provider tests, and CI config.

**2. My service already has pact tests — I want to know how healthy they are**
→ Run `/pact:review` for a single-service dimension-by-dimension audit.
→ Run `/pact:health-report` for the full QA tribe view (all services, Nirvana scores, can-i-deploy status).

**3. I want to understand what Nirvana step my stack can reach**
→ Run `/pact:assess` — it reads your Gemfile.lock / pom.xml / package.json and tells you the ceiling.

**4. I need to publish pacts, run can-i-deploy, record a deployment, or manage webhooks**
→ Use `/pact:pact` for operational commands (interactive, with you at the controls).
→ Or use `/pact:infra` for infrastructure-level operations (broker admin, webhook creation).

**5. I'm setting up the Pact Broker infrastructure itself (Kubernetes, monitoring, alerting)**
→ Use `/pact:infra`.

**6. I want someone to do the work autonomously — diagnose a failure, audit multiple services, review a PR**
→ Use `@pact-specialist`. Give it a task and it will run commands, read files, and return results.

**7. I want to plan a contract testing onboarding project (tickets, milestones, team roles)**
→ Use `/pact:plan`.

---

## Skill map

| Skill | Invoke | Best for |
|-------|--------|----------|
| **Help** (this) | `/pact:help` | Finding the right skill |
| **Assess** | `/pact:assess` | Stack readiness check before scaffolding |
| **Scaffold** | `/pact:scaffold` | Generate test files + CI config for a new service |
| **Review** | `/pact:review` | Audit an existing service's contract test setup |
| **Health Report** | `/pact:health-report` | Full tribe view: all services, Nirvana scores, can-i-deploy |
| **Pact** | `/pact:pact` | Operational commands: publish, can-i-deploy, record-deployment, webhooks |
| **Infra** | `/pact:infra` | Pact Broker infrastructure: Kubernetes, monitoring, alerting |
| **Plan** | `/pact:plan` | Project planning: tickets, milestones, team roles for onboarding |
| **@pact-specialist** | `@pact-specialist` | Autonomous multi-step tasks: diagnosis, cross-repo audits, PR review |

---

## Quick-start paths

### New service — zero to Pact Nirvana

```text
/pact:assess → know your ceiling
/pact:scaffold → generate files
/pact:pact (publish) → publish first pacts
/pact:review → audit the setup
@pact-specialist → autonomous ongoing maintenance
```

### Existing service with gaps

```text
/pact:review → identify what's missing
/pact:assess → check if gaps are achievable on your stack
/pact:pact → run operations to close gaps (webhooks, record-deployment)
```

### CI failure — pact-related

```text
@pact-specialist → "diagnose why pact:verify is failing in CI for service X"
/pact:pact → check can-i-deploy status, list pending pacts
```

### Full tribe health check

```text
/pact:health-report → generate HTML report with Nirvana scores for all services
```

---

## Need something not listed?

For YourCompany engineering questions beyond contract testing (service architecture, Confluence docs, API contracts, Jira), use the `grpn` or `grpn-eng` plugins.

For anything unclear, describe what you're trying to accomplish and the skill will route from context.
