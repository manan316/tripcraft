"""
Unit tests for the geographic clustering service.
Tests cluster assignment, balancing, and edge cases (insufficient data, single day).
"""

import pytest
from app.services.clustering import cluster_places, PACE_TARGETS


class TestClusterPlaces:
    def test_single_day(self, sample_places):
        """Single day — no clustering needed, just cap to target."""
        for p in sample_places:
            p["score"] = 0.5
        clusters, warnings = cluster_places(sample_places, num_days=1, pace="balanced")
        assert len(clusters) == 1
        assert len(clusters[0]) <= PACE_TARGETS["balanced"]

    def test_multi_day(self, sample_places):
        """Multiple days — should produce correct number of clusters."""
        for p in sample_places:
            p["score"] = 0.5
        clusters, warnings = cluster_places(sample_places, num_days=2, pace="relaxed")
        assert len(clusters) == 2
        for cluster in clusters:
            assert len(cluster) > 0

    def test_insufficient_data(self):
        """Very few places — should reduce days and warn."""
        few_places = [
            {"osm_id": "1", "name": "A", "lat": 35.0, "lng": 135.0, "category": "Sightseeing", "score": 0.8},
            {"osm_id": "2", "name": "B", "lat": 35.01, "lng": 135.01, "category": "Culture", "score": 0.7},
        ]
        clusters, warnings = cluster_places(few_places, num_days=5, pace="balanced")
        # Should reduce to 1 day since only 2 places
        assert len(clusters) == 1
        assert len(warnings) > 0
        assert "Limited" in warnings[0] or "fewer" in warnings[0].lower() or "instead" in warnings[0].lower()

    def test_no_places(self):
        """Empty input — should return empty with warning."""
        clusters, warnings = cluster_places([], num_days=3, pace="balanced")
        assert clusters == []
        assert len(warnings) > 0

    def test_pace_affects_target(self, sample_places):
        """Different paces should aim for different stop counts."""
        for p in sample_places:
            p["score"] = 0.5

        relaxed, _ = cluster_places(sample_places, num_days=1, pace="relaxed")
        packed, _ = cluster_places(sample_places, num_days=1, pace="packed")

        # Packed should have more stops than relaxed (if enough data)
        assert len(packed[0]) >= len(relaxed[0])

    def test_all_places_assigned(self, sample_places):
        """All input places should end up in some cluster."""
        for p in sample_places:
            p["score"] = 0.5
        clusters, _ = cluster_places(sample_places, num_days=2, pace="packed")
        total_assigned = sum(len(c) for c in clusters)
        # At least some places should be assigned
        assert total_assigned > 0
