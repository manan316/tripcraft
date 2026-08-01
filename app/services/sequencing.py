"""
Per-day stop sequencing — orders stops within a day-cluster for
optimal travel efficiency.

Algorithm:
1. Get travel time matrix from OSRM (or haversine fallback)
2. Build initial order via nearest-neighbor heuristic
3. Improve with 2-opt local search
"""

from app.clients.osrm import get_travel_matrix, haversine_distance_km
from app.core.logging import get_logger

logger = get_logger("sequencing")


def _nearest_neighbor_order(distance_matrix: list[list[float]]) -> list[int]:
    """
    Greedy nearest-neighbor ordering starting from index 0.
    Returns a permutation of indices.
    """
    n = len(distance_matrix)
    if n <= 1:
        return list(range(n))

    visited = [False] * n
    order = [0]
    visited[0] = True

    for _ in range(n - 1):
        current = order[-1]
        best_next = -1
        best_dist = float("inf")

        for j in range(n):
            if not visited[j] and distance_matrix[current][j] < best_dist:
                best_dist = distance_matrix[current][j]
                best_next = j

        if best_next >= 0:
            order.append(best_next)
            visited[best_next] = True

    return order


def _two_opt_improve(order: list[int], distance_matrix: list[list[float]], max_iterations: int = 100) -> list[int]:
    """
    2-opt local search improvement on the ordering.
    Reverses segments to reduce total travel distance.
    """
    n = len(order)
    if n <= 3:
        return order

    improved = list(order)

    def total_distance(route: list[int]) -> float:
        return sum(
            distance_matrix[route[i]][route[i + 1]]
            for i in range(len(route) - 1)
        )

    best_distance = total_distance(improved)

    for iteration in range(max_iterations):
        found_improvement = False
        for i in range(1, n - 1):
            for j in range(i + 1, n):
                new_route = improved[:i] + improved[i:j + 1][::-1] + improved[j + 1:]
                new_distance = total_distance(new_route)
                if new_distance < best_distance - 0.001:
                    improved = new_route
                    best_distance = new_distance
                    found_improvement = True
                    break
            if found_improvement:
                break

        if not found_improvement:
            break

    return improved


async def sequence_stops(stops: list[dict]) -> tuple[list[dict], str]:
    """
    Order a day's stops for optimal travel efficiency.

    Args:
        stops: List of place dicts with lat/lng

    Returns:
        (ordered_stops, routing_confidence)
        - ordered_stops: stops reordered for minimal travel
        - routing_confidence: "routed" if OSRM was used, "estimated" if haversine fallback
    """
    if len(stops) <= 1:
        return stops, "routed"

    # Determine profile based on average distance
    coords = [(s["lat"], s["lng"]) for s in stops]
    avg_dist = 0
    count = 0
    for i in range(len(coords)):
        for j in range(i + 1, len(coords)):
            avg_dist += haversine_distance_km(
                coords[i][0], coords[i][1],
                coords[j][0], coords[j][1],
            )
            count += 1
    avg_dist = avg_dist / count if count > 0 else 0
    profile = "walking" if avg_dist < 2 else "driving"

    # Get travel time matrix
    matrix_result = await get_travel_matrix(coords, profile)
    durations = matrix_result["durations"]
    routing_confidence = matrix_result["confidence"]

    # Build order
    initial_order = _nearest_neighbor_order(durations)
    optimized_order = _two_opt_improve(initial_order, durations)

    # Reorder stops
    ordered = [stops[i] for i in optimized_order]

    # Calculate travel times between consecutive stops
    for i in range(len(ordered) - 1):
        idx_from = optimized_order[i]
        idx_to = optimized_order[i + 1]
        travel_seconds = durations[idx_from][idx_to]
        ordered[i]["travel_time_to_next_minutes"] = max(1, round(travel_seconds / 60))

    # Last stop has no "next"
    ordered[-1]["travel_time_to_next_minutes"] = None

    logger.info(
        "stops_sequenced",
        num_stops=len(ordered),
        profile=profile,
        routing_confidence=routing_confidence,
    )

    return ordered, routing_confidence
