import logging
from typing import List, Tuple

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from backend.config import get_settings

logger = logging.getLogger(__name__)

_st_model = None
_st_attempted = False
_st_backend_name = "not-initialized"


def _load_sentence_transformer():
    global _st_model, _st_attempted, _st_backend_name
    if _st_attempted:
        return _st_model

    _st_attempted = True
    settings = get_settings()
    try:
        from sentence_transformers import SentenceTransformer

        # Always try fast local cache first to avoid multi-minute HuggingFace retry stalls offline
        try:
            _st_model = SentenceTransformer(
                settings.EMBEDDING_MODEL_NAME,
                local_files_only=True,
            )
            _st_backend_name = f"sentence-transformers/{settings.EMBEDDING_MODEL_NAME}"
            return _st_model
        except Exception:
            if not settings.ALLOW_MODEL_DOWNLOAD:
                raise
            import socket

            socket.create_connection(("huggingface.co", 443), timeout=2.0).close()
            _st_model = SentenceTransformer(
                settings.EMBEDDING_MODEL_NAME,
                local_files_only=False,
            )
            _st_backend_name = f"sentence-transformers/{settings.EMBEDDING_MODEL_NAME}"
    except Exception as exc:
        logger.warning(
            "SentenceTransformer '%s' unavailable (%s); using deterministic local TF-IDF/character n-gram fallback.",
            settings.EMBEDDING_MODEL_NAME,
            exc,
        )
        _st_model = None
        _st_backend_name = "local-tfidf-ngram-fallback"
    return _st_model


def get_embedding_backend_name() -> str:
    _load_sentence_transformer()
    return _st_backend_name


def compute_pairwise_semantic_similarity(text_a: str, text_b: str) -> Tuple[float, str]:
    """Compute cosine similarity in [0.0, 1.0] between two texts using SentenceTransformer or local fallback."""
    if not text_a or not text_b or not text_a.strip() or not text_b.strip():
        return 0.0, get_embedding_backend_name()

    model = _load_sentence_transformer()
    if model is not None:
        embeddings = model.encode([text_a, text_b], normalize_embeddings=True)
        sim = float(np.dot(embeddings[0], embeddings[1]))
        return max(0.0, min(1.0, sim)), _st_backend_name

    # Deterministic offline semantic fallback blending word + subword char_wb n-grams
    vec_word = TfidfVectorizer(ngram_range=(1, 2), stop_words="english")
    vec_char = TfidfVectorizer(analyzer="char_wb", ngram_range=(3, 5))
    try:
        m_w = vec_word.fit_transform([text_a, text_b])
        sim_w = float(cosine_similarity(m_w[0:1], m_w[1:2])[0][0])
    except ValueError:
        sim_w = 0.0
    try:
        m_c = vec_char.fit_transform([text_a, text_b])
        sim_c = float(cosine_similarity(m_c[0:1], m_c[1:2])[0][0])
    except ValueError:
        sim_c = 0.0

    blended = 0.65 * sim_w + 0.35 * sim_c
    return max(0.0, min(1.0, blended)), _st_backend_name


def compute_similarity_matrix(queries: List[str], targets: List[str]) -> np.ndarray:
    """Compute len(queries) x len(targets) cosine similarity matrix."""
    if not queries or not targets:
        return np.zeros((len(queries), len(targets)), dtype=float)

    model = _load_sentence_transformer()
    if model is not None:
        q_emb = model.encode(queries, normalize_embeddings=True)
        t_emb = model.encode(targets, normalize_embeddings=True)
        mat = np.matmul(q_emb, t_emb.T)
        return np.clip(mat, 0.0, 1.0)

    corpus = queries + targets
    vec = TfidfVectorizer(analyzer="char_wb", ngram_range=(3, 5))
    mat_tfidf = vec.fit_transform(corpus)
    q_mat = mat_tfidf[: len(queries)]
    t_mat = mat_tfidf[len(queries) :]
    sim = cosine_similarity(q_mat, t_mat)
    return np.clip(sim, 0.0, 1.0)
