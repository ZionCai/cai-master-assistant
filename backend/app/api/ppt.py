"""
PPT生成API —— 支持 HTML 幻灯片 + PPTX 导出 + AI修改 + 模板套用。
"""

import json
import logging
from uuid import uuid4
from pathlib import Path
from fastapi import APIRouter, HTTPException, UploadFile, File
from fastapi.responses import FileResponse, StreamingResponse
from app.config import settings
from app.schemas.paper import PPTGenerateRequest, PPTResponse, ModifyPPTRequest, TemplateInfo, PPTGenerateFromTopicRequest
from app.services.ppt_service import generate_pptx
from app.services.html_slide_service import generate_html_slides, _parse_sections
from app.services.modify_service import modify_ppt_content_stream, _call_llm_stream
from app.services.template_manager import parse_template, fill_template, init_template_dir

logger = logging.getLogger(__name__)
router = APIRouter()

_ppt_store: dict[str, dict] = {}  # ppt_id -> {path, sections, title, format, variant}
_template_store: dict[str, dict] = {}  # template_id -> {path, filename, metadata}


# ============================================================
# PPT 生成
# ============================================================

@router.post("/ppt/generate", response_model=PPTResponse)
async def generate_ppt(req: PPTGenerateRequest):
    """生成答辩PPT。支持 HTML/PPTX 双格式，可选使用用户上传的模板。"""
    ppt_id = str(uuid4())
    ext = "html" if req.format == "html" else "pptx"
    output_path = settings.temp_dir / f"{ppt_id}.{ext}"
    sections = _parse_sections(req.review_content, req.slide_count)

    try:
        # 如果有用户上传的模板且格式为 pptx，使用模板填充
        active_template = _get_active_template()
        if active_template and req.format == "pptx":
            fill_template(
                template_path=active_template["path"],
                sections=sections,
                title=req.title,
                output_path=str(output_path),
            )
        elif req.format == "html":
            generate_html_slides(
                review_content=req.review_content,
                title=req.title,
                variant=req.variant,
                output_path=str(output_path),
                slide_count=req.slide_count,
                include_toc=req.include_toc,
                include_charts=req.include_charts,
                include_end=req.include_end,
            )
        else:
            generate_pptx(
                review_content=req.review_content,
                title=req.title,
                template=req.variant if req.variant in ("academic", "swiss", "dark") else "academic",
                color_scheme="blue",
                slide_count=req.slide_count,
                include_charts=req.include_charts,
                include_toc=req.include_toc,
                include_end=req.include_end,
                output_path=str(output_path),
            )
    except Exception as e:
        logger.exception("PPT生成失败")
        raise HTTPException(status_code=500, detail=f"PPT生成失败: {str(e)}")

    # 保存元数据用于后续修改
    slides_data = [{"index": i, "title": s[0], "content": s[1][:1000]} for i, s in enumerate(sections)]
    _ppt_store[ppt_id] = {
        "path": str(output_path),
        "sections": sections,
        "slides_data": slides_data,
        "title": req.title,
        "format": req.format,
        "variant": req.variant,
        "review_content": req.review_content,
    }

    logger.info("PPT生成成功: %s (格式: %s, 变体: %s, 模板: %s)",
                ppt_id, req.format, req.variant, bool(active_template))

    return PPTResponse(
        ppt_id=ppt_id,
        download_url=f"/api/ppt/{ppt_id}/download",
        message=f"PPT生成成功 ({req.format.upper()}, {req.variant})",
    )


# ============================================================
# PPT 从主题直接生成（独立板块）
# ============================================================

