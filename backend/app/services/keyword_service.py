"""
关键词提取服务 —— 基于jieba分词 + TF-IDF实现中文查询的关键词提取。
"""

import re
import jieba
import jieba.analyse
import logging

logger = logging.getLogger(__name__)

# 学术停用词表
STOP_WORDS = set([
    "的", "了", "在", "是", "我", "有", "和", "就", "不", "人", "都", "一",
    "一个", "上", "也", "很", "到", "说", "要", "去", "你", "会", "着",
    "没有", "看", "好", "自己", "这", "找", "关于", "相关", "论文", "文献",
    "研究", "帮", "帮我", "请", "可以", "哪些", "什么", "怎么", "如何",
    "年", "年后", "之前", "之后", "以来", "最近", "近", "最新的",
])

YEAR_PATTERN = re.compile(r"(20\d{2})年?(之前|之后|以来|至今)?")
ENGLISH_TERM_PATTERN = re.compile(r"[A-Za-z][A-Za-z0-9\s\-]{1,40}")


def extract_keywords(query: str, top_k: int = 10) -> dict:
    """
    从自然语言查询中提取关键词和约束条件。

    返回:
        {
            "keywords": ["关键词1", "关键词2", ...],
            "english_terms": ["LLM", "GPT", ...],
            "year_filter": {"operator": "gte", "year": 2023} or None
        }
    """
    result = {
        "keywords": [],
        "english_terms": [],
        "year_filter": None,
    }

    # 提取年份约束
    year_match = YEAR_PATTERN.search(query)
    if year_match:
        year = int(year_match.group(1))
        modifier = year_match.group(2) if year_match.lastindex >= 2 else ""
        if modifier in ("之前",):
            result["year_filter"] = {"operator": "lte", "year": year}
        elif modifier in ("之后", "以来", "至今"):
            result["year_filter"] = {"operator": "gte", "year": year}
        else:
            result["year_filter"] = {"operator": "eq", "year": year}

    # 提取英文术语
    english_terms = ENGLISH_TERM_PATTERN.findall(query)
    result["english_terms"] = [t.strip().lower() for t in english_terms if len(t.strip()) > 1]

    # 去除年份和英文后，用jieba提取中文关键词
    clean_query = YEAR_PATTERN.sub("", query)
    clean_query = ENGLISH_TERM_PATTERN.sub("", clean_query)

    # TF-IDF提取关键词
    raw_keywords = jieba.analyse.extract_tags(clean_query, topK=top_k, withWeight=False)
    result["keywords"] = [kw for kw in raw_keywords if kw not in STOP_WORDS and len(kw) > 1]

    # 特殊学术术语组合 (大模型+幻觉 → 大模型幻觉)
    if len(result["keywords"]) >= 2:
        combined = result["keywords"][0] + result["keywords"][1]
        result["keywords"].insert(0, combined)

    # 加入英文术语
    result["keywords"].extend(result["english_terms"])

    logger.info(f"查询: '{query}' → 关键词: {result['keywords']}, 年份: {result['year_filter']}")
    return result


def make_search_phrase(keywords: list[str], english_terms: list[str]) -> str:
    """生成用于学术数据库搜索的短语。"""
    parts = keywords[:6] + english_terms
    return " ".join(parts) if parts else ""
