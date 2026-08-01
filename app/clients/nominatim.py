"""
Nominatim geocoding client.

Uses the free public instance at nominatim.openstreetmap.org.
MUST respect 1 req/sec rate limit and include a descriptive User-Agent.
See: https://operations.osmfoundation.org/policies/nominatim/
"""

import httpx
from app.core.config import settings
from app.core.rate_limiter import nominatim_limiter
from app.core.redis import cache_get, cache_set, make_cache_key
from app.core.logging import get_logger

logger = get_logger("nominatim_client")


class GeocodingCandidate:
    """A single geocoding result from Nominatim."""

    def __init__(self, data: dict):
        self.place_id = data.get("place_id")
        self.display_name = data.get("display_name", "")
        self.lat = float(data.get("lat", 0))
        self.lng = float(data.get("lon", 0))
        self.osm_type = data.get("osm_type", "")
        self.osm_id = data.get("osm_id", "")
        self.category = data.get("category", "")
        self.type = data.get("type", "")
        self.importance = float(data.get("importance", 0))
        self.address_type = data.get("addresstype", "")

        # Bounding box: [south, north, west, east]
        bbox_raw = data.get("boundingbox", [])
        if len(bbox_raw) == 4:
            self.bbox = {
                "south": float(bbox_raw[0]),
                "north": float(bbox_raw[1]),
                "west": float(bbox_raw[2]),
                "east": float(bbox_raw[3]),
            }
        else:
            self.bbox = None

    def to_dict(self) -> dict:
        return {
            "place_id": self.place_id,
            "display_name": self.display_name,
            "lat": self.lat,
            "lng": self.lng,
            "osm_type": self.osm_type,
            "osm_id": self.osm_id,
            "category": self.category,
            "type": self.type,
            "importance": self.importance,
            "address_type": self.address_type,
            "bbox": self.bbox,
        }


async def geocode(query: str) -> dict:
    """
    Geocode a destination query via Nominatim.

    Returns either:
    - {"result": <single best match>} if one confident match
    - {"candidates": [<matches>]} if ambiguous (multiple plausible matches)

    Rate-limited to 1 req/sec globally. Results cached for 7 days.
    """
    # Normalize query for cache key
    normalized = query.strip().lower()
    cache_key = make_cache_key("geocode", normalized)

    # Check cache first
    cached = await cache_get(cache_key)
    if cached is not None:
        logger.info("geocode_cache_hit", query=query)
        return cached

    logger.info("geocode_cache_miss", query=query)

    # Rate limit before calling Nominatim
    await nominatim_limiter.acquire()

    async with httpx.AsyncClient(
        headers={"User-Agent": settings.user_agent},
        timeout=10.0,
    ) as client:
        response = await client.get(
            f"{settings.nominatim_url}/search",
            params={
                "q": query,
                "format": "jsonv2",
                "limit": 5,
                "addressdetails": 1,
                "extratags": 1,
            },
        )
        response.raise_for_status()

    results = response.json()

    if not results:
        return {"candidates": [], "error": "No results found"}

    candidates = [GeocodingCandidate(r) for r in results]

    # If the top result has significantly higher importance than others,
    # or there's only one result, treat it as a confident single match.
    if len(candidates) == 1 or (
        len(candidates) >= 2
        and candidates[0].importance > candidates[1].importance * 1.3
        and candidates[0].importance > 0.4
    ):
        result = {"result": candidates[0].to_dict()}
    else:
        # Ambiguous — return candidates for disambiguation
        result = {"candidates": [c.to_dict() for c in candidates]}

    # Cache the result
    await cache_set(cache_key, result)
    return result