TOPIC_SYSTEM_PROMPT = """你是一位资深的演示文稿内容策划专家，专门为学术和商务场景制作高质量的演示文稿大纲。

用户会给你一个主题描述，你需要：
1. 深度理解主题：分析主题的核心概念、关键背景、应用场景
2. 生成 {slide_count} 个章节（每个章节以 ## 标题开头）
3. 每个章节下包含3-5个具体、有深度的要点（用 - 列表标记）
4. 要点要求：具体数据或案例支撑、避免空洞套话、贴合实际应用
5. 适合学术或商务演示场景
6. 直接输出Markdown格式，不需要前言和结语
7. 内容要层层递进：背景→问题→方法→分析→结论"""

MARKDOWN_ENRICH_PROMPT = """你是一位演示文稿优化专家。用户提供了一份Markdown格式的演示文稿草稿，你需要对其进行增强优化。

要求：
1. 保持原有的 ## 章节结构
2. 对每个章节的内容进行充实：补充具体案例、数据、应用场景
3. 将过于简略的要点展开为有深度的分析
4. 修正表述不清或逻辑跳跃的地方
5. 为每个章节补充1-2个更具体的要点
6. 直接输出优化后的完整Markdown，保持结构不变"""


def _detect_input_type(content: str) -> str:
    """检测输入类型：markdown（含## 标题）或 topic（纯文本主题）。"""
    import re
    # 检测是否有Markdown二级标题
    if re.search(r'^##\s+', content, re.MULTILINE):
        return "markdown"
    # 检测是否有明显的内容结构（多个段落、列表等）
    if len(content.split('\n')) >= 5:
        return "markdown"
    return "topic"


@router.post("/ppt/generate_from_topic", response_model=PPTResponse)
async def generate_ppt_from_topic(req: PPTGenerateFromTopicRequest):
    """
    独立PPT生成板块：智能识别输入类型。
    - Markdown内容：直接解析章节结构，可选DeepSeek深度增强
    - 纯文本主题：DeepSeek生成结构化内容后创建PPT
    """
    input_type = _detect_input_type(req.content)
    ppt_id = str(uuid4())
    logger.info("PPT生成: type=%s, deep_analysis=%s, content_len=%d",
                input_type, req.deep_analysis, len(req.content))

    if input_type == "markdown":
        # Markdown模式：解析现有结构
        sections = _parse_sections(req.content, req.slide_count)
        # 从内容中提取标题（取第一个## 标题的前文本或第一行）
        title = req.content.split('\n')[0].lstrip('#').strip()[:80] or "演示文稿"
        # 截取前80字符作为标题
        for line in req.content.split('\n'):
            if line.strip() and not line.startswith('#'):
                title = line.strip()[:80]
                break

        generated_content = req.content

        # 可选DeepSeek增强
        if req.deep_analysis and settings.llm_api_key:
            try:
                enrich_msg = f"请优化以下演示文稿大纲：\n\n{req.content[:8000]}"
                enrich_parts = []
                async for chunk in _call_llm_stream(MARKDOWN_ENRICH_PROMPT, enrich_msg):
                    enrich_parts.append(chunk)
                enriched = "".join(enrich_parts)
                if enriched.strip():
                    generated_content = enriched
                    sections = _parse_sections(generated_content, req.slide_count)
                    logger.info("DeepSeek增强完成: %d 章节", len(sections))
            except Exception as e:
                logger.warning("DeepSeek增强失败，使用原始内容: %s", e)

    else:
        # 主题模式：DeepSeek从零生成内容
        if not settings.llm_api_key:
            raise HTTPException(status_code=400, detail="需要配置DeepSeek API Key才能从主题生成PPT，请粘贴Markdown格式内容或配置API Key")

        prompt = TOPIC_SYSTEM_PROMPT.replace("{slide_count}", str(req.slide_count))
        user_msg = f"请为主题「{req.content}」生成一份演示文稿大纲。要求内容充实、贴合实际、有深度，共约{req.slide_count}页。"
        content_parts = []
        try:
            async for chunk in _call_llm_stream(prompt, user_msg):
                content_parts.append(chunk)
            generated_content = "".join(content_parts)
            sections = _parse_sections(generated_content, req.slide_count)
            title = req.content[:80]
        except Exception as e:
            logger.exception("DeepSeek内容生成失败")
            raise HTTPException(status_code=500, detail=f"AI内容生成失败: {str(e)}")

    if not sections:
        sections = [(req.content[:80], req.content[:500])]

    # 生成PPT
    ext = "html" if req.format == "html" else "pptx"
    output_path = settings.temp_dir / f"{ppt_id}.{ext}"

    try:
        if req.format == "html":
            generate_html_slides(generated_content, title, req.variant, str(output_path),
                                 req.slide_count, req.include_toc, req.include_charts, req.include_end)
        else:
            generate_pptx(generated_content, title,
                          req.variant if req.variant in ("academic", "swiss", "dark") else "academic",
                          "blue", req.slide_count, req.include_charts, req.include_toc, req.include_end,
                          output_path=str(output_path))
    except Exception as e:
        logger.exception("PPT生成失败")
        raise HTTPException(status_code=500, detail=f"PPT生成失败: {str(e)}")

    slides_data = [{"index": i, "title": s[0], "content": s[1][:1000]} for i, s in enumerate(sections)]
    _ppt_store[ppt_id] = {
        "path": str(output_path), "sections": sections, "slides_data": slides_data,
        "title": title, "format": req.format, "variant": req.variant,
        "review_content": generated_content,
    }

    logger.info("PPT生成成功: %s (type=%s, %d页)", ppt_id, input_type, len(sections))
    return PPTResponse(
        ppt_id=ppt_id,
        download_url=f"/api/ppt/{ppt_id}/download",
        message=f"PPT生成成功 ({req.format.upper()}, {req.variant}, {len(sections)}页, 模式: {input_type})",
    )


