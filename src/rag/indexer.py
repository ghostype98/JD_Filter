"""JD 向量化索引。"""
from typing import Optional

import chromadb
from langchain_text_splitters import RecursiveCharacterTextSplitter

from config.settings import CHROMA_COLLECTION, CHROMA_PATH
from src.rag.embeddings import encode_texts
from src.storage.db import JobDatabase
from src.storage.models import Job
from src.utils.helpers import logger


class JDIndexer:
    def __init__(self, db: Optional[JobDatabase] = None):
        self.db = db or JobDatabase()
        self._client = chromadb.PersistentClient(path=str(CHROMA_PATH))
        self._collection = self._client.get_or_create_collection(name=CHROMA_COLLECTION)
        self._splitter = RecursiveCharacterTextSplitter(
            chunk_size=500,
            chunk_overlap=50,
            separators=["\n\n", "\n", "。", "；", "，", "、", " "],
        )

    def index_job(self, job: Job) -> int:
        """索引单条 JD，返回 chunk 数量。"""
        text = job.jd_text or job.title
        if not text.strip() or job.id is None:
            return 0

        chunks = self._splitter.split_text(text)
        if not chunks:
            return 0

        embeddings = encode_texts(chunks)
        ids = [f"{job.id}_chunk_{i}" for i in range(len(chunks))]
        metadatas = [
            {
                "job_id": job.id,
                "title": job.title,
                "company": job.company,
                "salary": job.salary,
                "location": job.location,
                "chunk_idx": i,
                "detail_url": job.detail_url,
            }
            for i in range(len(chunks))
        ]

        self._collection.upsert(
            ids=ids,
            embeddings=embeddings,
            documents=chunks,
            metadatas=metadatas,
        )
        return len(chunks)

    def index_all_unindexed(self) -> dict:
        jobs = self.db.get_unindexed_jobs()
        total_chunks = 0
        indexed_jobs = 0

        for job in jobs:
            count = self.index_job(job)
            if count > 0:
                self.db.mark_indexed(job.id)
                indexed_jobs += 1
                total_chunks += count
                logger.info("已索引 job_id=%d, chunks=%d", job.id, count)

        return {"jobs": indexed_jobs, "chunks": total_chunks, "pending": len(jobs) - indexed_jobs}
