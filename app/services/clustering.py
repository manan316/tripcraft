"""
Geographic clustering — assigns top-scoring places to day-clusters.

Uses k-means (scikit-learn) on lat/lng coordinates, k = number of days.
Handles uneven clusters and insufficient data gracefully.
"""

import numpy as np
from sklearn.cluster import KMeans

from app.core.logging import get_logger

logger = get_logger("clustering")

# Target stops per day by pace setting
PACE_TARGETS = {
    "relaxed": 3,
    "balanced": 5,
    "packed": 7,
}


def cluster_places(
    places: list[dict],
    num_days: int,
    pace: str = "balanced",
) -> tuple[list[list[dict]], list[str]]:
    """
    Cluster places into day-groups using k-means on geographic coordinates.

    Args:
        places: Scored and ranked places (highest score first)
        num_days: Number of days in the itinerary
        pace: "relaxed" | "balanced" | "packed"

    Returns:
        (day_clusters, warnings)
        - day_clusters: list of lists, one per day, each containing place dicts
        - warnings: list of warning messages about data limitations
    """
    warnings: list[str] = []
    target_per_day = PACE_TARGETS.get(pace, 5)
    min_per_day = 2  # Absolute minimum for a usable day

    # How many total candidates to select for clustering
    total_needed = int(num_days * target_per_day * 1.5)
    candidates = places[:total_needed] if len(places) >= total_needed else places

    # Handle insufficient data
    if len(candidates) < num_days * min_per_day:
        effective_days = max(1, len(candidates) // min_per_day)
        if effective_days < num_days:
            warnings.append(
                f"Limited OSM data coverage for this destination. "
                f"Generated {effective_days} day(s) instead of {num_days} "
                f"(only {len(candidates)} quality places found)."
            )
            num_days = effective_days

    if len(candidates) == 0:
        warnings.append("No places found for the given destination and preferences.")
        return [], warnings

    if num_days == 1:
        # No need to cluster — just cap to target
        capped = candidates[:target_per_day]
        return [capped], warnings

    # Extract coordinates for k-means
    coords = np.array([[p["lat"], p["lng"]] for p in candidates])

    # Run k-means
    k = min(num_days, len(candidates))
    kmeans = KMeans(n_clusters=k, n_init=10, random_state=42)
    labels = kmeans.fit_predict(coords)

    # Group places by cluster
    clusters: dict[int, list[dict]] = {i: [] for i in range(k)}
    for place, label in zip(candidates, labels):
        clusters[label].append(place)

    # Balance clusters: cap overfilled clusters and reassign overflow
    # to nearest under-filled clusters
    day_clusters = _balance_clusters(clusters, target_per_day, coords, kmeans.cluster_centers_)

    # Sort each day's cluster by score (highest first, sequencing will reorder geographically later)
    for cluster in day_clusters:
        cluster.sort(key=lambda p: p.get("score", 0), reverse=True)
        # Cap each day to target stops
        if len(cluster) > target_per_day:
            cluster[:] = cluster[:target_per_day]

    # Check for underfilled days
    for i, cluster in enumerate(day_clusters):
        if len(cluster) < min_per_day:
            warnings.append(
                f"Day {i + 1} has fewer stops than the target pace "
                f"({len(cluster)} vs {target_per_day}) due to limited nearby places."
            )

    logger.info(
        "clustering_complete",
        num_days=len(day_clusters),
        stops_per_day=[len(c) for c in day_clusters],
        total_candidates=len(candidates),
    )

    return day_clusters, warnings


def _balance_clusters(
    clusters: dict[int, list[dict]],
    target_per_day: int,
    coords: np.ndarray,
    centers: np.ndarray,
) -> list[list[dict]]:
    """
    Balance cluster sizes by reassigning places from overfull to nearest underfull clusters.
    """
    max_size = target_per_day + 2  # Allow slight overflow

    # Convert to list of lists
    day_clusters = [clusters[i] for i in sorted(clusters.keys())]

    # Identify overfull and underfull clusters
    for _ in range(5):  # Max iterations to prevent infinite loop
        overfull = [(i, c) for i, c in enumerate(day_clusters) if len(c) > max_size]
        underfull = [(i, c) for i, c in enumerate(day_clusters) if len(c) < target_per_day - 1]

        if not overfull or not underfull:
            break

        for oi, ocluster in overfull:
            excess = ocluster[max_size:]
            ocluster[:] = ocluster[:max_size]

            for place in excess:
                # Find nearest underfull cluster
                place_coord = np.array([place["lat"], place["lng"]])
                min_dist = float("inf")
                best_ui = -1

                for ui, ucluster in underfull:
                    if ui == oi:
                        continue
                    center_dist = np.linalg.norm(place_coord - centers[ui])
                    if center_dist < min_dist:
                        min_dist = center_dist
                        best_ui = ui

                if best_ui >= 0:
                    day_clusters[best_ui].append(place)

    return day_clusters
