"""MCP server for the Desert Bloom presales assistant (FastMCP, stdio)."""

import json
import os
import threading
from pathlib import Path

from mcp.server.fastmcp import FastMCP

from retriever import retrieve

BASE_DIR = Path(__file__).parent
UNITS_PATH = BASE_DIR / "data" / "units.json"
SLOTS_PATH = BASE_DIR / "data" / "visit_slots.json"
# Bookings are stored separately so the source slot list is never modified.
BOOKINGS_PATH = Path(os.environ.get("BOOKINGS_PATH", BASE_DIR / "data" / "bookings.json"))
# The keyword retriever has no stemming, so ties are common; return more than its default 3.
SEARCH_K = 5

mcp = FastMCP("desert-bloom-presales")
_booking_lock = threading.Lock()


def _load_json(path: Path, default):
    if not path.exists():
        return default
    return json.loads(path.read_text(encoding="utf-8"))


def _match_project(project: str, known: list[str]) -> str | None:
    wanted = project.strip().lower()
    return next((p for p in known if p.lower() == wanted), None)


@mcp.tool()
def search_policy(query: str) -> dict:
    """Search the Desert Bloom knowledge docs (projects, payment plans, buying process,
    FAQ, policies). Returns the best-matching chunks, each with a source_id of the
    form `file#heading` that must be cited in the answer."""
    hits = retrieve(query, k=SEARCH_K)
    return {
        "chunks": [{"source_id": h["source_id"], "text": h["text"]} for h in hits],
        "message": "" if hits else "No relevant documents found.",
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
