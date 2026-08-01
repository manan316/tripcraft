"""
Overpass API client for fetching points of interest from OpenStreetMap.

Uses the free public instance at overpass-api.de. Supports a configurable
fallback mirror URL. Queries are built as a single Overpass QL statement
per generation request to minimize API load.

See: https://wiki.openstreetmap.org/wiki/Overpass_API
"""

import asyncio
import hashlib
import math
import httpx

from app.core.config import settings
from app.core.rate_limiter import overpass_limiter
from app.core.redis import cache_get, cache_set, make_cache_key
from app.core.logging import get_logger

logger = get_logger("overpass_client")

# Maps preference categories to OSM tag filters for Overpass QL
CATEGORY_TAG_MAP: dict[str, list[str]] = {
    "Sightseeing": [
        'node["tourism"="attraction"]',
        'way["tourism"="attraction"]',
        'node["historic"]',
        'way["historic"]',
    ],
    "Culture": [
        'node["tourism"="museum"]',
        'way["tourism"="museum"]',
        'node["amenity"="arts_centre"]',
        'way["amenity"="arts_centre"]',
        'node["amenity"="theatre"]',
        'way["amenity"="theatre"]',
    ],
    "Nature": [
        'node["leisure"="park"]',
        'way["leisure"="park"]',
        'node["natural"]',
        'way["natural"]',
    ],
    "Food & Cafes": [
        'node["amenity"="cafe"]',
        'node["amenity"="restaurant"]',
    ],
    "Shopping": [
        'node["shop"="mall"]',
        'way["shop"="mall"]',
        'node["shop"="department_store"]',
        'way["shop"="department_store"]',
        'node["tourism"="gift_shop"]',
    ],
    "Nightlife": [
        'node["amenity"="bar"]',
        'node["amenity"="nightclub"]',
        'node["amenity"="pub"]',
    ],
}

# Default balanced mix when no preferences are selected
DEFAULT_CATEGORY_WEIGHTS = {
    "Sightseeing": 0.40,
    "Food & Cafes": 0.30,
    "Culture": 0.20,
    "Nature": 0.10,
}


def _cap_bbox(bbox: dict, center_lat: float, center_lng: float, max_radius_km: float) -> dict:
    """
    Cap the bounding box to a maximum radius from center.
    Prevents excessively large queries for big regions.
    """
    # Approximate degrees per km at given latitude
    km_per_deg_lat = 111.32
    km_per_deg_lng = 111.32 * math.cos(math.radians(center_lat))

    max_lat_delta = max_radius_km / km_per_deg_lat
    max_lng_delta = max_radius_km / km_per_deg_lng

    return {
        "south": max(bbox["south"], center_lat - max_lat_delta),
        "north": min(bbox["north"], center_lat + max_lat_delta),
        "west": max(bbox["west"], center_lng - max_lng_delta),
        "east": min(bbox["east"], center_lng + max_lng_delta),
    }


def _build_overpass_query(bbox: dict, categories: list[str]) -> str:
    """
    Build a single Overpass QL query that fetches all relevant POIs
    within the bounding box for the requested categories.
    """
    bbox_str = f"{bbox['south']},{bbox['west']},{bbox['north']},{bbox['east']}"

    # Collect all tag filters for requested categories (case-insensitive match)
    tag_filters = []
    # Build a case-insensitive lookup map
    tag_map_lower = {k.lower(): v for k, v in CATEGORY_TAG_MAP.items()}
    for cat in categories:
        filters = CATEGORY_TAG_MAP.get(cat) or tag_map_lower.get(cat.lower(), [])
        tag_filters.extend(filters)

    if not tag_filters:
        # Fallback: use default categories
        for cat in DEFAULT_CATEGORY_WEIGHTS:
            tag_filters.extend(CATEGORY_TAG_MAP.get(cat, []))

    # Build union of all queries
    union_parts = []
    for tf in tag_filters:
        union_parts.append(f"  {tf}({bbox_str});")

    query = f"""
[out:json][timeout:30];
(
{chr(10).join(union_parts)}
);
out center tags;
"""
    return query.strip()


