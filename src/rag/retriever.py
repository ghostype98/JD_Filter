"""JD 语义检索。"""
from typing import Optional

import chromadb

from config.settings import CHROMA_COLLECTION, CHROMA_PATH
from src.rag.embeddings import encode_texts
from src.utils.helpers import logger


class JDRetriever:
    def __init__(self):
        self._client = chromadb.PersistentClient(path=str(CHROMA_PATH))
        self._collection = self._client.get_or_create_collection(name=CHROMA_COLLECTION)

    def search_jds(
        self,
        query: str,
        top_k: int = 5,
        filters: Optional[dict] = None,
    ) -> list[dict]:
        if not query.strip():
            return []

        try:
            count = self._collection.count()
            if count == 0:
                return []
        except Exception:
            return []

        embedding = encode_texts([query])
        where = filters if filters else None

        try:
            results = self._collection.query(
                query_embeddings=embedding,
                n_results=min(top_k, count),
                where=where,
                include=["documents", "metadatas", "distances"],
            )
        except Exception as exc:
            logger.warning("检索失败: %s", exc)
            return []

        items = []
        if not results or not results.get("ids"):
            return items

        for i, doc_id in enumerate(results["ids"][0]):
            distance = results["distances"][0][i] if results.get("distances") else None
            items.append(
                {
                    "id": doc_id,
                    "document": results["documents"][0][i] if results.get("documents") else "",
                    "metadata": results["metadatas"][0][i] if results.get("metadatas") else {},
                    "distance": distance,
                    "score": round(max(0, 1 - (distance or 1)), 3),
                }
            )
        return items
