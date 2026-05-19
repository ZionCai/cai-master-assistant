"""
搜索API —— 在已上传的论文中进行全文检索。
"""

import logging
from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from app.database import get_db
from app.models.paper import Paper
from app.schemas.paper import SearchRequest, PaperResponse

logger = logging.getLogger(__name__)
router = APIRouter()


@router.post("/search", response_model=list[PaperResponse])
async def search_papers(req: SearchRequest, db: AsyncSession = Depends(get_db)):
    """
    在已上传论文的标题、摘要和全文中进行检索。

    返回匹配度排序的结果列表。
    """
    query = req.query.strip()
    if not query:
        return []

    logger.info(f"检索: '{query}'")

    # 获取所有论文
    result = await db.execute(
        select(Paper).order_by(Paper.created_at.desc())
    )
    all_papers = result.scalars().all()

    if not all_papers:
        return []

    # 在Python中进行灵活的全文匹配和评分
    scored = []
    for paper in all_papers:
        score = 0
        text_lower = paper.title.lower() + " " + paper.abstract.lower() + " " + paper.full_text.lower()
        query_lower = query.lower()

        # 精确匹配
        if query_lower in paper.title.lower():
            score += 100
        if query_lower in paper.abstract.lower():
            score += 50
        if query_lower in paper.full_text.lower():
            score += 30

        # 关键词分拆匹配
        terms = query_lower.split()
        for term in terms:
            if len(term) < 2:
                continue
            count = text_lower.count(term)
            if count > 0:
                score += count * 5

        # 关键词匹配
        for kw in paper.keywords:
            if query_lower in kw.lower() or kw.lower() in query_lower:
                score += 40

        if score > 0:
            scored.append((score, paper))

    # 按分数降序排列
    scored.sort(key=lambda x: x[0], reverse=True)
    results = [p.to_dict() for _, p in scored[: req.max_results]]

    logger.info(f"检索 '{query}' 匹配 {len(results)} 篇")
    return results
