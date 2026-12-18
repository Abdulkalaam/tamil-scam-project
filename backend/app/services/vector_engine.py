import hashlib
import json
import logging
import threading
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import faiss
import numpy as np
from sentence_transformers import SentenceTransformer

from app.core.config import Settings
from app.schemas.analysis import SimilarMessage, TokenAttribution
from app.services.text_processor import tokenize_for_attribution

logger = logging.getLogger(__name__)


@dataclass
class SemanticSearchResult:
    similarity_score: float  # 0.0 - 100.0
    max_scam_similarity: float
    max_safe_similarity: float
    similar_messages: List[SimilarMessage]
    scam_category_votes: Dict[str, float]
    neighbor_indices: List[int]
    neighbor_labels: List[str]
    query_embedding: np.ndarray


class VectorSearchEngine:
    """Manages Sentence-Transformer embeddings, FAISS index, and perturbation attribution."""

    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self._lock = threading.Lock()
        self._model: Optional[SentenceTransformer] = None
        self._index: Optional[faiss.IndexFlatIP] = None
        self._records: List[Dict[str, str]] = []
        self._initialized = False

    @property
    def is_ready(self) -> bool:
        return self._initialized and self._model is not None and self._index is not None

    @property
    def index_size(self) -> int:
        return self._index.ntotal if self._index is not None else 0

    def initialize(self) -> None:
        """Load the Sentence-Transformer model and build/load the FAISS index."""
        with self._lock:
            if self._initialized:
                return

            dataset_path = Path(self.settings.DATASET_PATH)
            if not dataset_path.exists():
                raise FileNotFoundError(f"Dataset file not found at {dataset_path}")

            dataset_bytes = dataset_path.read_bytes()
            self._records = json.loads(dataset_bytes.decode("utf-8"))
            if not self._records:
                raise ValueError("SMS dataset is empty; cannot build FAISS index.")

            logger.info("Loading Sentence-Transformer model: %s", self.settings.EMBEDDING_MODEL)
            self._model = SentenceTransformer(self.settings.EMBEDDING_MODEL)

            index_dir = Path(self.settings.FAISS_INDEX_DIR)
            index_dir.mkdir(parents=True, exist_ok=True)
            index_file = index_dir / "sms.faiss"
            meta_file = index_dir / "metadata.json"

            signature = hashlib.sha256(
                dataset_bytes + self.settings.EMBEDDING_MODEL.encode("utf-8")
            ).hexdigest()

            loaded_from_cache = False
            if index_file.exists() and meta_file.exists():
                try:
                    meta = json.loads(meta_file.read_text(encoding="utf-8"))
                    if meta.get("signature") == signature and meta.get("count") == len(self._records):
                        self._index = faiss.read_index(str(index_file))
                        loaded_from_cache = True
                        logger.info("Loaded cached FAISS index (%d vectors).", self._index.ntotal)
                except Exception as exc:
                    logger.warning("Failed to load cached FAISS index, rebuilding: %s", exc)

            if not loaded_from_cache:
                texts = [item["text"] for item in self._records]
                logger.info("Encoding %d dataset messages for FAISS index...", len(texts))
                embeddings = self.encode(texts)
                dim = embeddings.shape[1]
                index = faiss.IndexFlatIP(dim)
                index.add(embeddings)
                self._index = index

                faiss.write_index(index, str(index_file))
                meta_file.write_text(
                    json.dumps(
                        {
                            "signature": signature,
                            "embedding_model": self.settings.EMBEDDING_MODEL,
                            "count": len(self._records),
                            "dimension": dim,
                        },
                        indent=2,
                    ),
                    encoding="utf-8",
                )
                logger.info("Built and persisted FAISS index (%d vectors, dim=%d).", index.ntotal, dim)

            self._initialized = True

    def encode(self, texts: List[str]) -> np.ndarray:
        """Compute L2-normalized float32 embeddings for a list of texts."""
        if self._model is None:
            raise RuntimeError("Sentence-Transformer model is not initialized.")
        vectors = self._model.encode(
            texts,
            batch_size=32,
            normalize_embeddings=True,
            convert_to_numpy=True,
            show_progress_bar=False,
        )
        return np.asarray(vectors, dtype=np.float32)

    def search_similar(self, text: str, top_k: int = 5) -> SemanticSearchResult:
        """Embed text, run FAISS top-k cosine similarity search, and compute similarity score."""
        if not self.is_ready or self._index is None:
            self.initialize()

        assert self._index is not None
        query_vec = self.encode([text])  # shape (1, dim)
        k = min(max(1, top_k), self._index.ntotal)
        scores, indices = self._index.search(query_vec, k)

        similar_messages: List[SimilarMessage] = []
        neighbor_indices: List[int] = []
        neighbor_labels: List[str] = []
        scam_weights = 0.0
        safe_weights = 0.0
        max_scam_sim = 0.0
        max_safe_sim = 0.0
        category_votes: Dict[str, float] = {}

        for raw_score, idx in zip(scores[0], indices[0]):
            if idx < 0 or idx >= len(self._records):
                continue
            sim = float(max(0.0, min(1.0, raw_score)))
            record = self._records[idx]
            label = record["label"]
            weight = sim ** 2  # emphasize close semantic matches

            neighbor_indices.append(int(idx))
            neighbor_labels.append(label)

            if label == "scam":
                scam_weights += weight
                max_scam_sim = max(max_scam_sim, sim)
                cat = record["category"]
                category_votes[cat] = category_votes.get(cat, 0.0) + weight
            else:
                safe_weights += weight
                max_safe_sim = max(max_safe_sim, sim)

            similar_messages.append(
                SimilarMessage(
                    id=record["id"],
                    text=record["text"],
                    label=label,  # type: ignore[arg-type]
                    category=record["category"],
                    language=record["language"],
                    similarity=round(sim, 4),
                )
            )

        total_weights = scam_weights + safe_weights
        if total_weights <= 1e-8:
            weighted_scam_ratio = 0.5
        else:
            weighted_scam_ratio = scam_weights / total_weights

        # Scale raw ratio by semantic strength and margin so weak/ambiguous matches stay moderate
        max_sim = max(max_scam_sim, max_safe_sim)
        strength = min(1.0, max(0.25, max_sim / 0.62))
        margin = max_scam_sim - max_safe_sim
        raw_prob = (0.5 + (weighted_scam_ratio - 0.5) * strength) + (margin * 0.25)
        similarity_score = round(float(max(0.0, min(100.0, raw_prob * 100.0))), 2)

        return SemanticSearchResult(
            similarity_score=similarity_score,
            max_scam_similarity=round(max_scam_sim, 4),
            max_safe_similarity=round(max_safe_sim, 4),
            similar_messages=similar_messages,
            scam_category_votes=category_votes,
            neighbor_indices=neighbor_indices,
            neighbor_labels=neighbor_labels,
            query_embedding=query_vec[0],
        )

    def compute_token_attributions(
        self,
        text: str,
        search_result: SemanticSearchResult,
        max_tokens: int = 28,
    ) -> List[TokenAttribution]:
        """
        Model-based token attribution via batched leave-one-out occlusion.
        Measures how removing each token shifts the embedding's cosine margin
        toward retrieved scam neighbors vs safe neighbors.
        """
        if not self.is_ready or self._index is None:
            return []

        tokens = tokenize_for_attribution(text, max_tokens=max_tokens)
        if len(tokens) < 2:
            return []

        scam_vecs: List[np.ndarray] = []
        safe_vecs: List[np.ndarray] = []
        for idx, label in zip(search_result.neighbor_indices, search_result.neighbor_labels):
            vec = self._index.reconstruct(idx)
            if label == "scam":
                scam_vecs.append(vec)
            else:
                safe_vecs.append(vec)

        # If all top-k neighbors belong to one class, pull up to 3 top neighbors of the opposite class
        if not scam_vecs or not safe_vecs:
            broad_k = min(25, self._index.ntotal)
            _, broad_indices = self._index.search(search_result.query_embedding.reshape(1, -1), broad_k)
            for idx in broad_indices[0]:
                if idx < 0:
                    continue
                lbl = self._records[idx]["label"]
                if lbl == "scam" and len(scam_vecs) < 3:
                    scam_vecs.append(self._index.reconstruct(int(idx)))
                elif lbl == "safe" and len(safe_vecs) < 3:
                    safe_vecs.append(self._index.reconstruct(int(idx)))
                if scam_vecs and safe_vecs:
                    break

        if not scam_vecs or not safe_vecs:
            return []

        scam_mat = np.stack(scam_vecs, axis=0)  # (Ks, D)
        safe_mat = np.stack(safe_vecs, axis=0)  # (Kg, D)

        def margin(vec: np.ndarray) -> float:
            scam_sim = float(np.mean(scam_mat @ vec))
            safe_sim = float(np.mean(safe_mat @ vec))
            return scam_sim - safe_sim

        base_margin = margin(search_result.query_embedding)

        # Build occluded texts in one batch for fast single forward pass
        occluded_texts: List[str] = []
        for _, start, end in tokens:
            occluded = (text[:start] + " " + text[end:]).strip()
            occluded_texts.append(occluded if occluded else text)

        perturbed_vecs = self.encode(occluded_texts)
        raw_deltas: List[Tuple[str, float]] = []
        for (tok, _, _), p_vec in zip(tokens, perturbed_vecs):
            # Positive delta = removing this token lowers scam margin => token pushes toward Scam
            delta = base_margin - margin(p_vec)
            raw_deltas.append((tok, delta))

        max_abs = max((abs(d) for _, d in raw_deltas), default=0.0)
        scale = max(max_abs, 0.012)

        attributions: List[TokenAttribution] = []
        for tok, delta in raw_deltas:
            norm_score = round(float(max(-1.0, min(1.0, delta / scale))), 3)
            if norm_score >= 0.12:
                direction = "scam"
            elif norm_score <= -0.12:
                direction = "safe"
            else:
                direction = "neutral"
            attributions.append(TokenAttribution(token=tok, score=norm_score, direction=direction))

        return attributions
