"""
# ============================================================================
# 法律风险声明 (LEGAL NOTICE)
# ============================================================================
# 本爬虫模块仅供学术研究和个人学习使用。
# 严禁用于任何商业用途或大规模批量下载行为。
#
# 使用本模块前，请确认您已了解并同意以下条款：
# 1. 使用者应遵守中国知网(CNKI)的服务条款和 robots.txt 规定。
# 2. 使用者应尊重知识产权，仅下载已获授权的论文内容。
# 3. 建议优先通过所在机构的图书馆或CNKI官方API获取论文数据。
# 4. 本模块作者不对任何滥用、侵权或违规使用行为承担法律责任。
# 5. 频繁爬取可能导致IP被封禁，使用者需自行承担相关风险。
#
# 参考链接：
#   - CNKI服务条款: https://www.cnki.net/other/terms.shtml
#   - CNKI robots.txt: https://www.cnki.net/robots.txt
# ============================================================================
"""

import re
import logging
import httpx
from typing import AsyncGenerator
from bs4 import BeautifulSoup
from app.crawlers.base import BaseCrawler
from app.config import settings

logger = logging.getLogger(__name__)

# CNKI搜索接口 (注意: 此接口可能随CNKI网站更新而变化)
CNKI_SEARCH_URL = "https://kns.cnki.net/kns8s/search"
CNKI_DETAIL_URL = "https://kns.cnki.net/kcms2/article/abstract"

# User-Agent池 —— 模拟不同浏览器访问
USER_AGENTS = [
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 14_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.1 Safari/605.1.15",
    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:133.0) Gecko/20100101 Firefox/133.0",
]

# Referer池 —— 模拟来自搜索引擎的自然流量
REFERERS = [
    "https://www.baidu.com/s?wd=",
    "https://scholar.google.com/",
    "https://scholar.google.com.hk/",
    "https://www.bing.com/search?q=",
]


