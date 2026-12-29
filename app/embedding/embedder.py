from functools import lru_cache
import threading

from sentence_transformers import SentenceTransformer

from app import config

_lock = threading.Lock()


@lru_cache(maxsize=1)
def _model():
    return SentenceTransformer(config.EMBEDDING_MODEL)


def embed(texts):
    with _lock:
        return _model().encode(texts, batch_size=32, normalize_embeddings=True).tolist()


@lru_cache(maxsize=256)
def embed_query(query):
    return tuple(embed([query])[0])
