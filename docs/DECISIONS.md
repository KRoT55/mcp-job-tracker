# Decision log

## 001 — MCP SDK 2.x (`MCPServer`)
- The official SDK renamed FastMCP → MCPServer in 2.x. Pinned `mcp>=2.0`.

## 002 — Separate store and server
- `store.py` holds all rules (validation, duplicates, follow-up windows, funnel). `server.py` only formats text and maps errors. Unit tests hit the store; MCP tests hit the server; one stdio test runs the real process.

## 003 — Error mapping
- User mistakes raise `TrackerError` → wrapped into `ToolError` so the client receives a readable error result.
- Gotcha: `functools.wraps` sets `__wrapped__`, and the SDK then calls the original function, bypassing the wrapper. The wrapper copies name, doc and signature manually instead.

## 004 — Funnel from history
- "Reached interview" counts applications whose history contains that status, so later rejections don't erase progress.

## 005 — Sample data only in the demo chart
- The cover uses 12 fictional companies and says "sample data" on the chart. Real data stays local.
