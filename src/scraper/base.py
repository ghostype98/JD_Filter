"""爬虫抽象基类，便于后续扩展 BOSS 等平台。"""
from abc import ABC, abstractmethod
from typing import Optional

from src.storage.models import Job


class BaseScraper(ABC):
    @abstractmethod
    async def search(
        self,
        keyword: str,
        city: str,
        max_pages: int = 5,
        headless: bool = True,
    ) -> list[Job]:
        """搜索并返回职位列表。"""

    @abstractmethod
    async def fetch_jd_detail(self, detail_url: str) -> str:
        """获取职位详情页 JD 全文。"""
