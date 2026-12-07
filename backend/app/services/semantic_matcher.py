"""Reusable lazy semantic similarity service with safe rule-based fallback."""

import logging
import threading
from typing import Any

import numpy as np

from app.core.config import get_settings

logger = logging.getLogger(__name__)


class SemanticMatcherService:
    """Lazy-loading wrapper around an open-source sentence embedding model."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._model: Any = None
        self._load_attempted: bool = False
        self._available: bool = False
        self._model_name: str = get_settings().SEMANTIC_MODEL_NAME

    @property
    def model_name(self) -> str:
        return self._model_name

    def _ensure_loaded(self) -> bool:
        settings = get_settings()
        if not settings.ENABLE_SEMANTIC_MATCHING:
            return False

        if self._load_attempted and self._model_name == settings.SEMANTIC_MODEL_NAME:
            return self._available

        with self._lock:
            if (
                self._load_attempted
                and self._model_name == settings.SEMANTIC_MODEL_NAME
            ):
                return self._available

            self._model_name = settings.SEMANTIC_MODEL_NAME
            self._load_attempted = True
            self._available = False
            self._model = None

            try:
                from sentence_transformers import SentenceTransformer

                self._model = SentenceTransformer(self._model_name)
                self._available = True
                logger.info(
                    "Loaded local semantic embedding model '%s'.",
                    self._model_name,
                )
            except Exception as exc:
                logger.warning(
                    "Semantic model '%s' unavailable (%s); falling back to rule-based matching.",
                    self._model_name,
                    exc,
                )
                self._available = False
                self._model = None

            return self._available

    def compute_similarity_scores(
        self, query_text: str, candidate_texts: list[str]
    ) -> list[float | None]:
        """Return 0-100 cosine similarity per candidate, or None when semantic model is unavailable."""
        if not candidate_texts or not query_text.strip():
            return [None for _ in candidate_texts]

        if not self._ensure_loaded() or self._model is None:
            return [None for _ in candidate_texts]

        try:
            query_vec = self._model.encode(
                query_text, convert_to_numpy=True, normalize_embeddings=True
            )
            non_empty_indices = [
                idx for idx, txt in enumerate(candidate_texts) if txt.strip()
            ]
            results: list[float | None] = [None for _ in candidate_texts]
            if not non_empty_indices:
                return results

            non_empty_texts = [candidate_texts[idx] for idx in non_empty_indices]
            cand_vecs = self._model.encode(
                non_empty_texts, convert_to_numpy=True, normalize_embeddings=True
            )

            for pos, orig_idx in enumerate(non_empty_indices):
                sim = float(np.dot(query_vec, cand_vecs[pos]))
                # Clamp negative cosine to 0 and scale [0, 1] -> [0, 100]
                results[orig_idx] = round(max(0.0, min(1.0, sim)) * 100.0, 2)

            return results
        except Exception as exc:
            logger.warning("Semantic encoding failed; using rule-based fallback: %s", exc)
            return [None for _ in candidate_texts]

    def reset_for_testing(self) -> None:
        """Reset cached model state (useful for unit tests)."""
        with self._lock:
            self._model = None
            self._load_attempted = False
            self._available = False


semantic_matcher = SemanticMatcherService()
