"""
SQLAlchemy 2.0 async models for TripCraft.

Tables:
  - itineraries: top-level itinerary with destination, preferences, warnings
  - itinerary_days: one row per day in the itinerary
  - itinerary_stops: ordered stops within each day
"""

import uuid
from datetime import date, datetime, time

from sqlalchemy import (
    Column,
    String,
    Integer,
    Float,
    Date,
    Time,
    DateTime,
    ForeignKey,
    Text,
    Enum as SAEnum,
    func,
    JSON,
    Uuid,
)
from sqlalchemy.orm import relationship, Mapped, mapped_column

from app.core.database import Base


class Itinerary(Base):
    __tablename__ = "itineraries"

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    destination_name: Mapped[str] = mapped_column(String(500), nullable=False)
    destination_lat: Mapped[float] = mapped_column(Float, nullable=False)
    destination_lng: Mapped[float] = mapped_column(Float, nullable=False)
    days: Mapped[int] = mapped_column(Integer, nullable=False)
    pace: Mapped[str] = mapped_column(
        String(20), nullable=False, default="balanced"
    )
    preferences: Mapped[list[str]] = mapped_column(
        JSON, nullable=False, default=list
    )
    start_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    owner_token: Mapped[str] = mapped_column(
        String(64), nullable=False, index=True
    )
    warnings: Mapped[list[str] | None] = mapped_column(
        JSON, nullable=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )

    # Relationships
    itinerary_days: Mapped[list["ItineraryDay"]] = relationship(
        back_populates="itinerary",
        cascade="all, delete-orphan",
        order_by="ItineraryDay.day_number",
    )


class ItineraryDay(Base):
    __tablename__ = "itinerary_days"

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    itinerary_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("itineraries.id", ondelete="CASCADE"),
        nullable=False,
    )
    day_number: Mapped[int] = mapped_column(Integer, nullable=False)
    date: Mapped[date | None] = mapped_column(Date, nullable=True)

    # Relationships
    itinerary: Mapped["Itinerary"] = relationship(back_populates="itinerary_days")
    stops: Mapped[list["ItineraryStop"]] = relationship(
        back_populates="day",
        cascade="all, delete-orphan",
        order_by="ItineraryStop.sequence_order",
    )


class ItineraryStop(Base):
    __tablename__ = "itinerary_stops"

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    day_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("itinerary_days.id", ondelete="CASCADE"),
        nullable=False,
    )
    osm_id: Mapped[str] = mapped_column(String(50), nullable=False)
    name: Mapped[str] = mapped_column(String(500), nullable=False)
    category: Mapped[str] = mapped_column(String(100), nullable=False)
    lat: Mapped[float] = mapped_column(Float, nullable=False)
    lng: Mapped[float] = mapped_column(Float, nullable=False)
    score: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    wikipedia_title: Mapped[str | None] = mapped_column(String(500), nullable=True)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    sequence_order: Mapped[int] = mapped_column(Integer, nullable=False)
    suggested_start_time: Mapped[str] = mapped_column(
        String(10), nullable=False, default="09:00"
    )
    suggested_duration_minutes: Mapped[int] = mapped_column(
        Integer, nullable=False, default=60
    )
    travel_time_to_next_minutes: Mapped[int | None] = mapped_column(
        Integer, nullable=True
    )
    hours_confidence: Mapped[str] = mapped_column(
        String(20), nullable=False, default="estimated"
    )
    routing_confidence: Mapped[str] = mapped_column(
        String(20), nullable=False, default="estimated"
    )

    # Relationships
    day: Mapped["ItineraryDay"] = relationship(back_populates="stops")
