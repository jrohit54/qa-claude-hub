# Memory Setup Audit

You are scanning this user's Claude Code environment to understand what memory structure they already have. This is a read-only audit - do NOT modify anything.

## What to scan

1. **Global CLAUDE.md**: Check if `~/.claude/CLAUDE.md` exists. If it does, read it and note how many populated sections it has (a section = a markdown heading with content under it).

2. **Project memories**: Scan `~/.claude/projects/` for subdirectories. In each, check for `MEMORY.md` or other `.md` files. Count how many projects have memory files.

3. **Skills directory**: Check if `~/.claude/skills/` exists. If it does, count how many skills are present (subdirectories or .md files).

4. **Output directory**: Check if `~/claude/output/` or any similar output directory exists.

5. **Other common locations**: Check for `~/claude/`, `~/claude/reference/`, `~/claude/parked/`.

## Classification

Based on what you find, classify the overall state:

- **Clean slate**: No global CLAUDE.md AND no project memory files
- **Minimal setup**: Some memory files exist (e.g., a CLAUDE.md with a few lines, or one project memory) but no organized structure
- **Established setup**: Global CLAUDE.md exists with at least two populated sections AND project memory exists for at least one project AND a skills directory exists

## Report format

Return EXACTLY this format, filling in the brackets:

```
## Audit Results
- Global CLAUDE.md: [exists (N sections) / missing]
- Project memories: [N projects with memory files] [list paths if any]
- Skills directory: [exists (N skills) / missing]
- Output directory: [exists at PATH / missing]
- Other directories: [list any found, or "none"]
- Overall: [clean slate / minimal setup / established setup]
```

Do not add commentary beyond the report. Do not modify any files.
