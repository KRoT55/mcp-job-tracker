# mcp-job-tracker — issues

| # | Status | Problem | Next action |
|---|---|---|---|
| 1 | open | Not yet tried inside Claude Desktop on the PC (tested via a real stdio client in Claude's sandbox). | Add to `claude_desktop_config.json`, restart Claude, run the 3 example prompts. |
| 2 | open | Funnel counts "applied" from current statuses + history; withdrawn-before-screening edge cases not covered by a test. | Add a test for withdrawn/rejected-at-applied. |
| 3 | open | No import from existing spreadsheets. | `import_csv` tool. |
| 4 | open | Cover is a static PNG of sample data. | Optional animated GIF of a Claude conversation driving the tracker. |
| 5 | done | `functools.wraps` made the SDK bypass the error wrapper. | Manual signature copy; covered by tests. |
