"""
OSRM (Open Source Routing Machine) client for travel time and route polylines.

Uses the free public demo server at router.project-osrm.org.
NOTE: The public demo is for light/demo use only — results are cached
aggressively, and this client supports swapping in a self-hosted OSRM
instance via config.

See: http://project-osrm.org/docs/v5.24.0/api/
"""

import math
import httpx

from app.core.config import settings
from app.core.rate_limiter import osrm_limiter
from app.core.redis import cache_get, cache_set, make_cache_key
from app.core.logging import get_logger

logger = get_logger("osrm_client")


def haversine_distance_km(lat1: float, lng1: float, lat2: float, lng2: float) -> float:
    """Calculate haversine distance between two points in kilometers."""
    R = 6371.0  # Earth radius in km
    dlat = math.radians(lat2 - lat1)
    dlng = math.radians(lng2 - lng1)
    a = (
        math.sin(dlat / 2) ** 2
        + math.cos(math.radians(lat1))
        * math.cos(math.radians(lat2))
        * math.sin(dlng / 2) ** 2
    )
    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))
    return R * c


def estimate_travel_time_minutes(distance_km: float, profile: str = "walking") -> float:
    """Estimate travel time from straight-line distance (fallback when OSRM unavailable)."""
    # Average speeds: walking ~5km/h, driving ~30km/h (urban)
    # Apply 1.3x road-distance factor to straight-line distance
    road_distance = distance_km * 1.3
    speed_kmh = 5.0 if profile == "walking" else 30.0
    return (road_distance / speed_kmh) * 60


async def get_travel_matrix(
    coords: list[tuple[float, float]],
    profile: str = "walking",
) -> dict:
    """
    Get a travel time matrix between all pairs of coordinates via OSRM /table endpoint.

    Args:
        coords: List of (lat, lng) tuples
        profile: "walking" or "driving"

    Returns:
        {
            "durations": [[float, ...], ...],  # seconds
            "confidence": "routed" | "estimated"
        }
    """
    if len(coords) < 2:
        return {"durations": [[0]], "confidence": "routed"}

    # Build cache key from coordinates
    coord_str = ";".join(f"{lng},{lat}" for lat, lng in coords)
    cache_key = make_cache_key("osrm_table", profile, coord_str)

    cached = await cache_get(cache_key)
    if cached is not None:
        logger.info("osrm_table_cache_hit", num_coords=len(coords))
        return cached

    # Try OSRM
    try:
        await osrm_limiter.acquire()

        url = f"{settings.osrm_url}/table/v1/{profile}/{coord_str}"
        async with httpx.AsyncClient(
            headers={"User-Agent": settings.user_agent},
            timeout=15.0,
        ) as client:
            response = await client.get(url)
            response.raise_for_status()

        data = response.json()

        if data.get("code") == "Ok":
            result = {
                "durations": data["durations"],
                "confidence": "routed",
            }
            await cache_set(cache_key, result)
            logger.info("osrm_table_success", num_coords=len(coords))
            return result

    except (httpx.HTTPStatusError, httpx.TimeoutException, httpx.ConnectError) as e:
        logger.warning("osrm_table_failed_fallback_haversine", error=str(e))

    # Fallback: haversine-based estimate
    n = len(coords)
    durations = []
    for i in range(n):
        row = []
        for j in range(n):
            if i == j:
                row.append(0)
            else:
                dist = haversine_distance_km(
                    coords[i][0], coords[i][1],
                    coords[j][0], coords[j][1],
                )
                row.append(estimate_travel_time_minutes(dist, profile) * 60)  # Convert to seconds
        durations.append(row)

    result = {"durations": durations, "confidence": "estimated"}
    await cache_set(cache_key, result)
    return result


async def get_route_geometry(
    coords: list[tuple[float, float]],
    profile: str = "walking",
) -> dict:
    """
    Get a route polyline between ordered coordinates via OSRM /route endpoint.

    Returns:
        {
            "geometry": GeoJSON geometry or None,
            "distance_m": float,
            "duration_s": float,
            "confidence": "routed" | "estimated"
        }
    """
    if len(coords) < 2:
        return {"geometry": None, "distance_m": 0, "duration_s": 0, "confidence": "routed"}

    coord_str = ";".join(f"{lng},{lat}" for lat, lng in coords)
    cache_key = make_cache_key("osrm_route", profile, coord_str)

    cached = await cache_get(cache_key)
    if cached is not None:
        logger.info("osrm_route_cache_hit")
        return cached

    try:
        await osrm_limiter.acquire()

        url = f"{settings.osrm_url}/route/v1/{profile}/{coord_str}"
        async with httpx.AsyncClient(
            headers={"User-Agent": settings.user_agent},
            timeout=15.0,
        ) as client:
            response = await client.get(
                url,
                params={
                    "geometries": "geojson",
                    "overview": "full",
                },
            )
            response.raise_for_status()

        data = response.json()

        if data.get("code") == "Ok" and data.get("routes"):
            route = data["routes"][0]
            result = {
                "geometry": route["geometry"],
                "distance_m": route["distance"],
                "duration_s": route["duration"],
                "confidence": "routed",
            }
            await cache_set(cache_key, result)
            return result

    except (httpx.HTTPStatusError, httpx.TimeoutException, httpx.ConnectError) as e:
        logger.warning("osrm_route_failed_fallback", error=str(e))

    # Fallback: straight lines between points
    total_dist = 0
    for i in range(len(coords) - 1):
        total_dist += haversine_distance_km(
            coords[i][0], coords[i][1],
            coords[i + 1][0], coords[i + 1][1],
        )

    result = {
        "geometry": {
            "type": "LineString",
            "coordinates": [[lng, lat] for lat, lng in coords],
        },
        "distance_m": total_dist * 1000,
        "duration_s": estimate_travel_time_minutes(total_dist, profile) * 60,
        "confidence": "estimated",
    }
    await cache_set(cache_key, result)
    return result
