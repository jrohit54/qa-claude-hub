# Memory Setup - Question Bank

This file is read by the memory-setup skill during Phase 1 (Interview). Questions are asked one at a time, conversationally - not read verbatim. Use conversational judgment to evaluate preconditions (e.g., "a couple" of projects counts as more than one).

---

## Core Questions (always ask, in order)

### Q1: Role & Usage
**Ask:** "What's your role, and what do you mainly use Claude Code for?"
**Purpose:** Determines complexity of setup and what kind of knowledge they accumulate.
**Recommendation mapping:**
- Developer writing code daily -> CLAUDE.md with coding preferences section
- QA/tester -> CLAUDE.md with testing workflow section
- Manager/lead using Claude for docs/reports -> CLAUDE.md with communication preferences + output directory
- Mixed usage -> CLAUDE.md with multiple sections

### Q2: Project Scope
**Ask:** "How many repos or projects do you actively work in with Claude?"
**Purpose:** Single-project users need minimal structure. Multi-project users benefit from global config and reference files.
**Recommendation mapping:**
- Single project -> CLAUDE.md is sufficient, no reference files needed
- 2-3 projects -> CLAUDE.md + consider reference files for shared context
- 4+ projects -> CLAUDE.md + reference files + on-demand triggers in CLAUDE.md
**Unlocks:** If more than 1 project, ask Q5 (Cross-project context)

### Q3: Generated Output
**Ask:** "Does Claude generate documents or reports for you - specs, changelogs, summaries, anything like that?"
**Purpose:** Determines if they need output routing to a dedicated directory.
**Recommendation mapping:**
- No output -> Skip output directory
- Occasional output -> Mention output directory as optional, they can add later
- Regular output -> Recommend dedicated output directory (e.g., ~/claude/output/)
**Unlocks:** If yes, ask Q6 (Output location)

### Q4: Session Continuity Pain
**Ask:** "What's your biggest frustration with Claude across sessions? Does it forget things you wish it remembered?"
**Purpose:** Identifies what the memory system needs to solve for them. Validates that the setup will address real pain.
**Recommendation mapping:**
- "It forgets my preferences" -> Emphasize CLAUDE.md preferences section
- "It doesn't know my project context" -> Emphasize per-project memory
- "I repeat the same context across repos" -> Emphasize reference files
- "No real frustration" -> Keep setup minimal, they can grow into it
- "It forgets what we were working on" -> Mention per-project memory and that Claude's built-in memory handles this

---

## Conditional Questions

### Q5: Cross-Project Context
**Precondition:** Q2 answer indicates more than 1 project
**Ask:** "Is there shared context you need across projects - team info, domain terminology, processes?"
**Purpose:** Determines need for reference files with on-demand triggers in CLAUDE.md.
**Recommendation mapping:**
- Yes, specific topics named -> Create reference files for each (up to 3), add on-demand trigger rules in CLAUDE.md
- Vaguely yes -> Create one reference file as an example, explain how to add more
- No -> Skip reference files

### Q6: Output Location
**Precondition:** Q3 answer indicates Claude generates output
**Ask:** "Where does that output end up now? Is that working for you?"
**Purpose:** Determines if they need a dedicated output directory.
**Recommendation mapping:**
- "It goes wherever, it's messy" -> Recommend ~/claude/output/ with a CLAUDE.md rule to route output there
- "I have a system that works" -> Don't change it, just note the preference in CLAUDE.md
- "I don't know where it goes" -> Recommend ~/claude/output/
