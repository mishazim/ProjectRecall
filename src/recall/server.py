"""MCP server over stdio. It opens no network port; only the launching client can query it."""
from mcp.server.mcpserver import MCPServer

from . import config
from .embed import embed
from .search import search
from .store import connect

mcp = MCPServer("project-recall")


def _con():
    return connect(config.load().db_path)


@mcp.tool()
def search_notes(query: str, k: int = 6, project: str | None = None) -> str:
    """Search the user's own project notes, READMEs and design docs.

    Use for questions about past decisions, fixes, plans or status in the user's
    projects. `project` limits the search to one source name from list_projects.
    """
    con = _con()
    note = ""
    try:
        hits = search(con, query, k, "hybrid", project, embed)
    except OSError:
        # Ollama is not running: keyword search still works.
        hits = search(con, query, k, "bm25", project)
        note = "(embedding model unavailable; keyword search only)\n\n"
    if not hits:
        return note + "No matching notes."
    return note + "\n\n---\n\n".join(
        f"[{h.source}] {h.path}:{h.line}\n{h.heading}\n\n{h.text}" for h in hits)


@mcp.tool()
def list_projects() -> str:
    """List the indexed project sources and how much of each is indexed."""
    rows = _con().execute(
        "SELECT source, COUNT(DISTINCT file_id), COUNT(*) FROM chunks GROUP BY source ORDER BY source").fetchall()
    return "\n".join(f"{s}: {f} files, {c} chunks" for s, f, c in rows) or "Index is empty."


if __name__ == "__main__":
    mcp.run()
