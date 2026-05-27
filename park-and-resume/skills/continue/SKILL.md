---
name: continue
description: Resume a parked topic - lists or fuzzy-matches bookmarks from ~/claude/parked/
user_invocable: true
args: Optional topic keyword to fuzzy-match
---

# Continue Parked Topic

You are resuming work on a previously parked topic.

## Steps

1. **List or match topics**:

   **If no argument provided** (`/continue`): List all files in `~/claude/parked/` (excluding the `done/` subdirectory). For each file, read the first few lines to extract the title, parked date, and project. Present as:

   ```text
   Parked topics:
   1. testrail-scenario-optimization (2026-03-14, ~/projects/qa-automation)
   2. api-test-refactor (2026-03-13, ~/projects/e2e-tests)

   Pick a number or type a keyword to filter.
   ```

   If no parked topics exist, say: "No parked topics found. Nothing to resume."

   **If argument provided** (e.g. `/continue testrail`): Fuzzy-match the keyword against filenames in `~/claude/parked/`. If exactly one match, use it. If multiple matches, list them and ask user to pick. If no match, say so and list all available topics.

2. **Read the bookmark file**: Read the full content of the selected parked file.

3. **Present the context**:

   ```text
   Resuming: [Topic Title]
   Parked: [date] from [project path]
   Session: [session-id] (available for full context if needed)

   Where we left off:
   - [state items]

   Next steps:
   - [ ] [remaining items]

   Key decisions:
   - [decisions]

   Ready to pick up? Or want me to load the full original session first?
   ```

4. **If user wants full context**: Suggest running `claude --resume <session-id>` in a new terminal, or offer to read key sections from the session JSONL file at `~/.claude/projects/<project-encoded>/<session-id>.jsonl`.

5. **Proceed with work**: Once the user confirms, continue working on the topic using the loaded context.

6. **On completion**: When the work is finished (user confirms or the next steps are all done), move the parked file to the done directory with the completion date appended:

   ```bash
   mv ~/claude/parked/<filename>.md ~/claude/parked/done/<filename>-done-YYYY-MM-DD.md
   ```

   Example: `testrail-scenario-optimization.md` -> `testrail-scenario-optimization-done-2026-03-14.md`

   Confirm: "Topic completed and archived."

## Key Rules
- Never delete a parked file - always move to `done/` on completion
- The parked file is the primary context source - don't spend time searching all memory unless the user asks for deeper context
- If the user is in a different project than where the topic was parked, that's fine - the bookmark is cross-project by design
