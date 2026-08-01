"""
Place scoring function.

IMPORTANT DESIGN NOTE:
OSM data has NO user ratings or reviews. This scoring function is a
NOTABILITY / DATA-QUALITY PROXY, not a user-rating proxy. Places with
more complete OSM data and Wikipedia presence are scored higher because
they are more likely to be notable, well-maintained attractions.

This is a deliberate design trade-off versus a Google-API version which
could use star ratings and review counts. The trade-off is documented
here and in the API response so frontend can communicate it honestly.

Score formula:
  score = (tag_completeness * 0.35)
        + (has_wikipedia_or_wikidata * 0.30)
        + (category_match * 0.25)
        + (data_recency * 0.10)

All components normalized to [0, 1].
"""

from datetime import datetime
from app.core.logging import get_logger

logger = get_logger("scorer")

# Tags considered "descriptive" — their presence indicates a well-maintained entry
DESCRIPTIVE_TAGS = [
    "name", "description", "opening_hours", "website",
    "wikipedia", "wikidata", "phone", "image", "addr:street",
]
MAX_DESCRIPTIVE_TAGS = len(DESCRIPTIVE_TAGS)

# Default category weights when no preferences are selected
DEFAULT_CATEGORY_WEIGHTS = {
    "Sightseeing": 0.40,
    "Food & Cafes": 0.30,
    "Culture": 0.20,
    "Nature": 0.10,
    "Shopping": 0.05,
    "Nightlife": 0.05,
}


def _tag_completeness_score(place: dict) -> float:
    """
    Fraction of descriptive tags present. Higher = more "real"/maintained entry.
    Normalized: count_present / MAX_DESCRIPTIVE_TAGS → [0, 1]
    """
    tags = place.get("tags", {})
    count = sum(1 for t in DESCRIPTIVE_TAGS if t in tags)
    return count / MAX_DESCRIPTIVE_TAGS


def _wikipedia_score(place: dict) -> float:
    """
    Binary: 1.0 if place has a wikipedia or wikidata tag, 0.0 otherwise.
    Strong proxy for notability — places with Wikipedia articles are
    generally well-known attractions.
    """
    if place.get("wikipedia_tag") or place.get("wikidata_tag"):
        return 1.0
    return 0.0


def _category_match_score(place: dict, preferences: list[str]) -> float:
    """
    How well this place's category matches user preferences.
    - If preferences are specified: 1.0 for match, 0.3 for non-match (still included)
    - If no preferences: use default category weights
    Case-insensitive comparison to handle frontend/backend casing differences.
    """
    category = place.get("category", "")

    if not preferences:
        return DEFAULT_CATEGORY_WEIGHTS.get(category, 0.1)

    # Case-insensitive match
    prefs_lower = [p.lower() for p in preferences]
    if category.lower() in prefs_lower:
        return 1.0
    return 0.3  # Non-preferred but still in result set


def _data_recency_score(place: dict) -> float:
    """
    Score based on how recently the OSM entry was edited.
    More recent edits suggest more accurate/maintained data.

    Normalized: edits within last year → 1.0, older → linearly decreasing,
    entries >5 years old → 0.1 minimum.
    """
    timestamp = place.get("osm_timestamp")
    if not timestamp:
        return 0.5  # Unknown — neutral score

    try:
        if isinstance(timestamp, str):
            # OSM timestamps are ISO format
            edit_time = datetime.fromisoformat(timestamp.replace("Z", "+00:00"))
        else:
            return 0.5

        now = datetime.now(edit_time.tzinfo) if edit_time.tzinfo else datetime.now()
        days_ago = (now - edit_time).days

        if days_ago <= 365:
            return 1.0
        elif days_ago <= 365 * 5:
            # Linear decay from 1.0 to 0.1 over 5 years
            return max(0.1, 1.0 - (days_ago - 365) / (365 * 4) * 0.9)
        else:
            return 0.1

    except (ValueError, TypeError):
        return 0.5


def score_place(place: dict, preferences: list[str]) -> float:
    """
    Compute a composite notability/quality score for a place.

    Returns a float in [0, 1]. Higher = more likely a notable, well-documented place.
    """
    tag_score = _tag_completeness_score(place)
    wiki_score = _wikipedia_score(place)
    cat_score = _category_match_score(place, preferences)
    recency_score = _data_recency_score(place)

    # Weighted combination
    total = (
        tag_score * 0.35
        + wiki_score * 0.30
        + cat_score * 0.25
        + recency_score * 0.10
    )

    return round(total, 4)


def score_and_rank_places(
    places: list[dict],
    preferences: list[str],
) -> list[dict]:
    """
    Score all places and return them sorted by score (descending).
    Adds a 'score' field to each place dict.
    """
    for place in places:
        place["score"] = score_place(place, preferences)

    ranked = sorted(places, key=lambda p: p["score"], reverse=True)

    logger.info(
        "places_scored",
        total=len(ranked),
        top_score=ranked[0]["score"] if ranked else 0,
        bottom_score=ranked[-1]["score"] if ranked else 0,
    )

    return ranked
