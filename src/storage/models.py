"""职位数据模型。"""
from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional


@dataclass
class Job:
    title: str
    salary: str
    company: str
    location: str
    jd_text: str
    detail_url: str
    search_keyword: str
    crawl_time: str = field(default_factory=lambda: datetime.now().isoformat())
    id: Optional[int] = None
    indexed: bool = False

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "title": self.title,
            "salary": self.salary,
            "company": self.company,
            "location": self.location,
            "jd_text": self.jd_text,
            "detail_url": self.detail_url,
            "search_keyword": self.search_keyword,
            "crawl_time": self.crawl_time,
            "indexed": self.indexed,
        }

    @classmethod
    def from_row(cls, row: tuple, columns: list[str]) -> "Job":
        data = dict(zip(columns, row))
        return cls(
            id=data.get("id"),
            title=data.get("title", ""),
            salary=data.get("salary", ""),
            company=data.get("company", ""),
            location=data.get("location", ""),
            jd_text=data.get("jd_text", ""),
            detail_url=data.get("detail_url", ""),
            search_keyword=data.get("search_keyword", ""),
            crawl_time=data.get("crawl_time", ""),
            indexed=bool(data.get("indexed", 0)),
        )
