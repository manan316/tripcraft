"""
Pydantic v2 schemas for geocoding request/response.
"""

from pydantic import BaseModel, Field


class GeocodeRequest(BaseModel):
    query: str = Field(..., min_length=1, max_length=500, description="Destination text to geocode")


class BBox(BaseModel):
    south: float
    north: float
    west: float
    east: float


class GeocodingCandidate(BaseModel):
    place_id: int | None = None
    display_name: str
    lat: float
    lng: float
    osm_type: str = ""
    osm_id: str = ""
    category: str = ""
    type: str = ""
    importance: float = 0.0
    address_type: str = ""
    bbox: BBox | None = None


class GeocodeResponse(BaseModel):
    """Either a single confident result or a list of candidates for disambiguation."""
    result: GeocodingCandidate | None = None
    candidates: list[GeocodingCandidate] | None = None
    error: str | None = None
