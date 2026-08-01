"""
Integration tests for API endpoints using mocked external clients.

IMPORTANT: All external API calls (Nominatim, Overpass, OSRM, Wikipedia)
are mocked. Tests never hit real public servers.
"""

import pytest
from unittest.mock import patch, AsyncMock
from httpx import AsyncClient, ASGITransport

# We need to mock Redis before importing the app
from unittest.mock import MagicMock


@pytest.fixture
def mock_redis():
    """Mock Redis by clearing the in-memory dictionary."""
    with patch("app.core.redis._cache_store", new={}):
        yield


@pytest.fixture
def mock_nominatim():
    """Mock Nominatim geocoding client."""
    with patch("app.api.geocode.geocode") as mock:
        mock.return_value = {
            "result": {
                "place_id": 123,
                "display_name": "Kyoto, Japan",
                "lat": 35.0116,
                "lng": 135.7681,
                "osm_type": "relation",
                "osm_id": "357794",
                "category": "place",
                "type": "city",
                "importance": 0.75,
                "address_type": "city",
                "bbox": {
                    "south": 34.95,
                    "north": 35.08,
                    "west": 135.65,
                    "east": 135.82,
                },
            }
        }
        yield mock


class TestHealthEndpoint:
    @pytest.mark.asyncio
    async def test_health_check(self, mock_redis):
        from app.main import app

        with patch("app.api.health.async_session_factory", create=True) as mock_db:
            mock_session = AsyncMock()
            mock_db.return_value.__aenter__ = AsyncMock(return_value=mock_session)
            mock_db.return_value.__aexit__ = AsyncMock(return_value=False)

            transport = ASGITransport(app=app)
            async with AsyncClient(transport=transport, base_url="http://test") as ac:
                response = await ac.get("/api/health")

            assert response.status_code == 200
            data = response.json()
            assert data["status"] in ("healthy", "degraded")


class TestGeocodeEndpoint:
    @pytest.mark.asyncio
    async def test_geocode_success(self, mock_redis, mock_nominatim):
        from app.main import app

        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as ac:
            response = await ac.post("/api/geocode", json={"query": "Kyoto"})

        assert response.status_code == 200
        data = response.json()
        assert data["result"]["display_name"] == "Kyoto, Japan"
        assert data["result"]["lat"] == 35.0116

    @pytest.mark.asyncio
    async def test_geocode_empty_query(self, mock_redis):
        from app.main import app

        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as ac:
            response = await ac.post("/api/geocode", json={"query": ""})

        assert response.status_code == 422  # Pydantic validation error


class TestRootEndpoint:
    @pytest.mark.asyncio
    async def test_root(self, mock_redis):
        from app.main import app

        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as ac:
            response = await ac.get("/")

        assert response.status_code == 200
        assert "id=\"root\"" in response.text or "<html" in response.text
