"""
Unit tests for the stop sequencing service.
Tests nearest-neighbor, 2-opt, and single-stop edge cases.
Uses mocked OSRM to avoid hitting the public demo server.
"""

import pytest
from unittest.mock import patch, AsyncMock

from app.services.sequencing import (
    _nearest_neighbor_order,
    _two_opt_improve,
    sequence_stops,
)


class TestNearestNeighbor:
    def test_simple_order(self):
        """Three points in a line — should visit in order."""
        matrix = [
            [0, 1, 10],
            [1, 0, 1],
            [10, 1, 0],
        ]
        order = _nearest_neighbor_order(matrix)
        assert order == [0, 1, 2]

    def test_single_stop(self):
        matrix = [[0]]
        order = _nearest_neighbor_order(matrix)
        assert order == [0]

    def test_two_stops(self):
        matrix = [[0, 5], [5, 0]]
        order = _nearest_neighbor_order(matrix)
        assert order == [0, 1]

    def test_reversed_preference(self):
        """Closer point should be visited first."""
        matrix = [
            [0, 100, 1],
            [100, 0, 50],
            [1, 50, 0],
        ]
        order = _nearest_neighbor_order(matrix)
        # From 0, closest is 2 (distance 1), then from 2, closest is 1 (distance 50)
        assert order == [0, 2, 1]


class TestTwoOpt:
    def test_improves_or_maintains(self):
        """2-opt should never make the route worse."""
        matrix = [
            [0, 10, 20, 5],
            [10, 0, 5, 15],
            [20, 5, 0, 10],
            [5, 15, 10, 0],
        ]
        initial = [0, 1, 2, 3]

        def total_dist(route):
            return sum(matrix[route[i]][route[i + 1]] for i in range(len(route) - 1))

        improved = _two_opt_improve(initial, matrix)
        assert total_dist(improved) <= total_dist(initial)

    def test_short_route_unchanged(self):
        """Routes with ≤3 stops shouldn't change."""
        matrix = [[0, 5, 10], [5, 0, 3], [10, 3, 0]]
        result = _two_opt_improve([0, 1, 2], matrix)
        assert len(result) == 3


class TestSequenceStops:
    @pytest.mark.asyncio
    async def test_single_stop(self):
        """Single stop should return immediately."""
        stops = [{"lat": 35.0, "lng": 135.0, "name": "A"}]
        ordered, confidence = await sequence_stops(stops)
        assert len(ordered) == 1
        assert confidence == "routed"

    @pytest.mark.asyncio
    @patch("app.services.sequencing.get_travel_matrix")
    async def test_multiple_stops_with_mock(self, mock_matrix):
        """Test sequencing with mocked OSRM matrix."""
        mock_matrix.return_value = {
            "durations": [
                [0, 300, 1200],
                [300, 0, 600],
                [1200, 600, 0],
            ],
            "confidence": "routed",
        }

        stops = [
            {"lat": 35.0, "lng": 135.0, "name": "A"},
            {"lat": 35.01, "lng": 135.01, "name": "B"},
            {"lat": 35.02, "lng": 135.02, "name": "C"},
        ]

        ordered, confidence = await sequence_stops(stops)
        assert len(ordered) == 3
        assert confidence == "routed"
        # Last stop should have no travel time to next
        assert ordered[-1].get("travel_time_to_next_minutes") is None

    @pytest.mark.asyncio
    @patch("app.services.sequencing.get_travel_matrix")
    async def test_estimated_fallback(self, mock_matrix):
        """When OSRM returns estimated confidence, it should propagate."""
        mock_matrix.return_value = {
            "durations": [[0, 600], [600, 0]],
            "confidence": "estimated",
        }

        stops = [
            {"lat": 35.0, "lng": 135.0, "name": "A"},
            {"lat": 35.5, "lng": 135.5, "name": "B"},
        ]

        ordered, confidence = await sequence_stops(stops)
        assert confidence == "estimated"
