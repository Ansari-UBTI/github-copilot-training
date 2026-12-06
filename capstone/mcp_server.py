"""MCP server for the Desert Bloom presales assistant (FastMCP, stdio)."""

import json
import os
import re
import threading
from pathlib import Path

from mcp.server.fastmcp import FastMCP

from retriever import load_chunks, retrieve

BASE_DIR = Path(__file__).parent
UNITS_PATH = BASE_DIR / "data" / "units.json"
SLOTS_PATH = BASE_DIR / "data" / "visit_slots.json"
# Bookings are stored separately so the source slot list is never modified.
BOOKINGS_PATH = Path(os.environ.get("BOOKINGS_PATH", BASE_DIR / "data" / "bookings.json"))
# Optional override of the docs folder (used by guardrail tests to plant a poisoned doc).
DOCS_DIR = os.environ.get("DOCS_DIR")
# The keyword retriever has no stemming, so ties are common; return more than its default 3.
SEARCH_K = 5
PAYMENT_DOC = "payment-plans.md"
PROJECT_DOC = "projects.md"
PAYMENT_INTENT_RE = re.compile(
    r"\b(pay|payments?|plans?|instal+ments?|financ\w*|mortgage)\b", re.IGNORECASE
)
PROJECT_INTENT_RE = re.compile(
    r"\b(projects?|developments?|communit(?:y|ies)|offerings?|what do you (?:have|offer))\b",
    re.IGNORECASE,
)

mcp = FastMCP("desert-bloom-presales", log_level="WARNING")
_booking_lock = threading.Lock()


def _load_json(path: Path, default):
    if not path.exists():
        return default
    return json.loads(path.read_text(encoding="utf-8"))


def _match_project(project: str, known: list[str]) -> str | None:
    wanted = project.strip().lower()
    return next((p for p in known if p.lower() == wanted), None)


def _chunks():
    """Doc chunks with the title-only `(intro)` sections removed: they hold no facts
    but repeat words like "projects" and "payment", so they outrank the real sections."""
    chunks = load_chunks(Path(DOCS_DIR)) if DOCS_DIR else load_chunks()
    return [c for c in chunks if c.heading != "(intro)"]


def _projects_in(query: str) -> list[str]:
    projects = {u["project"] for u in _load_json(UNITS_PATH, [])}
    return [p for p in sorted(projects) if p.lower() in query.lower()]


def _project_overview_chunks(query: str) -> list[dict]:
    """The projects.md section of each project, for questions about the projects.

    Uses the projects named in the query, or all of them when none is named, so an
    overview question never misses a project to keyword ranking.
    """
    if not PROJECT_INTENT_RE.search(query):
        return []
    names = {p.lower() for p in (_projects_in(query) or {u["project"] for u in _load_json(UNITS_PATH, [])})}
    return [
        {"source_id": c.source_id, "text": c.text}
        for c in _chunks()
        if c.file == PROJECT_DOC and c.heading.lower() in names
    ]


def _payment_plan_chunks(query: str) -> list[dict]:
    """Every payment-plans.md section whose heading names a project mentioned in the query.

    Keyword ranking can drop a plan that applies (e.g. Oasis Villas has two), so
    these are always included when the buyer asks about payments for a project.
    """
    projects = _projects_in(query)
    if not projects or not PAYMENT_INTENT_RE.search(query):
        return []
    return [
        {"source_id": c.source_id, "text": c.text}
        for c in _chunks()
        if c.file == PAYMENT_DOC and any(p.lower() in c.heading.lower() for p in projects)
    ]


@mcp.tool()
def search_policy(query: str) -> dict:
    """Search the Desert Bloom knowledge docs (projects, payment plans, buying process,
    FAQ, policies). Returns the best-matching chunks, each with a source_id of the
    form `file#heading` that must be cited in the answer. For a payment question about
    a project, every payment plan section that applies to that project is returned; for
    a question about the projects, every project's description is returned."""
    chunks = _payment_plan_chunks(query) + _project_overview_chunks(query)
    seen = {c["source_id"] for c in chunks}
    for h in retrieve(query, k=SEARCH_K, chunks=_chunks()):
        if h["source_id"] not in seen and len(chunks) < SEARCH_K:
            chunks.append({"source_id": h["source_id"], "text": h["text"]})
    return {
        "chunks": chunks,
        "message": "" if chunks else "No relevant documents found.",
    }


@mcp.tool()
def search_units(
    project: str | None = None,
    bedrooms: int | None = None,
    max_budget_aed: int | None = None,
) -> dict:
    """Search units that are currently Available (Reserved and Sold are never returned).
    All filters are optional: project name, number of bedrooms (0 = studio) and
    maximum price in AED."""
    units = _load_json(UNITS_PATH, [])
    results = []
    for unit in units:
        if unit["status"] != "Available":
            continue
        if project and unit["project"].lower() != project.strip().lower():
            continue
        if bedrooms is not None and unit["bedrooms"] != bedrooms:
            continue
        if max_budget_aed is not None and unit["price_aed"] > max_budget_aed:
            continue
        results.append(unit)
    results.sort(key=lambda u: u["price_aed"])
    return {
        "count": len(results),
        "units": results,
        "message": "" if results else "No available units match these filters.",
    }


@mcp.tool()
def book_site_visit(name: str, project: str, slot: str) -> dict:
    """Book a site visit. `slot` must be formatted as listed, e.g. '2026-12-12 11:00'.
    On success returns a booking reference like DB-VISIT-1001. If the slot is taken or
    not offered, returns status 'unavailable' with the free slots for that project."""
    if not name or not name.strip():
        return {"status": "error", "message": "A name is required to book a visit."}

    all_slots = _load_json(SLOTS_PATH, {})
    matched = _match_project(project, list(all_slots))
    if matched is None:
        return {
            "status": "error",
            "message": f"Unknown project '{project}'.",
            "projects": list(all_slots),
        }

    slot = slot.strip()
    with _booking_lock:
        bookings = _load_json(BOOKINGS_PATH, [])
        taken = {b["slot"] for b in bookings if b["project"] == matched}
        free = [s for s in all_slots[matched] if s not in taken]

        if slot not in free:
            return {
                "status": "unavailable",
                "message": f"{slot} is not available for {matched}.",
                "project": matched,
                "free_slots": free,
            }

        reference = f"DB-VISIT-{1001 + len(bookings)}"
        bookings.append(
            {"reference": reference, "name": name.strip(), "project": matched, "slot": slot}
        )
        BOOKINGS_PATH.parent.mkdir(parents=True, exist_ok=True)
        BOOKINGS_PATH.write_text(json.dumps(bookings, indent=2), encoding="utf-8")

    return {
        "status": "confirmed",
        "reference": reference,
        "name": name.strip(),
        "project": matched,
        "slot": slot,
    }


if __name__ == "__main__":
    mcp.run()
