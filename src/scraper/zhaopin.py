"""智联招聘 Playwright 爬虫。"""
import asyncio
import re
from dataclasses import dataclass
from datetime import datetime
from typing import Optional
from urllib.parse import quote

from playwright.async_api import Browser, BrowserContext, Page, async_playwright

from config.settings import SCRAPE_CONCURRENCY, SCRAPE_DELAY_MAX, SCRAPE_DELAY_MIN, USER_AGENT
from src.scraper.base import BaseScraper
from src.storage.models import Job
from src.utils.helpers import logger, random_delay, retry_async

SELECTORS = {
    "job_card": ".joblist-box__item",
    "title_link": ".joblist-item__title a",
    "salary": ".joblist-item__salary",
    "company": ".joblist-item__company a, .joblist-item__company-name",
    "location": ".joblist-item__location, .joblist-item__bottom span",
    "next_btn": ".soupager a:last-child, .btn-next, .pagination a.next",
    "jd_content": (
        ".describtion__detail-content, "
        ".job-sec-text, "
        ".summary-plane__content, "
        "[class*='job-detail']"
    ),
}


@dataclass
class JobCard:
    title: str
    salary: str
    company: str
    location: str
    detail_url: str


class ZhaopinScraper(BaseScraper):
    def __init__(self):
        self._browser: Optional[Browser] = None
        self._playwright = None

    async def _ensure_browser(self, headless: bool = True) -> Browser:
        if self._browser is None:
            self._playwright = await async_playwright().start()
            self._browser = await self._playwright.chromium.launch(headless=headless)
        return self._browser

    async def close(self) -> None:
        if self._browser:
            await self._browser.close()
            self._browser = None
        if self._playwright:
            await self._playwright.stop()
            self._playwright = None

    async def search(
        self,
        keyword: str,
        city: str,
        max_pages: int = 5,
        headless: bool = True,
    ) -> list[Job]:
        browser = await self._ensure_browser(headless=headless)
        context = await browser.new_context(user_agent=USER_AGENT)
        page = await context.new_page()
        jobs: list[Job] = []

        try:
            url = f"https://sou.zhaopin.com/?jl={quote(city)}&kw={quote(keyword)}"
            logger.info("访问搜索页: %s", url)
            await page.goto(url, wait_until="domcontentloaded", timeout=30000)
            await random_delay(SCRAPE_DELAY_MIN, SCRAPE_DELAY_MAX)

            for page_num in range(1, max_pages + 1):
                logger.info("采集第 %d 页", page_num)
                cards = await self._parse_list_page(page)
                page_jobs = await self._fetch_jobs_from_cards(cards, keyword, context)
                jobs.extend(page_jobs)

                if page_num >= max_pages:
                    break

                if not await self._go_next_page(page):
                    logger.info("没有更多页面")
                    break
                await random_delay(SCRAPE_DELAY_MIN, SCRAPE_DELAY_MAX)
        finally:
            await context.close()

        return jobs

    @retry_async(max_retries=3)
    async def _parse_list_page(self, page: Page) -> list[JobCard]:
        await page.wait_for_selector(SELECTORS["job_card"], timeout=15000)
        cards = await page.query_selector_all(SELECTORS["job_card"])
        results: list[JobCard] = []

        for card in cards:
            try:
                title_el = await card.query_selector(SELECTORS["title_link"])
                if not title_el:
                    continue

                detail_url = await title_el.get_attribute("href") or ""
                if not detail_url:
                    continue

                detail_url = self._normalize_url(detail_url)
                salary_el = await card.query_selector(SELECTORS["salary"])
                company_el = await card.query_selector(SELECTORS["company"])
                location_el = await card.query_selector(SELECTORS["location"])

                results.append(
                    JobCard(
                        title=(await title_el.inner_text()).strip(),
                        salary=(await salary_el.inner_text()).strip() if salary_el else "",
                        company=(await company_el.inner_text()).strip() if company_el else "",
                        location=(await location_el.inner_text()).strip() if location_el else "",
                        detail_url=detail_url,
                    )
                )
            except Exception as exc:
                logger.warning("解析列表卡片失败: %s", exc)

        return results

    async def _fetch_jobs_from_cards(
        self,
        cards: list[JobCard],
        keyword: str,
        context: BrowserContext,
    ) -> list[Job]:
        semaphore = asyncio.Semaphore(SCRAPE_CONCURRENCY)
        tasks = [self._fetch_one_job(card, keyword, context, semaphore) for card in cards]
        results = await asyncio.gather(*tasks, return_exceptions=True)

        jobs: list[Job] = []
        for result in results:
            if isinstance(result, Job):
                jobs.append(result)
            elif isinstance(result, Exception):
                logger.warning("采集职位失败: %s", result)
        return jobs

    async def _fetch_one_job(
        self,
        card: JobCard,
        keyword: str,
        context: BrowserContext,
        semaphore: asyncio.Semaphore,
    ) -> Job:
        async with semaphore:
            await random_delay(SCRAPE_DELAY_MIN, SCRAPE_DELAY_MAX)
            jd_text = await self.fetch_jd_detail(card.detail_url, context)
            return Job(
                title=card.title,
                salary=card.salary,
                company=card.company,
                location=card.location,
                jd_text=jd_text,
                detail_url=card.detail_url,
                search_keyword=keyword,
                crawl_time=datetime.now().isoformat(),
            )

    async def fetch_jd_detail(self, detail_url: str, context=None) -> str:
        if context is None:
            browser = await self._ensure_browser()
            context = await browser.new_context(user_agent=USER_AGENT)

        detail_page = await context.new_page()
        try:
            await detail_page.goto(detail_url, wait_until="domcontentloaded", timeout=20000)
            await random_delay(1, 2)

            for selector in SELECTORS["jd_content"].split(", "):
                el = await detail_page.query_selector(selector.strip())
                if el:
                    text = await el.inner_text()
                    if text and len(text.strip()) > 20:
                        return text.strip()

            body = await detail_page.inner_text("body")
            return self._clean_jd_text(body)
        except Exception as exc:
            logger.warning("获取详情失败 %s: %s", detail_url, exc)
            return ""
        finally:
            await detail_page.close()

    async def _go_next_page(self, page: Page) -> bool:
        for selector in SELECTORS["next_btn"].split(", "):
            btn = await page.query_selector(selector.strip())
            if not btn:
                continue
            cls = await btn.get_attribute("class") or ""
            if "disabled" in cls:
                return False
            try:
                await btn.click()
                await page.wait_for_load_state("domcontentloaded")
                await random_delay(SCRAPE_DELAY_MIN, SCRAPE_DELAY_MAX)
                return True
            except Exception:
                continue
        return False

    @staticmethod
    def _normalize_url(url: str) -> str:
        if url.startswith("//"):
            return "https:" + url
        if url.startswith("/"):
            return "https://www.zhaopin.com" + url
        return url

    @staticmethod
    def _clean_jd_text(text: str) -> str:
        lines = [ln.strip() for ln in text.splitlines() if ln.strip()]
        filtered = [ln for ln in lines if not re.search(r"登录|注册|下载APP|扫码", ln)]
        return "\n".join(filtered[:80])
