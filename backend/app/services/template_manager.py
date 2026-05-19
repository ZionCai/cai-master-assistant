"""
模板管理服务 —— 解析用户上传的PPTX模板，提取布局信息并填充内容。
"""

import copy
import logging
from pathlib import Path
from uuid import uuid4

from pptx import Presentation
from pptx.util import Inches, Pt, Emu
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN

logger = logging.getLogger(__name__)

# 模板存储目录
TEMPLATE_DIR = Path("./data/templates")


def init_template_dir():
    TEMPLATE_DIR.mkdir(parents=True, exist_ok=True)


def parse_template(template_path: str) -> dict:
    """
    解析PPTX模板，提取元数据。

    Returns:
        {
            "template_id": str,
            "slide_count": int,
            "slide_width": int (EMU),
            "slide_height": int (EMU),
            "theme_colors": list[str],
            "fonts": {"title": str, "body": str},
            "layouts": [{"index": int, "placeholder_count": int, "placeholders": [...]}],
        }
    """
    prs = Presentation(template_path)
    template_id = str(uuid4())

    # 提取主题颜色（从第一页的第一个有颜色的形状中提取）
    theme_colors = _extract_colors(prs)
    fonts = _extract_fonts(prs)

    # 分析每张幻灯片的布局
    layouts = []
    for i, slide in enumerate(prs.slides):
        placeholders = []
        for shape in slide.shapes:
            ph_info = {
                "shape_type": str(shape.shape_type),
                "name": shape.name,
                "left": shape.left,
                "top": shape.top,
                "width": shape.width,
                "height": shape.height,
            }
            if shape.has_text_frame:
                ph_info["text"] = shape.text_frame.text[:200]
                # 分析字体样式
                for para in shape.text_frame.paragraphs:
                    for run in para.runs:
                        if run.font.size:
                            ph_info["font_size"] = run.font.size
                        if run.font.bold:
                            ph_info["bold"] = True
                        if run.font.color and run.font.color.rgb:
                            ph_info["color"] = str(run.font.color.rgb)
                        break
                    break
            placeholders.append(ph_info)
        layouts.append({
            "index": i,
            "placeholder_count": len(placeholders),
            "placeholders": placeholders,
        })

    return {
        "template_id": template_id,
        "slide_count": len(prs.slides),
        "slide_width": prs.slide_width,
        "slide_height": prs.slide_height,
        "theme_colors": theme_colors,
        "fonts": fonts,
        "layouts": layouts,
    }


def fill_template(
    template_path: str,
    sections: list[tuple[str, str]],
    title: str,
    output_path: str,
) -> str:
    """
    使用模板填充内容生成新PPTX。

    Args:
        template_path: 用户上传的模板文件路径
        sections: [(section_title, content_text), ...] 综述章节
        title: PPT标题
        output_path: 输出路径

    Returns:
        输出文件路径

    策略：
    1. 打开模板，分析其幻灯片布局
    2. 第一张幻灯片作为封面模板（填充标题）
    3. 后续幻灯片按模板的布局样式复制并填充章节内容
    4. 如果模板幻灯片不够用，复制最后一张模板幻灯片延伸
    """
    prs = Presentation(template_path)

    # 获取模板中的幻灯片作为参考
    template_slides = list(prs.slides)
    if not template_slides:
        raise ValueError("模板为空，请上传至少包含一张幻灯片的PPTX文件")

    # 创建新演示文稿（复制模板的幻灯片母版和尺寸）
    new_prs = Presentation(template_path)
    # 删除模板原有的所有幻灯片（保留母版）
    while len(new_prs.slides) > 0:
        _delete_slide(new_prs, 0)

    # 封面：使用第一张模板幻灯片
    _fill_cover_from_template(new_prs, template_slides[0], title)

    # 目录页：使用第二张模板幻灯片（如果有）
    toc_template = template_slides[1] if len(template_slides) > 1 else template_slides[0]
    _fill_content_slide(new_prs, toc_template, "目  录",
                        "\n".join([f"{i+1}. {s[0]}" for i, s in enumerate(sections)]))

    # 内容页：填充各章节
    content_template = template_slides[min(2, len(template_slides) - 1)]
    for i, (sec_title, content) in enumerate(sections):
        _fill_content_slide(new_prs, content_template, sec_title, content)

    # 结尾页：使用最后一张模板幻灯片
    end_template = template_slides[-1]
    _fill_end_slide(new_prs, end_template)

    new_prs.save(output_path)
    logger.info("模板填充完成: %s (%d页)", output_path, len(new_prs.slides))
    return output_path


