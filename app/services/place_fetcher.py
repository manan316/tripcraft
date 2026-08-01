"""
Place fetcher service — calls Overpass client and deduplicates results.

Deduplication strategy:
  1. By OSM ID (exact match)
  2. By name + proximity heuristic: places within 100m with >80% name similarity
     are considered duplicates (keeps the one with higher tag completeness).
"""

from difflib import SequenceMatcher
from app.clients.overpass import fetch_places as overpass_fetch
from app.clients.osrm import haversine_distance_km
from app.core.logging import get_logger

logger = get_logger("place_fetcher")


def _name_similarity(a: str, b: str) -> float:
    """Compute normalized string similarity between two place names."""
    return SequenceMatcher(None, a.lower().strip(), b.lower().strip()).ratio()


def _tag_count(place: dict) -> int:
    """Count descriptive tags on a place (proxy for data quality)."""
    tags = place.get("tags", {})
    descriptive_keys = ["name", "description", "opening_hours", "website", "wikipedia",
                        "wikidata", "phone", "addr:street", "image"]
    return sum(1 for k in descriptive_keys if k in tags)


def deduplicate_places(places: list[dict]) -> list[dict]:
    """
    Remove duplicate places by:
    1. Exact OSM ID match
    2. Name + proximity: <100m distance AND >80% name similarity
       → keeps the place with more descriptive tags.
    """
    # Step 1: dedupe by OSM ID
    seen_ids = set()
    unique = []
    for p in places:
        if p["osm_id"] not in seen_ids:
            seen_ids.add(p["osm_id"])
            unique.append(p)

    # Step 2: dedupe by name + proximity
    result = []
    removed_indices = set()

    for i, p1 in enumerate(unique):
        if i in removed_indices:
            continue

        for j in range(i + 1, len(unique)):
            if j in removed_indices:
                continue

            p2 = unique[j]
            dist_km = haversine_distance_km(p1["lat"], p1["lng"], p2["lat"], p2["lng"])

            if dist_km < 0.1:  # 100 meters
                sim = _name_similarity(p1["name"], p2["name"])
                if sim > 0.8:
                    # Keep the one with more tags
                    if _tag_count(p2) > _tag_count(p1):
                        removed_indices.add(i)
                        break
                    else:
                        removed_indices.add(j)

        if i not in removed_indices:
            result.append(p1)

    logger.info(
        "deduplicated_places",
        original=len(places),
        after_dedup=len(result),
        removed=len(places) - len(result),
    )
    return result


async def fetch_and_deduplicate_places(
    bbox: dict,
    center_lat: float,
    center_lng: float,
    categories: list[str] | None = None,
) -> list[dict]:
    """
    Fetch places from Overpass and deduplicate.

    Returns a clean list of place dicts ready for scoring.
    """
    raw_places = await overpass_fetch(bbox, center_lat, center_lng, categories)
    return deduplicate_places(raw_places)
