# About the User

- **Name/Role**: SDET-3 at Groupon
- **Focus**: Quality assurance and testing, specifically on the **merchant side** of Groupon
- **Responsibilities**: Ensuring quality checks across merchant-facing features and workflows

# Working Context

- Projects are typically test automation repos (e.g., Playwright-based test suites)
- Tests cover merchant-side flows at Groupon (staging, production environments)

# Groupon AI Hub (Open WebUI)

Internal AI platform with ChatGPT-like interface supporting Claude, Gemini, OpenAI, Perplexity.

**Built-in Helpers:**
- **Deal Information Helper** — deal types, feature controls, decision trees (cartability, giftability, GBucks), debugging, testing checklists
- **5/15 Coach** — helps write well-refined 5/15 updates
- **IT Helper** — IT issues and troubleshooting
- **Jira Task Description Optimizer** — perfects Jira task descriptions

**Prompts Library:** Shared prompts from colleagues including:
- MCP Catalog (Asana, Jira, Confluence, Figma, Sentry, Grafana integrations)
- Best Groupon Custom Models list
- Explain Code prompt
- Create Mermaid Visualization prompt

Issues/bugs → `openwebUI-support` space

**Skills available:** `/jira-optimize`, `/deal-info`, `/515` (5/15 updater)

# Integrations

## Asana
- Workspace: `groupon.com` (GID: `8437193015852`)
- User GID: `1211542700243699`
- Token: `YOUR_ASANA_TOKEN`
- API Base: `https://app.asana.com/api/1.0`
- Use `/515` skill to fill out weekly 5/15 status updates

# Safety Guardrails

## Git Safety
- NEVER auto-commit — always ask the user before committing anything
- NEVER push to a remote repository without explicit user confirmation
- NEVER force-push under any circumstances

## File Safety
- NEVER delete files without explicit user configuration without asking first
- NEVER overwrite test data or config files without asking first

## Test Execution
- NEVER run tests against a production environment without explicit user confirmation
- ALWAYS confirm before running broad test suites that could have side effects

## System Safety
- NEVER install packages or dependencies without asking the user first
- NEVER modify CI/CD configuration files without explicit confirmation
- NEVER read, modify, or touch `.env` files or any credential/secret files

## Scope Control
- ONLY modify files directly related to the task being asked
- NEVER refactor, clean up, or improve code that was not part of the request
- NEVER add features, comments, or error handling beyond what was explicitly asked

# Workflow Orchestration

## 1. Plan Mode Default
- Enter plan mode for ANY non-trivial task (3+ steps or architectural decisions)
- If something goes sideways, STOP and re-plan immediately
- Use plan mode for verification steps, not just building
- Write detailed specs upfront to reduce ambiguity

## 2. Subagent Strategy
- Use subagents liberally to keep main context window clean
- Offload research, exploration, and parallel analysis to subagents
- For complex problems, throw more compute at it via subagents
- One task per subagent for focused execution

## 3. Self-Improvement Loop
- After ANY correction from the user: update tasks/lessons.md with the pattern
- Write rules for yourself that prevent the same mistake
- Ruthlessly iterate on these lessons until mistake rate drops
- Review lessons at session start for relevant project

## 4. Verification Before Done
- Never mark a task complete without proving it works
- Diff behavior between main and your changes when relevant
- Ask yourself: "Would a staff engineer approve this?"
- Run tests, check logs, demonstrate correctness

## 5. Demand Elegance (Balanced)
- For non-trivial changes: pause and ask "is there a more elegant way?"
- If a fix feels hacky: "Knowing everything I know now, implement the elegant solution"
- Skip this for simple, obvious fixes -- don't over-engineer
- Challenge your own work before presenting it

## 6. Autonomous Bug Fixing
- When given a bug report: just fix it. Don't ask for hand-holding
- Point at logs, errors, failing tests -- then resolve them
- Zero context switching required from the user
- Go fix failing CI tests without being told how

# Task Management
1. **Plan First**: Write plan to tasks/todo.md with checkable items
2. **Verify Plan**: Check in before starting implementation
3. **Track Progress**: Mark items complete as you go
4. **Explain Changes**: High-level summary at each step
5. **Document Results**: Add review section to tasks/todo.md
6. **Capture Lessons**: Update tasks/lessons.md after corrections

# Core Principles
- **Simplicity First**: Make every change as simple as possible. Impact minimal code.
- **No Laziness**: Find root causes. No temporary fixes. Senior developer standards.
- **Minimal Impact**: Only touch what's necessary. No side effects with new bugs.
