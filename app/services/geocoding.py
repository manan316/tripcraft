"""
Geocoding service — wraps the Nominatim client and handles disambiguation logic.
"""

from app.clients.nominatim import geocode as nominatim_geocode
from app.core.logging import get_logger

logger = get_logger("geocoding_service")


async def resolve_destination(query: str, lat: float | None = None, lng: float | None = None, bbox: dict | None = None) -> dict:
    """
    Resolve a destination query to coordinates + bounding box.

    If lat/lng/bbox are pre-provided (from disambiguation), uses those directly.
    Otherwise, calls Nominatim and handles ambiguous results.

    Returns:
        {
            "resolved": True/False,
            "destination_name": str,
            "lat": float,
            "lng": float,
            "bbox": {"south": ..., "north": ..., "west": ..., "east": ...},
            "candidates": [...] (only if ambiguous)
        }
    """
    # If coordinates were pre-resolved via disambiguation, use them directly
    if lat is not None and lng is not None and bbox is not None:
        logger.info("destination_pre_resolved", query=query, lat=lat, lng=lng)
        return {
            "resolved": True,
            "destination_name": query,
            "lat": lat,
            "lng": lng,
            "bbox": bbox,
        }

    # Geocode via Nominatim
    result = await nominatim_geocode(query)

    if "error" in result and result.get("candidates") is not None and len(result["candidates"]) == 0:
        logger.warning("destination_not_found", query=query)
        return {
            "resolved": False,
            "destination_name": query,
            "error": "Destination not found. Please try a more specific location name.",
        }

    if "result" in result and result["result"] is not None:
        r = result["result"]
        logger.info("destination_resolved", query=query, name=r["display_name"])
        return {
            "resolved": True,
            "destination_name": r["display_name"],
            "lat": r["lat"],
            "lng": r["lng"],
            "bbox": r["bbox"],
        }

    if "candidates" in result and result["candidates"]:
        logger.info("destination_ambiguous", query=query, num_candidates=len(result["candidates"]))
        return {
            "resolved": False,
            "destination_name": query,
            "candidates": result["candidates"],
        }

    return {
        "resolved": False,
        "destination_name": query,
        "error": "Could not resolve destination.",
    }
