"""
Geocoding API router.
"""

from fastapi import APIRouter, HTTPException
from app.schemas.geocode import GeocodeRequest, GeocodeResponse, GeocodingCandidate, BBox
from app.schemas.common import ErrorResponse
from app.clients.nominatim import geocode
from app.core.logging import get_logger

logger = get_logger("api.geocode")
router = APIRouter(prefix="/api", tags=["geocoding"])


@router.post(
    "/geocode",
    response_model=GeocodeResponse,
    responses={
        400: {"model": ErrorResponse},
        502: {"model": ErrorResponse},
    },
)
async def geocode_destination(request: GeocodeRequest):
    """
    Geocode a destination text query to lat/lng + bounding box.

    If the query is ambiguous, returns a list of candidates for user disambiguation.
    """
    try:
        result = await geocode(request.query)
    except Exception as e:
        logger.error("geocode_error", query=request.query, error=str(e))
        raise HTTPException(
            status_code=502,
            detail={"error": {"code": "UPSTREAM_ERROR", "message": f"Geocoding service error: {e}"}},
        )

    if "error" in result and not result.get("candidates"):
        raise HTTPException(
            status_code=400,
            detail={"error": {"code": "NOT_FOUND", "message": result["error"]}},
        )

    # Build response
    response = GeocodeResponse()

    if "result" in result and result["result"]:
        r = result["result"]
        response.result = GeocodingCandidate(
            place_id=r.get("place_id"),
            display_name=r["display_name"],
            lat=r["lat"],
            lng=r["lng"],
            osm_type=r.get("osm_type", ""),
            osm_id=str(r.get("osm_id", "")),
            category=r.get("category", ""),
            type=r.get("type", ""),
            importance=r.get("importance", 0),
            address_type=r.get("address_type", ""),
            bbox=BBox(**r["bbox"]) if r.get("bbox") else None,
        )

    if "candidates" in result and result["candidates"]:
        response.candidates = [
            GeocodingCandidate(
                place_id=c.get("place_id"),
                display_name=c["display_name"],
                lat=c["lat"],
                lng=c["lng"],
                osm_type=c.get("osm_type", ""),
                osm_id=str(c.get("osm_id", "")),
                category=c.get("category", ""),
                type=c.get("type", ""),
                importance=c.get("importance", 0),
                address_type=c.get("address_type", ""),
                bbox=BBox(**c["bbox"]) if c.get("bbox") else None,
            )
            for c in result["candidates"]
        ]

    return response
