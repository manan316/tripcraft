"""Initial schema: itineraries, itinerary_days, itinerary_stops

Revision ID: 001_initial
Revises: None
Create Date: 2025-01-01 00:00:00.000000
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
import sqlalchemy as sa

revision: str = "001_initial"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Itineraries table
    op.create_table(
        "itineraries",
        sa.Column("id", sa.Uuid(as_uuid=True), primary_key=True),
        sa.Column("destination_name", sa.String(500), nullable=False),
        sa.Column("destination_lat", sa.Float, nullable=False),
        sa.Column("destination_lng", sa.Float, nullable=False),
        sa.Column("days", sa.Integer, nullable=False),
        sa.Column("pace", sa.String(20), nullable=False, server_default="balanced"),
        sa.Column("preferences", sa.JSON, nullable=False),
        sa.Column("start_date", sa.Date, nullable=True),
        sa.Column("owner_token", sa.String(64), nullable=False, index=True),
        sa.Column("warnings", sa.JSON, nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
    )

    # Itinerary days table
    op.create_table(
        "itinerary_days",
        sa.Column("id", sa.Uuid(as_uuid=True), primary_key=True),
        sa.Column(
            "itinerary_id",
            sa.Uuid(as_uuid=True),
            sa.ForeignKey("itineraries.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("day_number", sa.Integer, nullable=False),
        sa.Column("date", sa.Date, nullable=True),
    )

    # Itinerary stops table
    op.create_table(
        "itinerary_stops",
        sa.Column("id", sa.Uuid(as_uuid=True), primary_key=True),
        sa.Column(
            "day_id",
            sa.Uuid(as_uuid=True),
            sa.ForeignKey("itinerary_days.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("osm_id", sa.String(50), nullable=False),
        sa.Column("name", sa.String(500), nullable=False),
        sa.Column("category", sa.String(100), nullable=False),
        sa.Column("lat", sa.Float, nullable=False),
        sa.Column("lng", sa.Float, nullable=False),
        sa.Column("score", sa.Float, nullable=False, server_default="0"),
        sa.Column("wikipedia_title", sa.String(500), nullable=True),
        sa.Column("description", sa.Text, nullable=True),
        sa.Column("sequence_order", sa.Integer, nullable=False),
        sa.Column("suggested_start_time", sa.String(10), nullable=False, server_default="09:00"),
        sa.Column("suggested_duration_minutes", sa.Integer, nullable=False, server_default="60"),
        sa.Column("travel_time_to_next_minutes", sa.Integer, nullable=True),
        sa.Column("hours_confidence", sa.String(20), nullable=False, server_default="estimated"),
        sa.Column("routing_confidence", sa.String(20), nullable=False, server_default="estimated"),
    )


def downgrade() -> None:
    op.drop_table("itinerary_stops")
    op.drop_table("itinerary_days")
    op.drop_table("itineraries")
