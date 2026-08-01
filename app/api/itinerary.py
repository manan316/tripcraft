"""
Itinerary API router — generate, save, get, remove-stop, swap-stop.
"""

import uuid
import secrets
from datetime import date

from fastapi import APIRouter, HTTPException, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from sqlalchemy.orm import selectinload

from app.schemas.itinerary import (
    GenerateRequest,
    ItineraryResponse,
    DayResponse,
    StopResponse,
    SaveRequest,
    SaveResponse,
    RemoveStopRequest,
    SwapStopRequest,
    SwapStopResponse,
    AlternativeStop,
)
from app.schemas.common import ErrorResponse
from app.services.itinerary_generator import generate_itinerary
from app.services.sequencing import sequence_stops
from app.services.time_allocator import allocate_times
from app.models.itinerary import Itinerary, ItineraryDay, ItineraryStop
from app.core.database import get_db
from app.core.redis import cache_get, make_cache_key
from app.core.logging import get_logger

logger = get_logger("api.itinerary")
router = APIRouter(prefix="/api", tags=["itinerary"])


@router.post(
    "/itinerary/generate",
    response_model=ItineraryResponse | dict,
    responses={
        400: {"model": ErrorResponse},
        502: {"model": ErrorResponse},
    },
)
async def generate(request: GenerateRequest):
    """
    Generate a new itinerary (not persisted — returns preview).
    """
    try:
        result = await generate_itinerary(
            destination=request.destination,
            days=request.days,
            preferences=request.preferences,
            pace=request.pace,
            start_date=request.start_date,
            lat=request.lat,
            lng=request.lng,
            bbox=request.bbox,
        )
    except Exception as e:
        logger.error("generate_error", error=str(e), destination=request.destination)
        raise HTTPException(
            status_code=502,
            detail={"error": {"code": "GENERATION_FAILED", "message": str(e)}},
        )

    if "error" in result:
        raise HTTPException(
            status_code=400,
            detail={"error": {"code": "GENERATION_ERROR", "message": result["error"]}},
        )

    if "needs_disambiguation" in result:
        return result

    return result


@router.post(
    "/itinerary/save",
    response_model=SaveResponse,
    responses={400: {"model": ErrorResponse}},
)
async def save_itinerary(request: SaveRequest, db: AsyncSession = Depends(get_db)):
    """
    Persist a generated itinerary to the database.
    Returns an itinerary ID, share URL, and owner token.
    """
    data = request.itinerary
    owner_token = secrets.token_hex(32)

    # Create Itinerary
    itinerary = Itinerary(
        id=uuid.UUID(data.id) if data.id else uuid.uuid4(),
        destination_name=data.destination_name,
        destination_lat=data.destination_lat,
        destination_lng=data.destination_lng,
        days=data.days,
        pace=data.pace,
        preferences=data.preferences,
        start_date=data.start_date,
        owner_token=owner_token,
        warnings=data.warnings,
    )

    # Create days and stops
    for day_data in data.itinerary_days:
        day = ItineraryDay(
            id=uuid.UUID(day_data.id) if day_data.id else uuid.uuid4(),
            day_number=day_data.day_number,
            date=day_data.date,
        )

        for stop_data in day_data.stops:
            stop = ItineraryStop(
                id=uuid.UUID(stop_data.id) if stop_data.id else uuid.uuid4(),
                osm_id=stop_data.osm_id,
                name=stop_data.name,
                category=stop_data.category,
                lat=stop_data.lat,
                lng=stop_data.lng,
                score=stop_data.score,
                wikipedia_title=stop_data.wikipedia_title,
                description=stop_data.description,
                sequence_order=stop_data.sequence_order,
                suggested_start_time=stop_data.suggested_start_time,
                suggested_duration_minutes=stop_data.suggested_duration_minutes,
                travel_time_to_next_minutes=stop_data.travel_time_to_next_minutes,
                hours_confidence=stop_data.hours_confidence,
                routing_confidence=stop_data.routing_confidence,
            )
            day.stops.append(stop)

        itinerary.itinerary_days.append(day)

    db.add(itinerary)
    await db.flush()

    return SaveResponse(
        itinerary_id=str(itinerary.id),
        share_url=f"/itinerary/{itinerary.id}",
        owner_token=owner_token,
    )


@router.get(
    "/itinerary/{itinerary_id}",
    response_model=ItineraryResponse,
    responses={404: {"model": ErrorResponse}},
)
async def get_itinerary(itinerary_id: str, db: AsyncSession = Depends(get_db)):
    """
    Fetch a saved itinerary by ID.
    """
    try:
        uid = uuid.UUID(itinerary_id)
    except ValueError:
        raise HTTPException(
            status_code=400,
            detail={"error": {"code": "INVALID_ID", "message": "Invalid itinerary ID format"}},
        )

    result = await db.execute(
        select(Itinerary)
        .options(
            selectinload(Itinerary.itinerary_days).selectinload(ItineraryDay.stops)
        )
        .where(Itinerary.id == uid)
    )
    itinerary = result.scalar_one_or_none()

    if not itinerary:
        raise HTTPException(
            status_code=404,
            detail={"error": {"code": "NOT_FOUND", "message": "Itinerary not found"}},
        )

    return _itinerary_to_response(itinerary)


