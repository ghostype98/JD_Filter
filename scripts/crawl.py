"""CLI 采集入口。"""
import argparse
import asyncio

from src.bootstrap import setup_path

setup_path()

from config.settings import DEFAULT_CITY  # noqa: E402
from src.scraper.zhaopin import ZhaopinScraper  # noqa: E402
from src.storage.db import JobDatabase  # noqa: E402
from src.utils.helpers import logger  # noqa: E402


async def main(keyword: str, city: str, pages: int, headless: bool) -> None:
    scraper = ZhaopinScraper()
    db = JobDatabase()
    try:
        logger.info("开始采集: keyword=%s, city=%s, pages=%d", keyword, city, pages)
        jobs = await scraper.search(keyword=keyword, city=city, max_pages=pages, headless=headless)
        inserted, skipped = db.bulk_insert(jobs)
        logger.info("采集完成: 共 %d 条, 新增 %d, 跳过 %d", len(jobs), inserted, skipped)
        print(f"采集完成: 共 {len(jobs)} 条, 新增 {inserted}, 跳过重复 {skipped}")
    finally:
        await scraper.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="智联招聘 JD 采集")
    parser.add_argument("--keyword", "-k", required=True, help="搜索关键词")
    parser.add_argument("--city", "-c", default=DEFAULT_CITY, help="城市")
    parser.add_argument("--pages", "-p", type=int, default=5, help="采集页数")
    parser.add_argument("--headed", action="store_true", help="显示浏览器窗口")
    args = parser.parse_args()
    asyncio.run(main(args.keyword, args.city, args.pages, headless=not args.headed))
