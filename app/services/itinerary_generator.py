"""
Itinerary generator orchestrator.

Chains the full recommendation pipeline:
  1. Resolve destination (geocode)
  2. Fetch & deduplicate places (Overpass)
  3. Score & rank places
  4. Geographic clustering (k-means, k=days)
  5. Per-day sequencing (nearest-neighbor + 2-opt)
  6. Time allocation & opening hours
  7. Fetch descriptions (Wikipedia / templates)
  8. Assemble response

All edge cases from §5.8 are handled here.
"""

import uuid
from datetime import date, timedelta

from app.services.geocoding import resolve_destination
from app.services.place_fetcher import fetch_and_deduplicate_places
from app.services.scorer import score_and_rank_places
from app.services.clustering import cluster_places
from app.services.sequencing import sequence_stops
from app.services.time_allocator import allocate_times
from app.services.description_fetcher import fetch_descriptions_batch
from app.clients.osrm import get_route_geometry
from app.core.logging import get_logger
from app.core.redis import cache_get, cache_set, make_cache_key

logger = get_logger("itinerary_generator")


async def generate_itinerary(
    destination: str,
    days: int,
    preferences: list[str],
    pace: str = "balanced",
    start_date: date | None = None,
    lat: float | None = None,
    lng: float | None = None,
    bbox: dict | None = None,
) -> dict:
    """
    Generate a complete itinerary for a destination.

    Returns:
        Full itinerary dict ready for API response, or error dict.
    """
    itinerary_id = str(uuid.uuid4())
    warnings: list[str] = []

    # --- Step 1: Resolve destination ---
    logger.info("pipeline_step", step="geocoding", destination=destination)
    geo_result = await resolve_destination(destination, lat, lng, bbox)

    if not geo_result.get("resolved"):
        # Return disambiguation candidates or error
        if "candidates" in geo_result:
            return {
                "needs_disambiguation": True,
                "candidates": geo_result["candidates"],
            }
        return {"error": geo_result.get("error", "Destination could not be resolved.")}

    dest_name = geo_result["destination_name"]
    dest_lat = geo_result["lat"]
    dest_lng = geo_result["lng"]
    dest_bbox = geo_result["bbox"]

    # --- Step 2: Fetch & deduplicate places ---
    logger.info("pipeline_step", step="fetching_places", destination=dest_name)
    try:
        places = await fetch_and_deduplicate_places(
            dest_bbox, dest_lat, dest_lng, preferences if preferences else None
        )
    except RuntimeError as e:
        logger.error("overpass_failed", error=str(e))
        return {"error": f"Could not fetch place data: {e}"}

    if not places:
        return {
            "error": "No places of interest found for this destination and preferences. "
                     "Try a larger city or different preference categories."
        }

    # --- Step 3: Score & rank ---
    logger.info("pipeline_step", step="scoring", num_places=len(places))
    ranked_places = score_and_rank_places(places, preferences)

    # --- Step 4: Cluster by day ---
    logger.info("pipeline_step", step="clustering", num_places=len(ranked_places), days=days)
    day_clusters, cluster_warnings = cluster_places(ranked_places, days, pace)
    warnings.extend(cluster_warnings)

    if not day_clusters:
        return {
            "error": "Insufficient places to generate an itinerary. "
                     "Try a different destination or broader preference categories.",
            "warnings": warnings,
        }

    # Store all candidate places for potential "swap" operations later
    candidate_pool_key = make_cache_key("candidates", itinerary_id)
    await cache_set(candidate_pool_key, ranked_places, ttl=3600)  # 1 hour

    # --- Step 5-7: Process each day ---
    itinerary_days = []
    all_routing_confidence = "routed"

    for day_idx, cluster in enumerate(day_clusters):
        day_number = day_idx + 1
        day_date = None
        if start_date:
            day_date = start_date + timedelta(days=day_idx)

        # Step 5: Sequence stops
        logger.info("pipeline_step", step="sequencing", day=day_number)
        ordered_stops, routing_confidence = await sequence_stops(cluster)
        if routing_confidence == "estimated":
            all_routing_confidence = "estimated"

        # Step 6: Allocate times
        logger.info("pipeline_step", step="time_allocation", day=day_number)
        timed_stops = allocate_times(ordered_stops, pace=pace)

        # Step 7: Fetch descriptions
        logger.info("pipeline_step", step="descriptions", day=day_number)
        described_stops = await fetch_descriptions_batch(timed_stops, dest_name)

        # Get route geometry for map display
        coords = [(s["lat"], s["lng"]) for s in described_stops]
        profile = "walking" if len(coords) > 1 else "walking"
        route = await get_route_geometry(coords, profile)

        # Set routing confidence on each stop
        for stop in described_stops:
            stop["routing_confidence"] = routing_confidence

        # Build day response
        day_stops = []
        for seq, stop in enumerate(described_stops):
            day_stops.append({
                "id": str(uuid.uuid4()),
                "osm_id": stop.get("osm_id", ""),
                "name": stop.get("name", ""),
                "category": stop.get("category", ""),
                "lat": stop["lat"],
                "lng": stop["lng"],
                "score": stop.get("score", 0),
                "wikipedia_title": stop.get("wikipedia_title"),
                "description": stop.get("description"),
                "sequence_order": seq + 1,
                "suggested_start_time": stop.get("suggested_start_time", "09:00"),
                "suggested_duration_minutes": stop.get("suggested_duration_minutes", 60),
                "travel_time_to_next_minutes": stop.get("travel_time_to_next_minutes"),
                "hours_confidence": stop.get("hours_confidence", "estimated"),
                "routing_confidence": stop.get("routing_confidence", "estimated"),
            })

        itinerary_days.append({
            "id": str(uuid.uuid4()),
            "day_number": day_number,
            "date": day_date.isoformat() if day_date else None,
            "stops": day_stops,
            "route_geometry": route.get("geometry"),
        })

    # Add routing confidence warning if applicable
    if all_routing_confidence == "estimated":
        warnings.append(
            "Route times are estimated (straight-line distance). "
            "OSRM routing server was unavailable — actual travel times may differ."
        )

    # Check for estimated hours
    has_estimated_hours = any(
        stop.get("hours_confidence") == "estimated"
        for day in itinerary_days
        for stop in day["stops"]
    )
    if has_estimated_hours:
        warnings.append(
            "Some opening hours are estimated based on typical hours for the venue type. "
            "Check locally for confirmed hours."
        )

    # --- Assemble response ---
    itinerary = {
        "id": itinerary_id,
        "destination_name": dest_name,
        "destination_lat": dest_lat,
        "destination_lng": dest_lng,
        "days": len(itinerary_days),
        "pace": pace,
        "preferences": preferences,
        "start_date": start_date.isoformat() if start_date else None,
        "warnings": warnings,
        "itinerary_days": itinerary_days,
    }

    logger.info(
        "itinerary_generated",
        itinerary_id=itinerary_id,
        destination=dest_name,
        days=len(itinerary_days),
        total_stops=sum(len(d["stops"]) for d in itinerary_days),
        warnings_count=len(warnings),
    )

    return itinerary
