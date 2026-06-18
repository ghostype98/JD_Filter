"""SQLite 存储层。"""
import sqlite3
from datetime import datetime, timedelta
from pathlib import Path
from typing import Optional

from config.settings import JD_EXPIRE_DAYS, SQLITE_PATH
from src.storage.models import Job


class JobDatabase:
    def __init__(self, db_path: Path = SQLITE_PATH):
        self.db_path = db_path
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_db()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn

    def _init_db(self) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS jobs (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    title TEXT NOT NULL,
                    salary TEXT,
                    company TEXT,
                    location TEXT,
                    jd_text TEXT,
                    detail_url TEXT UNIQUE NOT NULL,
                    search_keyword TEXT,
                    crawl_time TEXT NOT NULL,
                    indexed INTEGER DEFAULT 0
                )
                """
            )
            conn.execute(
                "CREATE INDEX IF NOT EXISTS idx_jobs_crawl_time ON jobs(crawl_time)"
            )
            conn.execute(
                "CREATE INDEX IF NOT EXISTS idx_jobs_indexed ON jobs(indexed)"
            )

    def insert_job(self, job: Job) -> bool:
        """插入职位，detail_url 重复则跳过。返回是否成功插入。"""
        with self._connect() as conn:
            try:
                conn.execute(
                    """
                    INSERT INTO jobs (
                        title, salary, company, location, jd_text,
                        detail_url, search_keyword, crawl_time, indexed
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        job.title,
                        job.salary,
                        job.company,
                        job.location,
                        job.jd_text,
                        job.detail_url,
                        job.search_keyword,
                        job.crawl_time,
                        int(job.indexed),
                    ),
                )
                return True
            except sqlite3.IntegrityError:
                return False

    def get_job_by_id(self, job_id: int) -> Optional[Job]:
        with self._connect() as conn:
            row = conn.execute("SELECT * FROM jobs WHERE id = ?", (job_id,)).fetchone()
            if row is None:
                return None
            return self._row_to_job(row)

    def get_unindexed_jobs(self) -> list[Job]:
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT * FROM jobs WHERE indexed = 0 ORDER BY crawl_time DESC"
            ).fetchall()
            return [self._row_to_job(r) for r in rows]

    def mark_indexed(self, job_id: int) -> None:
        with self._connect() as conn:
            conn.execute("UPDATE jobs SET indexed = 1 WHERE id = ?", (job_id,))

    def list_jobs(
        self,
        keyword: Optional[str] = None,
        limit: int = 50,
        expire_days: Optional[int] = JD_EXPIRE_DAYS,
    ) -> list[Job]:
        query = "SELECT * FROM jobs WHERE 1=1"
        params: list = []

        if expire_days is not None:
            cutoff = (datetime.now() - timedelta(days=expire_days)).isoformat()
            query += " AND crawl_time >= ?"
            params.append(cutoff)

        if keyword:
            query += " AND (title LIKE ? OR search_keyword LIKE ? OR company LIKE ?)"
            like = f"%{keyword}%"
            params.extend([like, like, like])

        query += " ORDER BY crawl_time DESC LIMIT ?"
        params.append(limit)

        with self._connect() as conn:
            rows = conn.execute(query, params).fetchall()
            return [self._row_to_job(r) for r in rows]

    def count_jobs(self, expire_days: Optional[int] = JD_EXPIRE_DAYS) -> int:
        query = "SELECT COUNT(*) FROM jobs WHERE 1=1"
        params: list = []
        if expire_days is not None:
            cutoff = (datetime.now() - timedelta(days=expire_days)).isoformat()
            query += " AND crawl_time >= ?"
            params.append(cutoff)

        with self._connect() as conn:
            return conn.execute(query, params).fetchone()[0]

    def count_unindexed(self) -> int:
        with self._connect() as conn:
            return conn.execute("SELECT COUNT(*) FROM jobs WHERE indexed = 0").fetchone()[0]

    def bulk_insert(self, jobs: list[Job]) -> tuple[int, int]:
        """批量插入，返回 (新增数, 跳过数)。"""
        inserted = skipped = 0
        for job in jobs:
            if self.insert_job(job):
                inserted += 1
            else:
                skipped += 1
        return inserted, skipped

    def get_stats(self, expire_days: Optional[int] = JD_EXPIRE_DAYS) -> dict:
        """返回库内统计信息。"""
        with self._connect() as conn:
            params: list = []
            where = "WHERE 1=1"
            if expire_days is not None:
                cutoff = (datetime.now() - timedelta(days=expire_days)).isoformat()
                where += " AND crawl_time >= ?"
                params.append(cutoff)

            total = conn.execute(f"SELECT COUNT(*) FROM jobs {where}", params).fetchone()[0]
            unindexed = conn.execute(
                f"SELECT COUNT(*) FROM jobs {where} AND indexed = 0", params
            ).fetchone()[0]
            keywords = conn.execute(
                f"""
                SELECT search_keyword, COUNT(*) as cnt
                FROM jobs {where}
                GROUP BY search_keyword
                ORDER BY cnt DESC
                LIMIT 5
                """,
                params,
            ).fetchall()

        return {
            "total": total,
            "unindexed": unindexed,
            "top_keywords": [(r["search_keyword"], r["cnt"]) for r in keywords],
        }

    @staticmethod
    def _row_to_job(row: sqlite3.Row) -> Job:
        return Job(
            id=row["id"],
            title=row["title"] or "",
            salary=row["salary"] or "",
            company=row["company"] or "",
            location=row["location"] or "",
            jd_text=row["jd_text"] or "",
            detail_url=row["detail_url"] or "",
            search_keyword=row["search_keyword"] or "",
            crawl_time=row["crawl_time"] or "",
            indexed=bool(row["indexed"]),
        )
