---
name: park
description: Bookmark the current topic for later - saves context to ~/claude/parked/ for cross-project resumption
user_invocable: true
args: Optional topic label as free text
---

# Park Topic

You are bookmarking the current work so the user can resume it in a future session.

## Steps

1. **Determine topic label**: If the user provided a label (e.g. `/park testrail optimization`), use it. Otherwise, suggest a brief label based on the conversation context and ask the user to confirm or adjust.

2. **Generate filename**: Convert the label to a filename: lowercase, hyphenated, max ~5 words. Examples:
   - "TestRail scenario optimization" -> `testrail-scenario-optimization.md`
   - "AI agent carousel fix" -> `ai-agent-carousel-fix.md`
   - "memory consolidation" -> `memory-consolidation.md`

3. **Gather context**: Review the conversation and identify:
   - Where we left off (specific enough to resume without re-reading the full conversation)
   - Next steps (what remains to be done)
   - Key decisions made so far (anything expensive to re-derive)

4. **Get the session ID**: Read the current session metadata. The session ID is available from the conversation context.

5. **Write the parked file** to `~/claude/parked/<filename>`:

   ```markdown
   # [Topic Title]
   **Parked**: YYYY-MM-DD
   **Project**: [current working directory]
   **Session**: [session-id]

   ## Where we left off
   - [specific state of work]

   ## Next steps
   - [ ] [remaining work items]

   ## Key decisions so far
   - [important decisions that would be costly to re-derive]
   ```

6. **Confirm to the user**:

   ```text
   Parked: <filename-without-extension>
   Resume later with: /continue <keyword>
   ```

## Key Rules
- The "Where we left off" section must be specific enough to resume without re-reading the full conversation
- The "Key decisions" section captures anything that would be expensive to re-derive
- The session ID enables `claude --resume <session-id>` for full conversation context if needed
- If invoked during `/bye`, the park file is created before the session ends
- Never overwrite an existing parked file without asking - suggest a different name or ask to replace