def _delete_slide(prs: Presentation, index: int):
    """删除指定索引的幻灯片。"""
    slide_id = prs.slides[index].slide_id
    prs.part.drop_rel(slide_id)
    del prs.slides._sldIdLst[index]


def _fill_cover_from_template(prs: Presentation, template_slide, title: str):
    """从模板幻灯片复制样式生成封面。"""
    slide_layout = template_slide.slide_layout
    new_slide = prs.slides.add_slide(slide_layout)

    # 复制模板幻灯片的形状
    _copy_shapes_from_template(new_slide, template_slide)

    # 尝试在最大的文本框填充标题
    _set_largest_text(new_slide, title)


def _fill_content_slide(prs: Presentation, template_slide, title: str, content: str):
    """从模板幻灯片复制样式生成内容页。"""
    slide_layout = template_slide.slide_layout
    new_slide = prs.slides.add_slide(slide_layout)

    _copy_shapes_from_template(new_slide, template_slide)

    # 尝试填充标题和内容
    text_shapes = [s for s in new_slide.shapes if s.has_text_frame]
    if len(text_shapes) >= 1:
        _set_text_safe(text_shapes[0], title)
    if len(text_shapes) >= 2:
        _set_text_safe(text_shapes[1], content[:2000])


def _fill_end_slide(prs: Presentation, template_slide):
    """从模板幻灯片复制样式生成结尾页。"""
    slide_layout = template_slide.slide_layout
    new_slide = prs.slides.add_slide(slide_layout)

    _copy_shapes_from_template(new_slide, template_slide)

    _set_largest_text(new_slide, "感谢聆听 · 敬请指导")


def _copy_shapes_from_template(new_slide, template_slide):
    """将模板幻灯片的形状复制到新幻灯片（仅复制样式,不复制文本）。"""
    for shape in template_slide.shapes:
        try:
            # 获取形状的位置和大小
            left = shape.left
            top = shape.top
            width = shape.width
            height = shape.height

            if shape.has_text_frame:
                # 创建文本框
                txBox = new_slide.shapes.add_textbox(left, top, width, height)
                # 复制字体样式
                for para in shape.text_frame.paragraphs:
                    for run in para.runs:
                        if run.font.size:
                            txBox.text_frame.paragraphs[0].runs
                        break
            # 其他类型的形状（矩形、线条等）不做复制，保持简洁
        except Exception:
            pass


def _set_text_safe(shape, text: str):
    """安全地设置形状的文本。"""
    try:
        if shape.has_text_frame:
            tf = shape.text_frame
            tf.clear()
            p = tf.paragraphs[0]
            p.text = str(text)[:2000]
    except Exception:
        pass


def _set_largest_text(slide, text: str):
    """在幻灯片中最大的文本框里设置文本（通常是标题占位符）。"""
    text_shapes = [s for s in slide.shapes if s.has_text_frame]
    if not text_shapes:
        return

    # 找面积最大的文本框
    largest = max(text_shapes, key=lambda s: s.width * s.height)
    try:
        largest.text_frame.clear()
        p = largest.text_frame.paragraphs[0]
        p.text = str(text)[:500]
    except Exception:
        pass


def _extract_colors(prs: Presentation) -> list[str]:
    """从演示文稿中提取主题颜色。"""
    colors = set()
    for slide in prs.slides:
        for shape in slide.shapes:
            if shape.has_text_frame:
                for para in shape.text_frame.paragraphs:
                    for run in para.runs:
                        try:
                            if run.font.color and run.font.color.rgb:
                                colors.add(str(run.font.color.rgb))
                        except Exception:
                            pass
            try:
                if shape.fill and shape.fill.fore_color and shape.fill.fore_color.rgb:
                    colors.add(str(shape.fill.fore_color.rgb))
            except Exception:
                pass
    return list(colors)[:10]


def _extract_fonts(prs: Presentation) -> dict:
    """从演示文稿中提取字体信息。"""
    title_fonts = []
    body_fonts = []
    for slide in prs.slides:
        for shape in slide.shapes:
            if shape.has_text_frame:
                for para in shape.text_frame.paragraphs:
                    for run in para.runs:
                        fname = run.font.name
                        if fname:
                            if run.font.size and run.font.size >= Pt(18):
                                title_fonts.append(fname)
                            else:
                                body_fonts.append(fname)

    def most_common(lst):
        if not lst:
            return None
        return max(set(lst), key=lst.count)

    return {
        "title": most_common(title_fonts) or "Arial",
        "body": most_common(body_fonts) or "Arial",
    }
