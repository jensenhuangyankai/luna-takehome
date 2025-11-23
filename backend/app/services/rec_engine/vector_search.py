from __future__ import annotations

from typing import Any

import numpy as np
from supabase import Client


class VectorSearch:
    """
    Executes pgvector similarity queries with Supabase.
    Falls back to numpy cosine similarity when a direct query is not available.
    """

    def __init__(self, client: Client) -> None:
        self.client = client

    def places_by_embedding(
        self,
        embedding: list[float],
        limit: int = 5,
    ) -> list[dict[str, Any]]:
        payload = {"embedding": embedding, "limit": limit}
        try:
            response = (
                self.client.rpc("match_places", payload)  # stored proc optional
                if hasattr(self.client, "rpc")
                else None
            )
            if response and response.data:
                return response.data
        except Exception:  # pragma: no cover
            pass
        # fallback: fetch places and rank in-memory
        places = self.client.table("places").select("*").limit(100).execute().data
        return self._rank_locally(places, embedding, limit)

    def _rank_locally(
        self, places: list[dict[str, Any]], embedding: list[float], limit: int
    ) -> list[dict[str, Any]]:
        emb = np.array(embedding)
        ranked = sorted(
            places,
            key=lambda place: self._cosine_similarity(emb, place.get("embedding")),
            reverse=True,
        )
        return ranked[:limit]

    @staticmethod
    def _cosine_similarity(vector: np.ndarray, candidate: list[float] | None) -> float:
        if not candidate:
            return 0.0
        candidate_arr = np.array(candidate)
        denom = np.linalg.norm(vector) * np.linalg.norm(candidate_arr)
        if denom == 0:
            return 0.0
        return float(np.dot(vector, candidate_arr) / denom)

