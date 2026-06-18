"""项目统一配置。"""
import os
from pathlib import Path

from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parent.parent
load_dotenv(PROJECT_ROOT / ".env")

DATA_DIR = PROJECT_ROOT / "data"
DATA_DIR.mkdir(exist_ok=True)

SQLITE_PATH = DATA_DIR / "jobs.db"
CHROMA_PATH = DATA_DIR / "chroma_jd_db"
EXPERIENCE_PATH = DATA_DIR / "experience.json"
EXPERIENCE_EXAMPLE_PATH = DATA_DIR / "experience.example.json"

DEEPSEEK_API_KEY = os.getenv("DEEPSEEK_API_KEY", "")
DEEPSEEK_BASE_URL = os.getenv("DEEPSEEK_BASE_URL", "https://api.deepseek.com")
DEEPSEEK_MODEL = os.getenv("DEEPSEEK_MODEL", "deepseek-chat")

DEFAULT_CITY = os.getenv("DEFAULT_CITY", "济南")
SEARCH_KEYWORDS = [
    k.strip() for k in os.getenv("SEARCH_KEYWORDS", "Python开发").split(",") if k.strip()
]

JD_EXPIRE_DAYS = int(os.getenv("JD_EXPIRE_DAYS", "30"))

# 默认使用轻量模型，可通过 .env 切换为 BAAI/bge-large-zh-v1.5
EMBEDDING_MODEL = os.getenv("EMBEDDING_MODEL", "BAAI/bge-small-zh-v1.5")
CHROMA_COLLECTION = "jd_collection"

USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
)

# 爬虫并发与延时
SCRAPE_CONCURRENCY = int(os.getenv("SCRAPE_CONCURRENCY", "3"))
SCRAPE_DELAY_MIN = float(os.getenv("SCRAPE_DELAY_MIN", "1.5"))
SCRAPE_DELAY_MAX = float(os.getenv("SCRAPE_DELAY_MAX", "3.5"))
