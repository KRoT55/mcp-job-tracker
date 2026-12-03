<p align="center"><img src="reports/figures/cover.png" width="100%" alt="mcp-job-tracker: job search funnel (sample data)"></p>

# mcp-job-tracker

> An MCP server that turns Claude into your job-search assistant:
> *"I applied to Northwind for ML Engineer today"* · *"who haven't I heard back from?"* · *"how's my funnel?"*

![python](https://img.shields.io/badge/python-3.10+-0aac23?style=flat-square&labelColor=07110a) ![tests](https://img.shields.io/badge/tests-9_passing-0aac23?style=flat-square&labelColor=07110a) ![mcp](https://img.shields.io/badge/MCP-SDK_2.x-0aac23?style=flat-square&labelColor=07110a&logo=modelcontextprotocol&logoColor=39ff88) ![portfolio](https://img.shields.io/badge/%3EK55-portfolio-39ff88?style=flat-square&labelColor=07110a)

**Part of:** [KRoT55 portfolio](https://github.com/KRoT55) · **Known issues:** [ISSUES.md](ISSUES.md)

---

## 🎯 Goal
Job searches die in spreadsheets: nobody updates them, follow-ups get forgotten. Talking is easier than
typing into cells. This server gives Claude a small set of well-defined tools over a local SQLite
database, so the tracker is updated in conversation and nothing leaves your machine.

## 🧩 Task
- **Input:** natural-language requests in Claude Desktop (or any MCP client).
- **Output:** an MCP server with 8 tools: add, update status, next step, note, list/search, history,
  follow-ups, funnel stats — plus a funnel chart.
- **Success metric:** works end-to-end over stdio exactly like Claude Desktop runs it (tested);
  bad input comes back as a clear message Claude can act on, never a crash.

## 🛠 Implementation
```
Claude Desktop ──stdio/MCP──► server.py (MCPServer, 8 tools, instructions)
                                 │  TrackerError → ToolError (readable)
                                 ▼
                              store.py ──► SQLite: applications + events (full history)
                                 │
                              report.py ──► funnel chart (pstyle)
```

| Tool | What Claude can do |
|---|---|
| `add_application` | start tracking (duplicate check, date defaults to today) |
| `update_status` | wishlist → applied → screening → interview → offer / rejected / withdrawn, with note and date |
| `set_next_step` | "send take-home by Friday" |
| `add_note` | interview impressions, contacts |
| `list_applications` | filter by status or text |
| `application_history` | full timeline of one application |
| `follow_ups` | active and silent for N days, or a next step is due |
| `pipeline_stats` | counts, funnel, response rate |

## 🤔 Why this way
| Decision | Alternatives | Why |
|---|---|---|
| Official MCP Python SDK (2.x `MCPServer`) | raw JSON-RPC, other frameworks | typed tools from function signatures, stdio transport that Claude Desktop expects |
| SQLite, one local file | Notion/Sheets API | private by default, zero setup, real queries (funnel, silence windows) |
| Store layer separate from MCP layer | logic inside tool functions | every rule is unit-tested without a client; the MCP layer is 80 lines of wrappers |
| Events table (history) | status column only | the funnel counts applications that *ever* reached a stage, even if later rejected |
| Explicit `ToolError` for bad input | let exceptions bubble | Claude gets "Unknown status 'ghosted'. Use one of …" and corrects itself instead of failing |
| Server instructions | none | tells the model to search before adding and never invent dates or companies |

## 📊 Results
- 9 tests: storage rules, funnel maths, follow-up windows, the MCP tool surface, readable errors,
  and a **real stdio round-trip** with a subprocess (the same way Claude Desktop launches it).
- `python -m mcp_job_tracker demo` builds the cover chart from **sample data** (12 fictional companies);
  `python -m mcp_job_tracker report` charts your real tracker.

## 🚀 Run it
```bash
git clone https://github.com/KRoT55/mcp-job-tracker && cd mcp-job-tracker
python -m venv .venv && .venv\Scripts\activate
pip install -r requirements.txt && pip install -e .
pytest -q
```
Then add the server to Claude Desktop → Settings → Developer → Edit config
(see [`claude_desktop_config.example.json`](claude_desktop_config.example.json)), restart Claude and ask:
*"Track my application to Hooli for Data Scientist, applied today."*

## 🔭 Next steps
- Import from a CSV / existing spreadsheet.
- Reminders: a weekly "follow-ups" digest.
- Resource endpoint with the funnel chart so Claude can show it inline.

## 💡 What I learned
- Good MCP tools are small, typed and forgiving; the description *is* the prompt.
- The SDK moved fast (FastMCP → MCPServer in 2.x, decorator wrapping rules) — pin versions.
- Testing over real stdio catches what unit tests can't (env vars, module entry point, error mapping).

---
<sub>Charts styled with [pstyle](https://github.com/KRoT55/pstyle) · built by <a href="https://github.com/KRoT55">KRoT55</a></sub>