@router.patch(
    "/itinerary/{itinerary_id}/day/{day_number}/remove-stop",
    response_model=DayResponse,
    responses={404: {"model": ErrorResponse}},
)
async def remove_stop(
    itinerary_id: str,
    day_number: int,
    request: RemoveStopRequest,
    db: AsyncSession = Depends(get_db),
):
    """
    Remove a stop from a day and re-sequence the remaining stops.
    """
    try:
        uid = uuid.UUID(itinerary_id)
    except ValueError:
        raise HTTPException(status_code=400, detail={"error": {"code": "INVALID_ID", "message": "Invalid ID"}})

    result = await db.execute(
        select(Itinerary)
        .options(selectinload(Itinerary.itinerary_days).selectinload(ItineraryDay.stops))
        .where(Itinerary.id == uid)
    )
    itinerary = result.scalar_one_or_none()
    if not itinerary:
        raise HTTPException(status_code=404, detail={"error": {"code": "NOT_FOUND", "message": "Itinerary not found"}})

    # Find the day
    day = next((d for d in itinerary.itinerary_days if d.day_number == day_number), None)
    if not day:
        raise HTTPException(status_code=404, detail={"error": {"code": "NOT_FOUND", "message": "Day not found"}})

    # Remove the stop
    stop_to_remove = next((s for s in day.stops if str(s.id) == request.stop_id), None)
    if not stop_to_remove:
        raise HTTPException(status_code=404, detail={"error": {"code": "NOT_FOUND", "message": "Stop not found"}})

    day.stops.remove(stop_to_remove)
    await db.delete(stop_to_remove)

    # Re-sequence remaining stops
    remaining = [
        {
            "lat": s.lat, "lng": s.lng, "name": s.name, "category": s.category,
            "osm_id": s.osm_id, "score": s.score, "description": s.description,
            "wikipedia_title": s.wikipedia_title, "opening_hours": None,
            "hours_confidence": s.hours_confidence,
        }
        for s in day.stops
    ]

    if remaining:
        ordered, routing_conf = await sequence_stops(remaining)
        timed = allocate_times(ordered)

        for i, (stop_model, stop_data) in enumerate(zip(day.stops, timed)):
            stop_model.sequence_order = i + 1
            stop_model.suggested_start_time = stop_data.get("suggested_start_time", "09:00")
            stop_model.suggested_duration_minutes = stop_data.get("suggested_duration_minutes", 60)
            stop_model.travel_time_to_next_minutes = stop_data.get("travel_time_to_next_minutes")
            stop_model.routing_confidence = routing_conf

    await db.flush()
    return _day_to_response(day)


@router.post(
    "/itinerary/{itinerary_id}/day/{day_number}/swap-stop",
    response_model=SwapStopResponse,
)
async def swap_stop(
    itinerary_id: str,
    day_number: int,
    request: SwapStopRequest,
):
    """
    Get up to 3 alternative places of the same category for swapping.
    Pulls from the cached candidate pool from the original generation.
    """
    candidate_pool_key = make_cache_key("candidates", itinerary_id)
    candidates = await cache_get(candidate_pool_key)

    if not candidates:
        raise HTTPException(
            status_code=404,
            detail={"error": {"code": "CANDIDATES_EXPIRED", "message": "Candidate pool expired. Please regenerate."}},
        )

    # Find the stop being swapped to get its category
    stop_category = None
    for c in candidates:
        if c.get("osm_id") == request.stop_id:
            stop_category = c.get("category")
            break

    if not stop_category:
        # Try to infer category — return mixed alternatives
        stop_category = None

    # Find alternatives of the same category (or any if category unknown)
    alternatives = []
    for c in candidates:
        if c.get("osm_id") == request.stop_id:
            continue
        if stop_category and c.get("category") != stop_category:
            continue
        alternatives.append(
            AlternativeStop(
                osm_id=c["osm_id"],
                name=c["name"],
                category=c["category"],
                lat=c["lat"],
                lng=c["lng"],
                score=c.get("score", 0),
                description=c.get("description"),
            )
        )
        if len(alternatives) >= 3:
            break

    return SwapStopResponse(alternatives=alternatives)


def _itinerary_to_response(itinerary: Itinerary) -> ItineraryResponse:
    """Convert ORM model to response schema."""
    return ItineraryResponse(
        id=str(itinerary.id),
        destination_name=itinerary.destination_name,
        destination_lat=itinerary.destination_lat,
        destination_lng=itinerary.destination_lng,
        days=itinerary.days,
        pace=itinerary.pace,
        preferences=itinerary.preferences or [],
        start_date=itinerary.start_date,
        warnings=itinerary.warnings or [],
        itinerary_days=[_day_to_response(d) for d in itinerary.itinerary_days],
    )


def _day_to_response(day: ItineraryDay) -> DayResponse:
    """Convert day ORM model to response schema."""
    return DayResponse(
        id=str(day.id),
        day_number=day.day_number,
        date=day.date,
        stops=[
            StopResponse(
                id=str(s.id),
                osm_id=s.osm_id,
                name=s.name,
                category=s.category,
                lat=s.lat,
                lng=s.lng,
                score=s.score,
                wikipedia_title=s.wikipedia_title,
                description=s.description,
                sequence_order=s.sequence_order,
                suggested_start_time=s.suggested_start_time,
                suggested_duration_minutes=s.suggested_duration_minutes,
                travel_time_to_next_minutes=s.travel_time_to_next_minutes,
                hours_confidence=s.hours_confidence,
                routing_confidence=s.routing_confidence,
            )
            for s in day.stops
        ],
    )