# ============================================================
# PPT 下载
# ============================================================

@router.get("/ppt/{ppt_id}/download")
async def download_ppt(ppt_id: str):
    """下载生成的PPT文件（HTML或PPTX）。"""
    entry = _ppt_store.get(ppt_id)
    if not entry:
        raise HTTPException(status_code=404, detail="PPT不存在或已过期")

    path = Path(entry["path"])
    if not path.exists():
        raise HTTPException(status_code=404, detail="PPT文件已被删除")

    is_html = path.suffix == ".html"
    media_type = "text/html; charset=utf-8" if is_html else \
        "application/vnd.openxmlformats-officedocument.presentationml.presentation"
    filename = "文献综述报告.html" if is_html else "文献综述报告.pptx"

    return FileResponse(path=str(path), media_type=media_type, filename=filename)


# ============================================================
# PPT AI 修改
# ============================================================

@router.post("/ppt/modify")
async def modify_ppt(req: ModifyPPTRequest):
    """
    基于用户修改指令，对已生成的PPT进行AI迭代修改。
    通过SSE流式返回修改后的JSON结构，前端收到后重新生成PPT。
    """
    entry = _ppt_store.get(req.ppt_id)
    if not entry:
        raise HTTPException(status_code=404, detail="PPT不存在或已过期")

    slides_data = entry.get("slides_data", [])

    async def event_stream():
        try:
            full = ""
            async for chunk in modify_ppt_content_stream(slides_data, req.instruction):
                full += chunk
                yield f"data: {json.dumps({'content': chunk}, ensure_ascii=False)}\n\n"

            # 尝试解析修改后的JSON
            try:
                # 提取JSON（LLM可能包裹在```json ... ```中）
                json_text = full.strip()
                if "```" in json_text:
                    json_text = json_text.split("```")[1]
                    if json_text.startswith("json"):
                        json_text = json_text[4:]
                    json_text = json_text.strip()
                modified_slides = json.loads(json_text)

                # 用修改后的结构重新生成PPT
                new_sections = [
                    (s.get("title", f"第{i+1}页"), s.get("content", ""))
                    for i, s in enumerate(modified_slides)
                ]

                # 保存修改后的数据
                entry["sections"] = new_sections
                entry["slides_data"] = modified_slides

                # 重新生成HTML/PPTX
                output_path = entry["path"]
                if entry["format"] == "html":
                    content = "\n\n".join([f"## {t}\n{c}" for t, c in new_sections])
                    generate_html_slides(content, entry["title"], entry["variant"],
                                         output_path, len(new_sections) + 3)
                else:
                    content = "\n\n".join([f"## {t}\n{c}" for t, c in new_sections])
                    generate_pptx(content, entry["title"],
                                  entry.get("variant", "academic"),
                                  "blue", len(new_sections) + 3,
                                  output_path=output_path)

                yield f"data: {json.dumps({'done': True, 'regenerated': True}, ensure_ascii=False)}\n\n"
            except (json.JSONDecodeError, IndexError) as e:
                logger.warning("修改后的JSON解析失败: %s", e)
                yield f"data: {json.dumps({'done': True, 'regenerated': False, 'error': 'JSON解析失败，请重试'}, ensure_ascii=False)}\n\n"

        except Exception as e:
            logger.exception("PPT修改异常")
            yield f"data: {json.dumps({'error': str(e)}, ensure_ascii=False)}\n\n"

    return StreamingResponse(
        event_stream(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "Connection": "keep-alive", "X-Accel-Buffering": "no"},
    )


