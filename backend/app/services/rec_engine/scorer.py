from __future__ import annotations

from dataclasses import dataclass

from ...utils.geo import haversine_distance


@dataclass
class ScoreWeights:
    vector: float = 0.6
    social: float = 0.3
    proximity: float = 0.1


class Scorer:
    """
    Blends embedding, social, and geo signals into a single score.
    """

    def __init__(self, weights: ScoreWeights | None = None) -> None:
        self.weights = weights or ScoreWeights()

    def blend(
        self,
        vector_score: float,
        social_score: float,
        user_coords: tuple[float, float] | None,
        place_coords: tuple[float, float] | None,
    ) -> float:
        proximity_score = 0.0
        if user_coords and place_coords:
            distance_km = haversine_distance(
                user_coords[0],
                user_coords[1],
                place_coords[0],
                place_coords[1],
            )
            proximity_score = max(0.0, 1.0 - min(distance_km, 2000) / 2000)

        total = (
            vector_score * self.weights.vector
            + social_score * self.weights.social
            + proximity_score * self.weights.proximity
        )
        return round(min(total, 1.0), 3)

