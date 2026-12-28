"""
Mock VoyageAI embeddings for lab environments without API keys.
Implements LangChain Embeddings interface with deterministic 1024-dim vectors.
"""

import hashlib
import struct
from typing import List

from langchain_core.embeddings import Embeddings

try:
    from config import EMBEDDING_DIMS
except ImportError:
    EMBEDDING_DIMS = 1024


class MockVoyageEmbeddings(Embeddings):
    """Deterministic mock embeddings compatible with voyage-4-large (1024 dims, dotProduct)."""

    def __init__(self, model: str | None = None, dims: int | None = None, **kwargs):
        self.dims = dims if dims is not None else EMBEDDING_DIMS

    def _embed_one(self, text: str) -> List[float]:
        h = hashlib.sha256(text.encode("utf-8")).digest()
        # Use hash to seed deterministic floats in [-1, 1]
        values = []
        for i in range(0, min(len(h), self.dims * 4), 4):
            chunk = h[i : i + 4].ljust(4, b"\x00")
            val = struct.unpack("<f", chunk)[0]
            values.append(max(-1.0, min(1.0, val)))
        # Pad or trim to exact dims
        while len(values) < self.dims:
            extra = hashlib.sha256((text + str(len(values))).encode()).digest()
            for j in range(0, min(4, len(extra))):
                values.append(((extra[j] / 255.0) * 2 - 1))
        # Normalize for dotProduct (unit vector)
        norm = (sum(x * x for x in values[: self.dims])) ** 0.5 or 1.0
        return [x / norm for x in values[: self.dims]]

    def embed_documents(self, texts: List[str]) -> List[List[float]]:
        return [self._embed_one(t) for t in texts]

    def embed_query(self, text: str) -> List[float]:
        return self._embed_one(text)
