"""
Time allocator — assigns visit durations and time slots to ordered stops.

Handles:
- Category-based default visit durations
- Basic opening_hours tag parsing (Mo-Fr 09:00-17:00 format)
- Day starting at 9:00 AM
- Lunch window insertion (12:00-14:00)
- hours_confidence flagging for estimated vs known hours
"""

import re
from datetime import datetime, timedelta
from app.core.logging import get_logger

logger = get_logger("time_allocator")

# Default visit durations by category (minutes)
CATEGORY_DURATIONS = {
    "Culture": 120,       # Museums, arts centres
    "Sightseeing": 90,    # Attractions, historic sites
    "Nature": 90,         # Parks, natural areas
    "Food & Cafes": 45,   # Cafes
    "Shopping": 60,       # Malls, shops
    "Nightlife": 60,      # Bars, clubs
}

# Default assumed operating hours by category (for when opening_hours tag is absent)
CATEGORY_DEFAULT_HOURS = {
    "Culture": (10, 17),       # 10:00 - 17:00
    "Sightseeing": (8, 18),    # 8:00 - 18:00
    "Nature": (6, 21),         # 6:00 - 21:00 (parks are generally open)
    "Food & Cafes": (7, 22),   # 7:00 - 22:00
    "Shopping": (10, 19),      # 10:00 - 19:00
    "Nightlife": (18, 2),      # 18:00 - 02:00
}

# Lunch restaurant category
LUNCH_CATEGORY = "Food & Cafes"


def _parse_basic_opening_hours(hours_str: str) -> tuple[int, int] | None:
    """
    Parse basic OSM opening_hours strings like:
    - "Mo-Fr 09:00-17:00"
    - "10:00-18:00"
    - "Mo-Su 08:00-20:00"

    Returns (open_hour, close_hour) or None if unparseable.
    This handles only simple formats — complex rules fall back to estimated.
    """
    if not hours_str:
        return None

    # Try to find a time range pattern HH:MM-HH:MM
    time_pattern = r"(\d{1,2}):(\d{2})\s*-\s*(\d{1,2}):(\d{2})"
    match = re.search(time_pattern, hours_str)

    if match:
        open_h = int(match.group(1))
        close_h = int(match.group(3))
        return (open_h, close_h)

    return None


def allocate_times(
    stops: list[dict],
    start_date: str | None = None,
    pace: str = "balanced",
) -> list[dict]:
    """
    Assign time slots and durations to an ordered list of stops for a single day.

    Modifies stops in-place, adding:
    - suggested_start_time (HH:MM format)
    - suggested_duration_minutes
    - hours_confidence ("known" | "estimated")

    Logic:
    - Day starts at 09:00
    - Each stop gets category-based duration
    - Lunch restaurant inserted 12:00-14:00 window if a Food & Cafes stop
      is present in that range
    - Travel time between stops is accounted for
    """
    current_time = datetime(2025, 1, 1, 9, 0)  # Reference date for time math
    lunch_inserted = False

    for i, stop in enumerate(stops):
        category = stop.get("category", "Sightseeing")
        duration = CATEGORY_DURATIONS.get(category, 60)

        # Check opening hours
        opening_hours_tag = stop.get("opening_hours")
        parsed_hours = _parse_basic_opening_hours(opening_hours_tag)

        if parsed_hours:
            open_h, close_h = parsed_hours
            stop["hours_confidence"] = "known"

            # If current time is before opening, skip forward
            if current_time.hour < open_h:
                current_time = current_time.replace(hour=open_h, minute=0)

            # If we'd end after closing, adjust duration
            close_time = current_time.replace(hour=close_h if close_h > open_h else 23, minute=0)
            available_minutes = (close_time - current_time).total_seconds() / 60
            if available_minutes < duration:
                duration = max(30, int(available_minutes))
        else:
            stop["hours_confidence"] = "estimated"

            # Apply default hours for category — skip ahead if too early
            default_open, default_close = CATEGORY_DEFAULT_HOURS.get(category, (8, 20))
            if current_time.hour < default_open:
                current_time = current_time.replace(hour=default_open, minute=0)

        # Check if we need to insert lunch break
        if (
            not lunch_inserted
            and 12 <= current_time.hour < 14
            and category == LUNCH_CATEGORY
        ):
            lunch_inserted = True
            duration = max(duration, 60)  # At least 60 min for lunch

        # Assign time slot
        stop["suggested_start_time"] = current_time.strftime("%H:%M")
        stop["suggested_duration_minutes"] = duration

        # Advance time
        current_time += timedelta(minutes=duration)

        # Add travel time to next stop
        travel_minutes = stop.get("travel_time_to_next_minutes")
        if travel_minutes:
            current_time += timedelta(minutes=travel_minutes)

        # Cap day at 21:00 (9 PM) for non-nightlife categories
        if current_time.hour >= 21 and category != "Nightlife":
            # Remaining stops might not fit — log but don't remove
            if i < len(stops) - 1:
                logger.info(
                    "day_time_exceeded",
                    stop_index=i,
                    current_time=current_time.strftime("%H:%M"),
                )

    return stops
