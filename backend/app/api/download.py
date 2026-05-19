"""
论文文件下载API —— 下载已上传的原始文件。
"""

import logging
from pathlib import Path
from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import FileResponse
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.database import get_db
from app.models.paper import Paper

logger = logging.getLogger(__name__)
router = APIRouter()


@router.get("/papers/{paper_id}/download")
async def download_paper(paper_id: str, db: AsyncSession = Depends(get_db)):
    """下载已上传的论文原始文件。"""
    result = await db.execute(select(Paper).where(Paper.id == paper_id))
    paper = result.scalar_one_or_none()
    if not paper:
        raise HTTPException(status_code=404, detail="论文不存在")

    if not paper.file_path:
        raise HTTPException(status_code=404, detail="该论文无本地文件")

    file_path = Path(paper.file_path)
    if not file_path.exists():
        raise HTTPException(status_code=404, detail="文件已被删除")

    media_types = {
        "pdf": "application/pdf",
        "docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        "doc": "application/msword",
        "txt": "text/plain",
    }
    media_type = media_types.get(paper.file_type, "application/octet-stream")

    return FileResponse(
        path=str(file_path),
        media_type=media_type,
        filename=f"{paper.title[:50]}.{paper.file_type}",
    )
