"""Local multilingual E5 embeddings used to order candidates before Gemini scoring."""
from functools import lru_cache

import numpy as np

from app.core.config import settings

CHUNK_WORDS = 180


@lru_cache(maxsize=1)
def _model():
    """Load one CPU model per worker process; Hugging Face caches the downloaded weights."""
    from sentence_transformers import SentenceTransformer

    return SentenceTransformer(settings.embedding_model, device="cpu")


def _encode(text: str, prefix: str) -> np.ndarray:
    vectors = _model().encode(
        [f"{prefix}: {text}"],
        normalize_embeddings=True,
        show_progress_bar=False,
        convert_to_numpy=True,
    )
    return vectors[0].astype(np.float32, copy=False)


def embed_job(title: str, description: str, criteria: list[dict]) -> list[float]:
    """Embed the job as a retrieval query, including the rubric criteria."""
    criteria_text = "\n".join(
        f"{item['name']}: {item.get('description', '')}" for item in criteria
    )
    query = f"{title}\n{description}\nAranan kriterler:\n{criteria_text}".strip()
    return _encode(query[: settings.max_cv_chars], "query").tolist()


def embed_candidate(text: str) -> list[float]:
    """Embed all of a CV by averaging normalized passage vectors over short chunks."""
    words = text.split()
    if not words:
        raise ValueError("Embedding için CV metni boş")
    chunks = [" ".join(words[i : i + CHUNK_WORDS]) for i in range(0, len(words), CHUNK_WORDS)]
    vectors = _model().encode(
        [f"passage: {chunk}" for chunk in chunks],
        batch_size=32,
        normalize_embeddings=True,
        show_progress_bar=False,
        convert_to_numpy=True,
    )
    mean_vector = np.asarray(vectors, dtype=np.float32).mean(axis=0)
    norm = np.linalg.norm(mean_vector)
    if not norm:
        raise ValueError("CV embedding vektörü üretilemedi")
    return (mean_vector / norm).tolist()
