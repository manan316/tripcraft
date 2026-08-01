"""
Unit tests for the scoring function.
Tests all scoring components and edge cases.
"""

import pytest
from app.services.scorer import (
    score_place,
    score_and_rank_places,
    _tag_completeness_score,
    _wikipedia_score,
    _category_match_score,
    _data_recency_score,
)


class TestTagCompleteness:
    def test_full_tags(self):
        place = {
            "tags": {
                "name": "Test", "description": "Desc", "opening_hours": "Mo-Su",
                "website": "http://x", "wikipedia": "en:X", "wikidata": "Q1",
                "phone": "123", "image": "img.jpg", "addr:street": "Main St",
            }
        }
        score = _tag_completeness_score(place)
        assert score == 1.0

    def test_no_tags(self):
        place = {"tags": {}}
        score = _tag_completeness_score(place)
        assert score == 0.0

    def test_partial_tags(self):
        place = {"tags": {"name": "Test", "wikipedia": "en:X", "website": "http://x"}}
        score = _tag_completeness_score(place)
        assert 0.2 < score < 0.5

    def test_missing_tags_key(self):
        place = {}
        score = _tag_completeness_score(place)
        assert score == 0.0


class TestWikipediaScore:
    def test_has_wikipedia(self):
        place = {"wikipedia_tag": "en:Test", "wikidata_tag": None}
        assert _wikipedia_score(place) == 1.0

    def test_has_wikidata(self):
        place = {"wikipedia_tag": None, "wikidata_tag": "Q123"}
        assert _wikipedia_score(place) == 1.0

    def test_has_both(self):
        place = {"wikipedia_tag": "en:Test", "wikidata_tag": "Q123"}
        assert _wikipedia_score(place) == 1.0

    def test_has_neither(self):
        place = {"wikipedia_tag": None, "wikidata_tag": None}
        assert _wikipedia_score(place) == 0.0


class TestCategoryMatch:
    def test_exact_match(self):
        place = {"category": "Sightseeing"}
        assert _category_match_score(place, ["Sightseeing", "Culture"]) == 1.0

    def test_no_match(self):
        place = {"category": "Nightlife"}
        assert _category_match_score(place, ["Sightseeing", "Culture"]) == 0.3

    def test_no_preferences(self):
        place = {"category": "Sightseeing"}
        score = _category_match_score(place, [])
        assert score == 0.40  # Default weight for Sightseeing


class TestDataRecency:
    def test_recent_edit(self):
        dt = __import__("datetime")
        recent_date = (dt.datetime.now() - dt.timedelta(days=10)).isoformat() + "Z"
        place = {"osm_timestamp": recent_date}
        score = _data_recency_score(place)
        assert score == 1.0

    def test_no_timestamp(self):
        place = {"osm_timestamp": None}
        assert _data_recency_score(place) == 0.5

    def test_very_old(self):
        place = {"osm_timestamp": "2010-01-01T00:00:00Z"}
        score = _data_recency_score(place)
        assert score == 0.1


class TestScorePlace:
    def test_high_quality_place(self, sample_places):
        """Golden Temple has Wikipedia, many tags — should score high."""
        place = sample_places[0]
        score = score_place(place, ["Sightseeing"])
        assert score > 0.7

    def test_low_quality_place(self, sample_places):
        """Local Cafe with minimal tags — should score lower."""
        place = sample_places[5]
        score = score_place(place, ["Sightseeing"])
        assert score < 0.4

    def test_score_in_range(self, sample_places):
        for place in sample_places:
            score = score_place(place, ["Sightseeing"])
            assert 0 <= score <= 1


class TestScoreAndRank:
    def test_returns_sorted(self, sample_places):
        ranked = score_and_rank_places(sample_places, ["Sightseeing"])
        scores = [p["score"] for p in ranked]
        assert scores == sorted(scores, reverse=True)

    def test_all_have_scores(self, sample_places):
        ranked = score_and_rank_places(sample_places, [])
        for place in ranked:
            assert "score" in place
            assert isinstance(place["score"], float)

    def test_empty_list(self):
        ranked = score_and_rank_places([], ["Sightseeing"])
        assert ranked == []
