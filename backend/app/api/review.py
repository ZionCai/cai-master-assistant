"""
文献综述API —— 基于选中的论文生成结构化综述报告 (SSE流式输出)。
"""

import json
import logging
from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.database import get_db
from app.models.paper import Paper
from app.schemas.paper import ReviewRequest, ModifyReviewRequest
from app.services.review_service import generate_review_stream
from app.services.modify_service import modify_review_stream

logger = logging.getLogger(__name__)
router = APIRouter()


@router.post("/review/generate")
async def generate_review(req: ReviewRequest, db: AsyncSession = Depends(get_db)):
    """
    基于勾选的论文生成文献综述。

    接收论文ID列表，获取摘要后调用LLM生成结构化综述，
    通过SSE流式返回Markdown内容。
    """
    # 获取论文数据
    papers = []
    for pid in req.paper_ids:
        result = await db.execute(select(Paper).where(Paper.id == pid))
        paper = result.scalar_one_or_none()
        if paper:
            papers.append(paper.to_dict(include_full_text=True))

    if not papers:
        raise HTTPException(status_code=400, detail="未找到有效的论文数据")

    logger.info(f"开始生成综述，基于 {len(papers)} 篇论文, 风格: {req.style}, 重点: {req.focus}")

    async def event_stream():
        try:
            async for chunk in generate_review_stream(
                papers, req.style, req.focus, req.requirements
            ):
                yield f"data: {json.dumps({'content': chunk}, ensure_ascii=False)}\n\n"
            yield f"data: {json.dumps({'done': True}, ensure_ascii=False)}\n\n"
        except Exception as e:
            logger.exception("综述生成异常")
            yield f"data: {json.dumps({'error': str(e)}, ensure_ascii=False)}\n\n"

    return StreamingResponse(
        event_stream(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )


@router.post("/review/modify")
async def modify_review(req: ModifyReviewRequest):
    """
    基于用户修改指令，对已有综述进行AI迭代修改。
    通过SSE流式返回修改后的Markdown内容。
    """
    logger.info("开始AI修改综述，指令: %s", req.instruction[:100])

    async def event_stream():
        try:
            async for chunk in modify_review_stream(
                req.original_content, req.instruction
            ):
                yield f"data: {json.dumps({'content': chunk}, ensure_ascii=False)}\n\n"
            yield f"data: {json.dumps({'done': True}, ensure_ascii=False)}\n\n"
        except Exception as e:
            logger.exception("综述修改异常")
            yield f"data: {json.dumps({'error': str(e)}, ensure_ascii=False)}\n\n"

    return StreamingResponse(
        event_stream(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )
