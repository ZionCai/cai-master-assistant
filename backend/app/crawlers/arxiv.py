"""
arXiv API爬虫 —— 通过官方API获取论文元数据，开放数据库，无反爬问题。
"""

import logging
import httpx
from typing import AsyncGenerator
from app.crawlers.base import BaseCrawler
from app.config import settings

logger = logging.getLogger(__name__)

ARXIV_API_URL = "http://export.arxiv.org/api/query"


class ArxivCrawler(BaseCrawler):
    """arXiv论文搜索与PDF下载。"""

    def __init__(self):
        super().__init__("arxiv")
        self.session = httpx.AsyncClient(timeout=30.0)

    async def search(
        self, keywords: list[str], max_results: int = 30, year_filter: dict = None
    ) -> AsyncGenerator[dict, None]:
        search_query = " AND ".join(f'all:"{kw}"' for kw in keywords)
        params = {
            "search_query": search_query,
            "start": 0,
            "max_results": min(max_results, 50),
            "sortBy": "relevance",
            "sortOrder": "descending",
        }

        logger.info(f"[arXiv] 搜索: {search_query[:100]}...")
        try:
            resp = await self.session.get(ARXIV_API_URL, params=params)
            resp.raise_for_status()
        except httpx.HTTPError as e:
            logger.error(f"[arXiv] 请求失败: {e}")
            return

        from xml.etree import ElementTree as ET
        ns = {
            "atom": "http://www.w3.org/2005/Atom",
            "arxiv": "http://arxiv.org/schemas/atom",
        }

        try:
            root = ET.fromstring(resp.text)
        except ET.ParseError as e:
            logger.error(f"[arXiv] XML解析失败: {e}")
            return

        count = 0
        for entry in root.findall("atom:entry", ns):
            title_el = entry.find("atom:title", ns)
            summary_el = entry.find("atom:summary", ns)
            published_el = entry.find("atom:published", ns)
            link_el = entry.find("atom:id", ns)

            title = title_el.text.strip().replace("\n", " ") if title_el is not None else ""
            summary = summary_el.text.strip().replace("\n", " ") if summary_el is not None else ""
            published = published_el.text if published_el is not None else ""
            paper_url = link_el.text.strip() if link_el is not None else ""

            year = int(published[:4]) if published else None

            # 年份过滤
            if year_filter and year:
                op = year_filter.get("operator")
                fy = year_filter.get("year")
                if op == "gte" and year < fy:
                    continue
                if op == "lte" and year > fy:
                    continue
                if op == "eq" and year != fy:
                    continue

            authors = []
            for author_el in entry.findall("atom:author", ns):
                name_el = author_el.find("atom:name", ns)
                if name_el is not None and name_el.text:
                    authors.append(name_el.text.strip())

            paper_id = self._paper_id(title, "arxiv")

            paper = {
                "id": paper_id,
                "title": title,
                "authors": authors,
                "abstract": summary,
                "keywords": [],
                "source": "arxiv",
                "source_url": paper_url,
                "year": year,
                "journal": "arXiv",
                "doi": None,
                "pdf_url": paper_url.replace("/abs/", "/pdf/") + ".pdf" if "/abs/" in paper_url else None,
            }
            count += 1
            yield paper

        logger.info(f"[arXiv] 搜索完成，找到 {count} 篇")

    async def download_pdf(self, paper_id: str, paper_info: dict) -> str | None:
        pdf_url = paper_info.get("pdf_url")
        if not pdf_url:
            logger.warning(f"[arXiv] 无PDF链接: {paper_id}")
            return None

        save_path = settings.pdf_dir / f"{paper_id}.pdf"
        if save_path.exists():
            return str(save_path)

        try:
            resp = await self.session.get(pdf_url)
            resp.raise_for_status()
            save_path.write_bytes(resp.content)
            logger.info(f"[arXiv] PDF下载成功: {paper_id}")
            return str(save_path)
        except Exception as e:
            logger.error(f"[arXiv] PDF下载失败: {paper_id}, {e}")
            return None

    async def close(self):
        await self.session.aclose()
