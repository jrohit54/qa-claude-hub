# memory-setup

An interactive Claude Code skill that guides you through setting up a memory structure tailored to how you work. Designed for people who haven't configured Claude Code's memory and don't know where to start.

## Installation

First, add the QA Tribe marketplace (one-time):

```bash
/plugin marketplace add git@github.yourcompany.com:QA/claude-skills.git
```

Then install the plugin:

```bash
/plugin install memory-setup@qa-team
```

## Usage

In any Claude Code session, run:

```bash
/memory-setup
```

Claude will:
- Scan your current setup (automatic, no input needed)
- Ask you 4-6 questions about how you work (one at a time)
- Propose a personalized memory structure
- Create the files after you approve

## What you get

Depending on your answers, the skill sets up some or all of:

- **`~/.claude/CLAUDE.md`** - Global preferences file loaded in every session. Starts with placeholder sections you fill in over time as you discover your preferences.
- **`~/claude/reference/`** - On-demand context files (team info, domain knowledge) that load only when relevant.
- **`~/claude/output/`** - Dedicated directory for Claude-generated documents and reports.

The skill keeps things minimal. You can always expand later.

## Inspiration: An advanced memory system

Once you've used the basics for a while, you may want a more sophisticated setup. Here's what a mature 4-tier system can look like:

**Tier 1 - Global preferences (`~/.claude/CLAUDE.md`)**
Universal preferences loaded in every session: communication style, formatting rules, workflow habits. Also contains routing rules that tell Claude where to save new knowledge, and on-demand trigger rules that load reference files when relevant topics come up.

**Tier 2 - Reference files (`~/claude/reference/`)**
Factual context that applies across projects but doesn't need to load every session. Examples: team structure, domain terminology, tool-specific notes. CLAUDE.md trigger rules load these automatically when you mention related topics (e.g., mentioning a team member loads the team structure file).

**Tier 3 - Skill-embedded rules**
Domain knowledge that lives inside the skills that use it. For example, a weekly report skill contains the rules for how reports should be formatted, what data sources to pull from, and where to save output. This keeps skill behavior self-contained.

**Tier 4 - Per-project memory**
Project-specific technical knowledge managed by Claude Code's built-in memory system. Each project's memory stays isolated and loads only when you're working in that project.

**Bonus patterns:**
- **Output routing** - A CLAUDE.md rule directing all generated files to a dedicated directory, keeping project repos clean
- **Topic parking** - /park and /continue skills for bookmarking work-in-progress across sessions and projects
- **Memory routing table** - Rules in CLAUDE.md that classify new knowledge and route it to the right tier automatically
- **Session-end triage** - A /bye skill that reviews what was learned and catches misrouted memories

None of this is required. Start with what the skill gives you and grow into what you need.