class CNKICrawler(BaseCrawler):
    """
    CNKI学术论文爬虫。

    # ========================================================================
    # 法律风险声明: 本爬虫仅供学术研究和个人学习使用，严禁商业用途。
    # 详细声明请参见本文件顶部的 LEGAL NOTICE 注释块。
    # ========================================================================
    """

    def __init__(self):
        super().__init__("cnki")

        # 使用持久化Session保持Cookie
        self.session = httpx.AsyncClient(
            timeout=30.0,
            follow_redirects=True,
            headers=self._build_headers(),
        )

        # 如果有配置的Cookie，直接注入
        if settings.cnki_cookie:
            self.session.headers["Cookie"] = settings.cnki_cookie
            logger.info("[CNKI] 已加载配置的Cookie")

    def _build_headers(self) -> dict:
        import random

        return {
            "User-Agent": random.choice(USER_AGENTS),
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
            "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
            "Accept-Encoding": "gzip, deflate, br",
            "Connection": "keep-alive",
            "Cache-Control": "max-age=0",
            "Referer": random.choice(REFERERS),
        }

    async def search(
        self,
        keywords: list[str],
        max_results: int = 30,
        year_filter: dict = None,
    ) -> AsyncGenerator[dict, None]:
        """
        搜索CNKI论文。

        使用CNKI的高级检索接口进行搜索。
        每次yield一篇论文的字典数据。
        """
        search_query = " ".join(keywords[:6]) if keywords else ""
        if not search_query:
            logger.warning("[CNKI] 无有效搜索关键词")
            return

        logger.info(f"[CNKI] 搜索: '{search_query}' (最多{max_results}篇)")

        try:
            # Step 1: 访问CNKI首页获取初始Cookie
            await self._init_session()

            # Step 2: 构造并发送搜索请求
            found = 0
            page = 1
            page_size = min(20, max_results)

            while found < max_results:
                results = await self._search_page(search_query, page, page_size, year_filter)
                if not results:
                    break

                for paper_data in results:
                    if found >= max_results:
                        break
                    yield paper_data
                    found += 1

                if len(results) < page_size:
                    break  # 没有更多结果了

                page += 1
                await self.random_delay()

        except httpx.HTTPError as e:
            logger.error(f"[CNKI] 网络请求异常: {e}")
        except Exception as e:
            logger.error(f"[CNKI] 搜索异常: {e}")
        finally:
            logger.info(f"[CNKI] 搜索完成，共找到 {found} 篇")

    async def _init_session(self):
        """初始化会话，获取必要的Cookie。"""
        try:
            # 访问CNKI首页以获取初始Cookie
            resp = await self.session.get(
                "https://www.cnki.net/",
                headers=self._build_headers(),
            )
            if resp.status_code == 200:
                logger.debug("[CNKI] 会话初始化成功")
            else:
                logger.warning(f"[CNKI] 会话初始化返回 {resp.status_code}")
        except Exception as e:
            logger.warning(f"[CNKI] 会话初始化失败: {e}")

    async def _search_page(
        self, query: str, page: int, page_size: int, year_filter: dict = None
    ) -> list[dict]:
        """
        搜索单页结果。

        CNKI实际搜索URL结构较复杂，此处实现基于HTML解析的方案。
        """
        params = {
            "action": "",
            "keyword": query,
            "pageindex": page,
            "pagesize": page_size,
            "searchType": "multiseach",
            "dbcode": "CJFD",  # 中国期刊全文数据库
        }

        # 添加年份过滤
        if year_filter:
            op = year_filter.get("operator")
            fy = year_filter.get("year")
            if op == "gte":
                params["startyear"] = str(fy)
            elif op == "lte":
                params["endyear"] = str(fy)

        try:
            resp = await self.session.get(
                CNKI_SEARCH_URL,
                params=params,
                headers=self._build_headers(),
            )
            resp.raise_for_status()
        except httpx.HTTPError as e:
            logger.error(f"[CNKI] 搜索请求失败 (page={page}): {e}")
            return []

        # 检测验证码页面
        if self._detect_captcha(resp.text):
            logger.warning("[CNKI] 检测到验证码页面，请稍后再试或配置有效的CNKI_COOKIE")
            return []

        # 解析搜索结果
        papers = self._parse_search_results(resp.text)
        logger.debug(f"[CNKI] 第{page}页解析到 {len(papers)} 篇")
        return papers

    def _detect_captcha(self, html: str) -> bool:
        """检测是否遇到了验证码页面。"""
        captcha_indicators = [
            "verifycode",
            "标识码",
            "验证码",
            "请输入验证码",
            "captcha",
            "checkcode",
        ]
        html_lower = html.lower()
        return any(indicator in html_lower for indicator in captcha_indicators)

    def _parse_search_results(self, html: str) -> list[dict]:
        """
        解析CNKI搜索结果页面HTML。

        CNKI的搜索结果DOM结构可能频繁变更，此解析逻辑基于当前
        (2024年)的页面结构实现。如果CNKI改版，可能需要调整选择器。
        """
        soup = BeautifulSoup(html, "lxml")
        papers = []

        # 尝试多种可能的选择器 (CNKI页面结构不稳定)
        result_rows = (
            soup.select("tr.result-row")
            or soup.select("table.result-table tr")
            or soup.select(".result-item")
            or soup.select("div.result")
        )

        for row in result_rows:
            try:
                paper = self._parse_single_result(row)
                if paper and paper.get("title"):
                    papers.append(paper)
            except Exception as e:
                logger.debug(f"[CNKI] 解析单条结果异常: {e}")
                continue

        # 如果结构化解析失败，尝试从页面文本中提取标题
        if not papers:
            papers = self._fallback_text_parse(soup)

        return papers

    def _parse_single_result(self, row) -> dict | None:
        """解析单条搜索结果。"""
        # 提取标题
        title_el = (
            row.select_one("a.title")
            or row.select_one(".title a")
            or row.select_one("a[title]")
        )
        if not title_el:
            return None

        title = (title_el.get("title") or title_el.get_text()).strip()
        if not title:
            return None

        # 提取链接
        url = title_el.get("href", "")
        if url and not url.startswith("http"):
            url = f"https://kns.cnki.net{url}"

        # 提取作者
        authors_text = ""
        authors_el = row.select_one(".author") or row.select_one("td.author")
        if authors_el:
            authors_text = authors_el.get_text(strip=True)

        authors = [a.strip() for a in re.split(r"[;；,，\s]+", authors_text) if a.strip()] if authors_text else []

        # 提取摘要
        abstract = ""
        abstract_el = row.select_one(".abstract") or row.select_one("td.abstract")
        if abstract_el:
            abstract = abstract_el.get_text(strip=True)

        # 提取期刊/来源
        journal = None
        journal_el = row.select_one(".source") or row.select_one("td.source")
        if journal_el:
            journal = journal_el.get_text(strip=True)

        # 提取年份
        year = None
        year_el = row.select_one(".year") or row.select_one("td.year")
        if year_el:
            year_text = year_el.get_text(strip=True)
            year_match = re.search(r"(20\d{2})", year_text)
            if year_match:
                year = int(year_match.group(1))

        # 生成唯一ID
        paper_id = self._paper_id(title, "cnki")

        return {
            "id": paper_id,
            "title": title,
            "authors": authors,
            "abstract": abstract,
            "keywords": [],
            "source": "cnki",
            "source_url": url,
            "year": year,
            "journal": journal,
            "doi": None,
            "pdf_url": None,  # CNKI的PDF链接需要进一步解析
        }

    def _fallback_text_parse(self, soup: BeautifulSoup) -> list[dict]:
        """
        降级解析：当结构化选择器失败时，从页面全文中尝试提取论文信息。

        这种方案不够精确，但能在CNKI改版后提供有限的兼容性。
        """
        text = soup.get_text(separator="\n", strip=True)
        papers = []

        # 尝试按行分割后识别论文标题
        lines = [line.strip() for line in text.split("\n") if len(line.strip()) > 10]
        potential_titles = [line for line in lines if self._looks_like_title(line)]

        for title in potential_titles[:5]:  # 最多取5条，避免误判
            papers.append({
                "id": self._paper_id(title, "cnki"),
                "title": title,
                "authors": [],
                "abstract": "",
                "keywords": [],
                "source": "cnki",
                "source_url": "",
                "year": None,
                "journal": None,
                "doi": None,
                "pdf_url": None,
            })

        return papers

    def _looks_like_title(self, text: str) -> bool:
        """启发式判断文本是否像论文标题。"""
        # 论文标题通常有一定长度，不含HTML标签，以中文/英文为主
        if len(text) < 10 or len(text) > 300:
            return False
        if "<" in text or ">" in text:
            return False
        # 至少包含一些中文字符
        has_chinese = bool(re.search(r"[一-鿿]", text))
        has_english = bool(re.search(r"[A-Za-z]{3,}", text))
        return has_chinese or has_english

    async def download_pdf(self, paper_id: str, paper_info: dict) -> str | None:
        """
        下载CNKI论文PDF。

        # ======================================================================
        # 法律风险声明: 此方法仅供已获授权的论文下载使用。
        # 使用者应确保拥有下载该论文的合法权限（如通过机构订阅）。
        # 严禁用于批量盗取或商业用途。
        # ======================================================================
        """
        source_url = paper_info.get("source_url", "")
        if not source_url:
            logger.warning(f"[CNKI] 无详情链接: {paper_id}")
            return None

        save_path = settings.pdf_dir / f"{paper_id}.pdf"
        if save_path.exists():
            return str(save_path)

        try:
            # Step 1: 访问论文详情页获取PDF下载链接
            await self.random_delay()
            resp = await self.session.get(source_url, headers=self._build_headers())
            resp.raise_for_status()

            if self._detect_captcha(resp.text):
                logger.warning(f"[CNKI] 详情页遇到验证码: {paper_id}")
                return None

            soup = BeautifulSoup(resp.text, "lxml")

            # Step 2: 寻找PDF下载链接
            pdf_url = self._extract_pdf_url(soup)
            if not pdf_url:
                logger.warning(f"[CNKI] 未找到PDF链接: {paper_id}")
                return None

            # Step 3: 下载PDF
            await self.random_delay()
            pdf_resp = await self.session.get(pdf_url, headers=self._build_headers())
            pdf_resp.raise_for_status()

            # 验证是否为有效PDF
            content_type = pdf_resp.headers.get("content-type", "")
            if "pdf" not in content_type.lower() and not pdf_resp.content.startswith(b"%PDF"):
                logger.warning(f"[CNKI] 下载内容非PDF: {paper_id}, content-type={content_type}")
                return None

            save_path.write_bytes(pdf_resp.content)
            logger.info(f"[CNKI] PDF下载成功: {paper_id}")
            return str(save_path)

        except httpx.HTTPError as e:
            logger.error(f"[CNKI] PDF下载网络异常: {paper_id}, {e}")
            return None
        except Exception as e:
            logger.error(f"[CNKI] PDF下载异常: {paper_id}, {e}")
            return None

    def _extract_pdf_url(self, soup: BeautifulSoup) -> str | None:
        """从论文详情页提取PDF下载链接。"""
        # 查找可能的PDF链接
        for a_tag in soup.find_all("a", href=True):
            href = a_tag["href"]
            text = a_tag.get_text(strip=True).lower()
            if "pdf" in text or href.endswith(".pdf") or "download" in text.lower():
                if not href.startswith("http"):
                    href = f"https://kns.cnki.net{href}"
                return href

        # 查找 onclick 中的下载链接
        for el in soup.find_all(attrs={"onclick": True}):
            onclick = el["onclick"]
            match = re.search(r"""['"](https?://[^'"]*\.pdf)['"]""", onclick)
            if match:
                return match.group(1)
            # 也可能是下载函数调用
            match = re.search(r"download\('([^']+)'\)", onclick)
            if match:
                path = match.group(1)
                return f"https://kns.cnki.net{path}" if not path.startswith("http") else path

        return None

    async def close(self):
        await self.session.aclose()