# ============================================================
# 模板管理
# ============================================================

def _get_active_template() -> dict | None:
    """获取当前活跃的用户模板（最后一个上传的）。"""
    if _template_store:
        return list(_template_store.values())[-1]
    return None


@router.post("/ppt/upload_template")
async def upload_template(file: UploadFile = File(...)):
    """上传PPTX模板文件，解析其布局和样式信息。"""
    if not file.filename or not file.filename.lower().endswith(".pptx"):
        raise HTTPException(status_code=400, detail="请上传.pptx格式的模板文件")

    init_template_dir()
    template_id = str(uuid4())
    save_path = TEMPLATE_DIR / f"{template_id}.pptx"

    content = await file.read()
    if len(content) > 20 * 1024 * 1024:
        raise HTTPException(status_code=400, detail="模板文件不能超过20MB")

    save_path.write_bytes(content)

    try:
        metadata = parse_template(str(save_path))
    except Exception as e:
        save_path.unlink()
        raise HTTPException(status_code=422, detail=f"模板解析失败: {str(e)}")

    _template_store[template_id] = {
        "path": str(save_path),
        "filename": file.filename,
        "metadata": metadata,
    }

    logger.info("模板上传成功: %s (%d页)", file.filename, metadata["slide_count"])
    return {
        "template_id": template_id,
        "filename": file.filename,
        "slide_count": metadata["slide_count"],
        "theme_colors": metadata["theme_colors"],
        "fonts": metadata["fonts"],
        "message": f"模板「{file.filename}」上传成功",
    }


@router.get("/ppt/template", response_model=TemplateInfo)
async def get_template():
    """获取当前活跃模板的信息。"""
    active = _get_active_template()
    if not active:
        return TemplateInfo(template_id=None, filename=None, slide_count=0, theme_colors=[], fonts={})

    meta = active["metadata"]
    return TemplateInfo(
        template_id=meta["template_id"],
        filename=active["filename"],
        slide_count=meta["slide_count"],
        theme_colors=meta["theme_colors"],
        fonts=meta["fonts"],
    )


@router.delete("/ppt/template")
async def delete_template():
    """清除当前模板。"""
    active = _get_active_template()
    if active:
        template_id = active["metadata"]["template_id"]
        path = Path(active["path"])
        if path.exists():
            path.unlink()
        _template_store.clear()
        logger.info("模板已清除: %s", template_id)
        return {"message": "模板已清除"}
    return {"message": "没有活跃的模板"}


# 复用 template_manager 的 TEMPLATE_DIR
TEMPLATE_DIR = Path("./data/templates")
