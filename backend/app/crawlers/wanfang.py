"""
万方数据爬虫 (可选的补充数据源)。

# ============================================================================
# 法律风险声明 (LEGAL NOTICE)
# ============================================================================
# 本爬虫模块仅供学术研究和个人学习使用。
# 严禁用于任何商业用途或大规模批量下载行为。
# 使用者应遵守万方数据的服务条款。
# 建议优先使用万方官方API进行数据获取。
# ============================================================================
"""

import logging
from typing import AsyncGenerator
from app.crawlers.base import BaseCrawler

logger = logging.getLogger(__name__)


class WanfangCrawler(BaseCrawler):
    """
    万方数据论文搜索爬虫。

    当前为骨架实现，提供搜索接口的占位。
    完整实现需要处理万方的反爬机制和页面解析。
    """

    def __init__(self):
        super().__init__("wanfang")
        import httpx
        self.session = httpx.AsyncClient(timeout=30.0, follow_redirects=True)

    async def search(
        self, keywords: list[str], max_results: int = 30, **kwargs
    ) -> AsyncGenerator[dict, None]:
        """搜索万方论文 (骨架实现)。"""
        search_query = " ".join(keywords[:5]) if keywords else ""
        if not search_query:
            return

        logger.info(f"[万方] 搜索: '{search_query}'")
        logger.warning("[万方] 万方爬虫为骨架实现，请配置完整接口或使用CNKI/arXiv")

        # 骨架: 不实际发起请求，返回空结果
        # 实际实现需要处理万方的搜索接口和HTML解析
        return
        yield  # noqa — 使函数保持为generator

    async def download_pdf(self, paper_id: str, paper_info: dict) -> str | None:
        logger.warning("[万方] PDF下载为骨架实现")
        return None

    async def close(self):
        await self.session.aclose()
