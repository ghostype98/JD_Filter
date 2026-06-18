"""嵌入模型单例，避免 Indexer/Retriever 重复加载。"""
from functools import lru_cache
from typing import Optional

from sentence_transformers import SentenceTransformer

from config.settings import EMBEDDING_MODEL
from src.utils.helpers import logger


@lru_cache(maxsize=1)
def get_embedding_model() -> SentenceTransformer:
    logger.info("加载嵌入模型: %s", EMBEDDING_MODEL)
    return SentenceTransformer(EMBEDDING_MODEL)


def encode_texts(texts: list[str], batch_size: int = 32) -> list[list[float]]:
    if not texts:
        return []
    model = get_embedding_model()
    embeddings = model.encode(texts, batch_size=batch_size, show_progress_bar=False)
    return embeddings.tolist()
