"""
爬虫基类 —— 定义通用接口与公共方法。
"""

import asyncio
import random
import hashlib
import logging
from abc import ABC, abstractmethod
from typing import AsyncGenerator
from app.config import settings

logger = logging.getLogger(__name__)


class BaseCrawler(ABC):
    """学术数据库爬虫基类。"""

    def __init__(self, name: str):
        self.name = name
        self.session = None  # 由子类初始化

    def _paper_id(self, title: str, source: str) -> str:
        """基于标题+来源生成唯一ID，实现去重。"""
        raw = f"{source}:{title.strip().lower()}"
        return hashlib.md5(raw.encode()).hexdigest()[:32]

    async def random_delay(self):
        """随机延迟，规避反爬。"""
        delay = random.uniform(
            settings.crawler_request_delay_min,
            settings.crawler_request_delay_max,
        )
        logger.debug(f"[{self.name}] 延迟 {delay:.1f}s")
        await asyncio.sleep(delay)

    @abstractmethod
    async def search(
        self, keywords: list[str], max_results: int, **kwargs
    ) -> AsyncGenerator[dict, None]:
        """
        搜索论文，yield每篇论文的dict。

        子类必须实现此方法。
        每yield一个dict，调用方可通过SSE推送进度。
        """
        ...

    @abstractmethod
    async def download_pdf(self, paper_id: str, paper_info: dict) -> str | None:
        """
        下载论文PDF，返回本地文件路径，失败返回None。

        子类必须实现此方法。
        """
        ...
