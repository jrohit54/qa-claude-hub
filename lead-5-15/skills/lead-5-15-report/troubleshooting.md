# 5/15 Troubleshooting

Reference this file when encountering errors during data gathering.

| Issue | Fix |
|-------|-----|
| Tempo returns 401 | Token expired - regenerate in Jira -> Tempo -> API Integration, update `~/.env` |
| No Tempo worklogs found | Check date format is `YYYY-MM-DD`; verify token is for the right Jira instance |
| Tempo returns 1000+ results | Pagination needed - check `metadata.next` and fetch subsequent pages |
| Google Calendar/Drive returns no results | Google Workspace MCP may need re-auth - run `npx google-workspace-mcp accounts add work` |
| Google Workspace MCP unavailable | Skip calendar/transcript steps, use Tempo calendar-sourced entries as uncovered events, ask user for context |
| Asana MCP errors | Check MCP server configuration; token may need refresh |
| Asana parent task returns no subtasks | Verify the parent task GID in `5-15-config.md` is still correct |
| Team member 5/15 has empty notes | Check task comments/stories - some members post content there instead |
| Team member 5/15 looks like last week | Stale clone from auto-creation - flag to user, don't use |
| Draft sounds off | Re-read voice examples from `5-15-config.md` and re-draft matching that tone |
| Config file missing | Run `/lead-5-15-setup` to generate it |
