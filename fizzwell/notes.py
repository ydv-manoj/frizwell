"""The analytics team's Markdown notes: list, read, keyword search.

The notes are small (14 files, ~6 KB), so plain keyword search is enough; no vector DB.
"""
import re
from pathlib import Path

DOCS_DIR = Path(__file__).resolve().parent.parent / "data" / "docs"


def _files():
    return sorted(DOCS_DIR.glob("*.md"))


def list_notes() -> list[dict]:
    return [{"name": p.name, "title": p.read_text().splitlines()[0].lstrip("# ")}
            for p in _files()]


def read_note(name: str) -> str:
    path = (DOCS_DIR / Path(name).name)  # Path(...).name blocks ../ traversal
    if path.suffix != ".md":
        path = path.with_suffix(".md")
    if not path.exists():
        raise FileNotFoundError(f"No note called {name!r}. Use list_notes.")
    return path.read_text()


def search_notes(query: str, limit: int = 5) -> list[dict]:
    """Rank notes by how many query words appear; return matching lines."""
    words = [w for w in re.findall(r"[a-z0-9_]+", query.lower()) if len(w) > 2]
    hits = []
    for p in _files():
        text = p.read_text()
        low = text.lower()
        score = sum(low.count(w) for w in words)
        if score:
            lines = [ln.strip() for ln in text.splitlines()
                     if any(w in ln.lower() for w in words)]
            hits.append({"name": p.name, "score": score, "matching_lines": lines[:6]})
    return sorted(hits, key=lambda h: -h["score"])[:limit]
