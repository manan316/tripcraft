"""
Pydantic v2 schemas for itinerary request/response.
"""

import datetime
from pydantic import BaseModel, Field


class GenerateRequest(BaseModel):
    destination: str = Field(..., min_length=1, max_length=500)
    lat: float | None = Field(None, description="Pre-resolved latitude (from disambiguation)")
    lng: float | None = Field(None, description="Pre-resolved longitude (from disambiguation)")
    bbox: dict | None = Field(None, description="Pre-resolved bounding box (from disambiguation)")
    days: int = Field(..., ge=1, le=14)
    preferences: list[str] = Field(default_factory=list)
    pace: str = Field(default="balanced", pattern="^(relaxed|balanced|packed)$")
    start_date: datetime.date | None = None


class StopResponse(BaseModel):
    id: str
    osm_id: str
    name: str
    category: str
    lat: float
    lng: float
    score: float
    wikipedia_title: str | None = None
    description: str | None = None
    sequence_order: int
    suggested_start_time: str
    suggested_duration_minutes: int
    travel_time_to_next_minutes: int | None = None
    hours_confidence: str = "estimated"
    routing_confidence: str = "estimated"


class DayResponse(BaseModel):
    id: str
    day_number: int
    date: datetime.date | None = None
    stops: list[StopResponse]
    route_geometry: dict | None = None


class ItineraryResponse(BaseModel):
    id: str
    destination_name: str
    destination_lat: float
    destination_lng: float
    days: int
    pace: str
    preferences: list[str]
    start_date: datetime.date | None = None
    warnings: list[str] = Field(default_factory=list)
    itinerary_days: list[DayResponse]
    owner_token: str | None = None  # Only included when first generated/saved


class SaveRequest(BaseModel):
    itinerary: ItineraryResponse


class SaveResponse(BaseModel):
    itinerary_id: str
    share_url: str
    owner_token: str


class RemoveStopRequest(BaseModel):
    stop_id: str


class SwapStopRequest(BaseModel):
    stop_id: str


class AlternativeStop(BaseModel):
    osm_id: str
    name: str
    category: str
    lat: float
    lng: float
    score: float
    description: str | None = None


class SwapStopResponse(BaseModel):
    alternatives: list[AlternativeStop]
