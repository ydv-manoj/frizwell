"""MCP server exposing Fizzwell data + notes as read-only tools (stdio).

Run standalone:  python -m fizzwell.mcp_server
Also usable from any MCP client (Claude Desktop, Claude Code, Gemini CLI).
"""
import json

from mcp.server.mcpserver import MCPServer

from fizzwell import db, notes

server = MCPServer(
    name="fizzwell",
    instructions="Read-only access to Fizzwell's SQLite warehouse and analytics notes.",
)


def _json(obj) -> str:
    return json.dumps(obj, default=str, separators=(",", ":"))  # compact: fewer tokens


@server.tool(structured_output=False)
def describe_schema() -> str:
    """Return every table's CREATE statement with row counts and the data's date range."""
    return db.describe_schema()


@server.tool(structured_output=False)
def run_sql(query: str) -> str:
    """Run ONE read-only SQLite SELECT (CTEs and window functions are fine) against fizzwell.db.
    Returns JSON {columns, rows, row_count, truncated}; at most 100 rows, so aggregate in SQL.
    Any write (INSERT/UPDATE/DELETE/DDL/PRAGMA/ATTACH) is rejected."""
    try:
        return _json(db.run_select(query))
    except Exception as e:  # return the error to the model so it can fix its SQL
        return _json({"error": f"{type(e).__name__}: {e}"})


@server.tool(structured_output=False)
def list_notes() -> str:
    """List the analytics team's notes (file name + title)."""
    return _json(notes.list_notes())


@server.tool(structured_output=False)
def read_note(name: str) -> str:
    """Return the full Markdown text of one note, e.g. 'metric-definitions.md'."""
    try:
        return notes.read_note(name)
    except FileNotFoundError as e:
        return _json({"error": str(e)})


@server.tool(structured_output=False)
def search_notes(query: str) -> str:
    """Keyword search across all notes; returns best-matching notes and their matching lines."""
    return _json(notes.search_notes(query))


if __name__ == "__main__":
    server.run()
