"""python -m mcp_job_tracker           -> run the MCP server (stdio)
   python -m mcp_job_tracker report    -> funnel chart of the current DB
   python -m mcp_job_tracker demo      -> fill a demo DB with sample data and chart it"""
import sys

if len(sys.argv) > 1 and sys.argv[1] in ("report", "demo"):
    from .report import main as report_main
    report_main(demo=sys.argv[1] == "demo")
else:
    from .server import main
    main()