def _classify_place(tags: dict) -> str:
    """Determine the primary category of a place from its OSM tags."""
    if tags.get("tourism") == "museum" or tags.get("amenity") == "arts_centre":
        return "Culture"
    if tags.get("tourism") == "attraction" or "historic" in tags:
        return "Sightseeing"
    if tags.get("leisure") == "park" or "natural" in tags:
        return "Nature"
    if tags.get("amenity") in ("cafe", "restaurant"):
        return "Food & Cafes"
    if tags.get("amenity") in ("bar", "nightclub", "pub"):
        return "Nightlife"
    if "shop" in tags or tags.get("tourism") == "gift_shop":
        return "Shopping"
    return "Sightseeing"  # Default fallback


def _parse_places(data: dict) -> list[dict]:
    """Parse Overpass JSON response into a list of place dicts."""
    elements = data.get("elements", [])
    places = []

    for elem in elements:
        tags = elem.get("tags", {})
        name = tags.get("name")
        if not name:
            continue  # Skip unnamed places

        # Get coordinates (center for ways, direct for nodes)
        if "center" in elem:
            lat = elem["center"]["lat"]
            lng = elem["center"]["lon"]
        elif "lat" in elem and "lon" in elem:
            lat = elem["lat"]
            lng = elem["lon"]
        else:
            continue

        place = {
            "osm_id": f"{elem.get('type', 'node')}_{elem['id']}",
            "name": name,
            "lat": lat,
            "lng": lng,
            "category": _classify_place(tags),
            "tags": tags,
            "wikipedia_tag": tags.get("wikipedia"),
            "wikidata_tag": tags.get("wikidata"),
            "opening_hours": tags.get("opening_hours"),
            "website": tags.get("website"),
            "description": tags.get("description"),
            "osm_timestamp": elem.get("timestamp"),
        }
        places.append(place)

    return places


async def _make_overpass_request(query: str, url: str) -> dict:
    """Make a single Overpass API request with rate limiting."""
    await overpass_limiter.acquire()

    async with httpx.AsyncClient(
        headers={"User-Agent": settings.user_agent},
        timeout=45.0,  # Overpass can be slow
    ) as client:
        response = await client.post(
            url,
            data={"data": query},
        )
        response.raise_for_status()
        return response.json()


async def fetch_places(
    bbox: dict,
    center_lat: float,
    center_lng: float,
    categories: list[str] | None = None,
) -> list[dict]:
    """
    Fetch places of interest from Overpass API within the bounding box.

    Args:
        bbox: Bounding box dict with south/north/west/east
        center_lat: Center latitude of the destination
        center_lng: Center longitude of the destination
        categories: List of preference categories to filter by

    Returns:
        List of place dicts with name, lat, lng, category, tags, etc.
    """
    # Cap bbox to max radius
    capped_bbox = _cap_bbox(bbox, center_lat, center_lng, settings.max_bbox_radius_km)

    # Determine categories
    cats = categories if categories else list(DEFAULT_CATEGORY_WEIGHTS.keys())

    # Check cache
    bbox_hash = hashlib.md5(str(sorted(capped_bbox.items())).encode()).hexdigest()[:12]
    cat_hash = hashlib.md5("|".join(sorted(cats)).encode()).hexdigest()[:12]
    cache_key = make_cache_key("overpass", bbox_hash, cat_hash)

    cached = await cache_get(cache_key)
    if cached is not None:
        logger.info("overpass_cache_hit", categories=cats, num_places=len(cached))
        return cached

    logger.info("overpass_cache_miss", categories=cats)

    # Build query
    query = _build_overpass_query(capped_bbox, cats)

    # Try primary endpoint, then fallback
    data = None
    last_error = None

    for attempt in range(settings.max_retries):
        url = settings.overpass_url if attempt < 2 else settings.overpass_fallback_url
        try:
            data = await _make_overpass_request(query, url)
            break
        except (httpx.HTTPStatusError, httpx.TimeoutException, httpx.ConnectError) as e:
            last_error = e
            logger.warning(
                "overpass_request_failed",
                attempt=attempt + 1,
                url=url,
                error=str(e),
            )
            if attempt < settings.max_retries - 1:
                await asyncio.sleep(2 ** attempt)

    if data is None:
        raise RuntimeError(f"Overpass API unavailable after {settings.max_retries} attempts: {last_error}")

    places = _parse_places(data)
    logger.info("overpass_places_fetched", num_places=len(places), categories=cats)

    # Cache result
    await cache_set(cache_key, places)
    return places
