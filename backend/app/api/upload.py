"""
论文上传API —— 支持PDF/DOCX/TXT文件上传与解析。
文件保存到临时目录，处理完毕后定时清理。
"""

import os
import uuid
import asyncio
import logging
from pathlib import Path
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, delete
from app.database import get_db
from app.models.paper import Paper
from app.schemas.paper import PaperResponse, PaperUploadResponse
from app.services.text_extractor import extract_text
from app.config import settings

logger = logging.getLogger(__name__)
router = APIRouter()

ALLOWED_EXTENSIONS = {".pdf", ".docx", ".doc", ".txt"}
TEMP_CLEANUP_DELAY = 30 * 60  # 30分钟


async def _schedule_cleanup(file_path: str, delay: int = TEMP_CLEANUP_DELAY):
    """延迟清理临时文件。"""
    await asyncio.sleep(delay)
    try:
        path = Path(file_path)
        if path.exists():
            path.unlink()
            logger.debug("临时文件已清理: %s", file_path)
    except Exception as e:
        logger.warning("清理临时文件失败: %s - %s", file_path, e)


@router.post("/papers/upload", response_model=PaperUploadResponse)
async def upload_paper(
    file: UploadFile = File(...),
    db: AsyncSession = Depends(get_db),
):
    """
    上传论文文件（PDF/DOCX/TXT），自动提取全文内容。
    文件保存到临时目录，30分钟后自动清理。
    """
    if not file.filename:
        raise HTTPException(status_code=400, detail="文件名不能为空")

    ext = Path(file.filename).suffix.lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail=f"不支持的文件格式: {ext}，仅支持 {', '.join(ALLOWED_EXTENSIONS)}",
        )

    paper_id = str(uuid.uuid4())
    file_type = ext.lstrip(".")
    if file_type == "doc":
        file_type = "docx"
    save_name = f"{paper_id}{ext}"
    save_path = settings.temp_dir / save_name

    content = await file.read()
    if len(content) > 50 * 1024 * 1024:
        raise HTTPException(status_code=400, detail="文件大小不能超过50MB")

    save_path.write_bytes(content)
    logger.info("文件已保存到临时目录: %s (%d bytes)", save_name, len(content))

    original_filename = Path(file.filename).stem

    try:
        paper_data = extract_text(str(save_path), file_type, original_filename)
    except Exception as e:
        if save_path.exists():
            save_path.unlink()
        raise HTTPException(status_code=422, detail=f"文本提取失败: {str(e)}")

    paper = Paper(
        id=paper_id,
        title=original_filename,
        abstract=paper_data["abstract"][:3000],
        full_text=paper_data["full_text"],
        keywords=paper_data["keywords"],
        file_type=file_type,
        file_path=str(save_path),
        year=paper_data.get("year"),
        source="upload",
    )
    db.add(paper)
    await db.commit()
    await db.refresh(paper)

    # 后台调度清理临时文件
    asyncio.create_task(_schedule_cleanup(str(save_path)))

    logger.info("论文入库: %s (全文%d字, 30分钟后清理临时文件)", paper.title, len(paper.full_text))

    return PaperUploadResponse(
        id=paper.id,
        title=paper.title,
        file_type=paper.file_type,
        full_text_length=len(paper.full_text),
        message=f"上传成功，提取全文 {len(paper.full_text)} 字符",
    )


@router.get("/papers", response_model=list[PaperResponse])
async def list_papers(db: AsyncSession = Depends(get_db)):
    """获取所有已上传的论文列表。"""
    result = await db.execute(
        select(Paper).order_by(Paper.created_at.desc())
    )
    papers = result.scalars().all()
    return [p.to_dict() for p in papers]


@router.get("/papers/{paper_id}", response_model=PaperResponse)
async def get_paper(paper_id: str, db: AsyncSession = Depends(get_db)):
    """获取单篇论文详情（含全文）。"""
    result = await db.execute(select(Paper).where(Paper.id == paper_id))
    paper = result.scalar_one_or_none()
    if not paper:
        raise HTTPException(status_code=404, detail="论文不存在")
    return paper.to_dict(include_full_text=True)


@router.delete("/papers/{paper_id}")
async def delete_paper(paper_id: str, db: AsyncSession = Depends(get_db)):
    """删除已上传的论文及其文件。"""
    result = await db.execute(select(Paper).where(Paper.id == paper_id))
    paper = result.scalar_one_or_none()
    if not paper:
        raise HTTPException(status_code=404, detail="论文不存在")

    if paper.file_path:
        file_path = Path(paper.file_path)
        if file_path.exists():
            file_path.unlink()

    await db.execute(delete(Paper).where(Paper.id == paper_id))
    await db.commit()
    return {"message": f"已删除: {paper.title}"}
