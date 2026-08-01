"""
Shared test fixtures and mocked clients for backend tests.

IMPORTANT: Tests NEVER hit real public servers (Nominatim/Overpass/OSRM/Wikipedia).
All external API calls are mocked to ensure test reliability and to avoid
abusing free public services.
"""

import pytest
from unittest.mock import AsyncMock, patch


# --- Sample data fixtures ---

@pytest.fixture
def sample_places():
    """A set of sample places simulating Overpass API output."""
    return [
        {
            "osm_id": "node_1001",
            "name": "Golden Temple",
            "lat": 35.0394,
            "lng": 135.7292,
            "category": "Sightseeing",
            "tags": {
                "name": "Golden Temple",
                "tourism": "attraction",
                "wikipedia": "en:Kinkaku-ji",
                "wikidata": "Q188783",
                "opening_hours": "Mo-Su 09:00-17:00",
                "website": "https://www.shokoku-ji.jp",
                "description": "Famous Zen Buddhist temple",
            },
            "wikipedia_tag": "en:Kinkaku-ji",
            "wikidata_tag": "Q188783",
            "opening_hours": "Mo-Su 09:00-17:00",
            "website": "https://www.shokoku-ji.jp",
            "description": "Famous Zen Buddhist temple",
            "osm_timestamp": "2024-06-15T10:00:00Z",
        },
        {
            "osm_id": "node_1002",
            "name": "Fushimi Inari Shrine",
            "lat": 34.9671,
            "lng": 135.7727,
            "category": "Sightseeing",
            "tags": {
                "name": "Fushimi Inari Shrine",
                "tourism": "attraction",
                "wikipedia": "en:Fushimi_Inari-taisha",
            },
            "wikipedia_tag": "en:Fushimi_Inari-taisha",
            "wikidata_tag": None,
            "opening_hours": None,
            "website": None,
            "description": None,
            "osm_timestamp": "2023-01-10T08:00:00Z",
        },
        {
            "osm_id": "node_1003",
            "name": "Arashiyama Bamboo Grove",
            "lat": 35.0170,
            "lng": 135.6713,
            "category": "Nature",
            "tags": {
                "name": "Arashiyama Bamboo Grove",
                "leisure": "park",
            },
            "wikipedia_tag": None,
            "wikidata_tag": None,
            "opening_hours": None,
            "website": None,
            "description": None,
            "osm_timestamp": "2022-03-01T12:00:00Z",
        },
        {
            "osm_id": "node_1004",
            "name": "Nishiki Market",
            "lat": 35.0050,
            "lng": 135.7650,
            "category": "Food & Cafes",
            "tags": {
                "name": "Nishiki Market",
                "amenity": "restaurant",
                "wikipedia": "en:Nishiki_Market",
                "opening_hours": "Mo-Su 10:00-18:00",
            },
            "wikipedia_tag": "en:Nishiki_Market",
            "wikidata_tag": None,
            "opening_hours": "Mo-Su 10:00-18:00",
            "website": None,
            "description": None,
            "osm_timestamp": "2024-01-20T09:00:00Z",
        },
        {
            "osm_id": "node_1005",
            "name": "Kyoto National Museum",
            "lat": 34.9893,
            "lng": 135.7730,
            "category": "Culture",
            "tags": {
                "name": "Kyoto National Museum",
                "tourism": "museum",
                "wikipedia": "en:Kyoto_National_Museum",
                "wikidata": "Q1140543",
                "opening_hours": "Tu-Su 09:30-17:00",
                "website": "https://www.kyohaku.go.jp",
                "phone": "+81-75-525-2473",
            },
            "wikipedia_tag": "en:Kyoto_National_Museum",
            "wikidata_tag": "Q1140543",
            "opening_hours": "Tu-Su 09:30-17:00",
            "website": "https://www.kyohaku.go.jp",
            "description": None,
            "osm_timestamp": "2024-09-01T14:00:00Z",
        },
        {
            "osm_id": "node_1006",
            "name": "Local Cafe",
            "lat": 35.0100,
            "lng": 135.7600,
            "category": "Food & Cafes",
            "tags": {
                "name": "Local Cafe",
                "amenity": "cafe",
            },
            "wikipedia_tag": None,
            "wikidata_tag": None,
            "opening_hours": None,
            "website": None,
            "description": None,
            "osm_timestamp": None,
        },
    ]


@pytest.fixture
def sample_bbox():
    """Sample bounding box for Kyoto, Japan."""
    return {
        "south": 34.95,
        "north": 35.08,
        "west": 135.65,
        "east": 135.82,
    }


@pytest.fixture
def mock_osrm_matrix():
    """Sample OSRM travel time matrix (seconds) for 3 stops."""
    return {
        "durations": [
            [0, 600, 1200],
            [600, 0, 900],
            [1200, 900, 0],
        ],
        "confidence": "routed",
    }
