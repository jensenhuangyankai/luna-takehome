from __future__ import annotations

import hashlib

import numpy as np


def embed_text(text: str, dim: int = 32) -> list[float]:
    """
    Deterministic embedding using hashing so it works offline.
    Replace with OpenAI/Anthropic/Groq embeddings in production.
    """
    seed = int(hashlib.sha256(text.encode("utf-8")).hexdigest(), 16) % (2**32)
    rng = np.random.default_rng(seed)
    vector = rng.standard_normal(dim)
    normalized = vector / np.linalg.norm(vector)
    return normalized.tolist()

