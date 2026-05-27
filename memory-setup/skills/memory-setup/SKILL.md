---
name: memory-setup
description: Interactive guide to set up a Claude Code memory structure tailored to how you work - designed for beginners who don't know where to start
user_invocable: true
---

# Memory Setup

An interactive skill that helps you set up a meaningful Claude Code memory structure. It audits what you have, asks questions about how you work, proposes a plan, and implements it after your approval.

**Target audience:** If you haven't set up any memory structure and don't know where to start, this is for you.

---

## Phase 0: Audit

Before asking anything, dispatch a subagent to scan the user's current setup.

**Action:** Use the Agent tool with `subagent_type: Explore`. Read the file `audit-prompt.md` (in this skill's directory) and pass its full content as the agent prompt.

**After the audit returns:**

Check the "Overall" classification in the report:

- **Clean slate** or **Minimal setup**: Continue to Phase 1. Briefly tell the user what was found:
  > "I took a quick look at your current Claude Code setup. [You don't have any memory structure yet / You have a few things scattered around but no organized structure]. Let me ask a few questions to understand how you work, then I'll propose a setup that fits."

- **Established setup**: Offer to exit:
  > "Looks like you already have a solid structure in place - a global CLAUDE.md, project memories, and skills. This skill is designed for getting started from scratch, so you may not need it. Want to continue anyway, or are you good?"

  If they want to continue, proceed. If not, exit gracefully.

---

## Phase 1: Interview

Read `question-bank.md` (in this skill's directory) to load the question pool.

**Rules:**
- Ask one question at a time
- Wait for the user's response before asking the next question
- Use conversational judgment to evaluate preconditions for conditional questions
- Keep it natural - don't read questions verbatim, adapt the wording to the conversation flow
- Track answers mentally to inform Phase 2

Ask all core questions (Q1-Q4) in order. Then ask applicable conditional questions (Q5-Q6) based on answers.

After all questions are answered, acknowledge and transition:
> "Got it. Let me put together a setup plan based on what you've told me."

---

## Phase 2: Plan

Based on the audit results and interview answers, generate a personalized setup plan. Present it as a clear markdown summary.

**Plan structure:**

```
## Your Memory Setup Plan

Based on what you told me, here's what I recommend:

### Directory Structure
[List directories to create, if any]

### Global Preferences (CLAUDE.md)
[Describe what sections the CLAUDE.md will have]
[Include placeholder examples they'll fill in over time]

### Reference Files (if applicable)
[List reference files to create and what they're for]
[Include on-demand trigger rules for CLAUDE.md]

### Output Directory (if applicable)
[Describe output routing setup]

### What you can add later
[List optional features they can grow into]
```

**Constraints:**
- Create at most: one CLAUDE.md, one output directory, up to three reference files
- If needs suggest more, recommend starting with top priorities and expanding later
- Don't overwhelm - keep the plan approachable

**Ask for approval:**
> "Here's the plan. Want me to go ahead and create everything, or would you like to adjust anything first?"

Wait for approval before proceeding.

---

## Phase 3: Implement

After the user approves the plan, create the files.

**File conflict rule:** Never overwrite existing files. If a file already exists (found during audit), present the proposed content and ask whether to merge or replace.

**Create the CLAUDE.md at `~/.claude/CLAUDE.md`:**
- Include a comment at the top explaining what this file is
- Add sections based on the plan (preferences placeholder, output routing rule, on-demand triggers)
- Include guidance comments like `<!-- Add your preferences below as you discover them -->`

**Create reference files (if planned) at `~/claude/reference/`:**
- Create the directory if it doesn't exist
- Create each reference file with a short header explaining its purpose
- Add corresponding on-demand trigger rules to CLAUDE.md

**Create output directory (if planned) at `~/claude/output/`:**
- Create the directory
- Add output routing rule to CLAUDE.md

**After implementation, confirm:**

```
## Setup Complete

Created:
- [list each file/directory created]

## What to do next
- **Preferences fill in naturally.** As you work with Claude and discover preferences
  (formatting, tone, workflow habits), tell Claude to "remember this" or add them
  to your CLAUDE.md directly.
- **Per-project memory is automatic.** Claude Code saves project-specific knowledge
  to per-project memory by default. Your global CLAUDE.md sits on top of this.
- **Reference files are on-demand.** They only load when you mention relevant topics,
  keeping your context clean.
- **Re-run anytime.** If your needs change, you can run /memory-setup again.
```

---

## Quick Reference

| Issue | Fix |
|---|---|
| CLAUDE.md not loading in a repo | Verify `~/.claude/CLAUDE.md` exists (note the dot in `.claude`) |
| Reference files not loading | Check that CLAUDE.md has the on-demand trigger rule for that file |
| Want to add more reference files later | Create the file in `~/claude/reference/`, add a trigger rule in CLAUDE.md |
| Want to restructure | Re-run `/memory-setup` or manually edit the files |
