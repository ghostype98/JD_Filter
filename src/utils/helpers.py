"""通用工具函数。"""
import asyncio
import logging
import random
from functools import wraps
from typing import Callable, TypeVar

T = TypeVar("T")

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger("jd_filter")


async def random_delay(min_sec: float = 2.0, max_sec: float = 5.0) -> None:
    await asyncio.sleep(random.uniform(min_sec, max_sec))


def retry_async(max_retries: int = 3, delay: float = 2.0):
    """异步重试装饰器。"""

    def decorator(func: Callable[..., T]) -> Callable[..., T]:
        @wraps(func)
        async def wrapper(*args, **kwargs):
            last_exc = None
            for attempt in range(1, max_retries + 1):
                try:
                    return await func(*args, **kwargs)
                except Exception as exc:
                    last_exc = exc
                    logger.warning(
                        "%s 第 %d/%d 次失败: %s", func.__name__, attempt, max_retries, exc
                    )
                    if attempt < max_retries:
                        await asyncio.sleep(delay * attempt)
            raise last_exc

        return wrapper

    return decorator
