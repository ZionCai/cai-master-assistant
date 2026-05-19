"""
PPT生成服务 —— 专业多模板答辩PPT，支持多种配色和布局选项。
"""

import re
import logging
from pptx import Presentation
from pptx.util import Inches, Pt, Emu, Cm
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.enum.shapes import MSO_SHAPE

logger = logging.getLogger(__name__)

# ---------- 配色方案 ----------
COLOR_SCHEMES = {
    "blue": {
        "primary": RGBColor(0x1A, 0x56, 0xDB),
        "primary_dark": RGBColor(0x12, 0x3E, 0xA0),
        "accent": RGBColor(0xE8, 0x6F, 0x1C),
        "bg_dark": RGBColor(0x0D, 0x2B, 0x6B),
        "bg_light": RGBColor(0xF0, 0xF4, 0xFF),
        "text": RGBColor(0x22, 0x22, 0x22),
        "text_light": RGBColor(0xFF, 0xFF, 0xFF),
        "text_muted": RGBColor(0x66, 0x66, 0x66),
        "white": RGBColor(0xFF, 0xFF, 0xFF),
    },
    "dark": {
        "primary": RGBColor(0x2C, 0x3E, 0x50),
        "primary_dark": RGBColor(0x1A, 0x25, 0x2F),
        "accent": RGBColor(0xE7, 0x4C, 0x3C),
        "bg_dark": RGBColor(0x1A, 0x25, 0x2F),
        "bg_light": RGBColor(0xEC, 0xF0, 0xF1),
        "text": RGBColor(0x2C, 0x3E, 0x50),
        "text_light": RGBColor(0xFF, 0xFF, 0xFF),
        "text_muted": RGBColor(0x7F, 0x8C, 0x8D),
        "white": RGBColor(0xFF, 0xFF, 0xFF),
    },
    "green": {
        "primary": RGBColor(0x27, 0xAE, 0x60),
        "primary_dark": RGBColor(0x1E, 0x84, 0x45),
        "accent": RGBColor(0xF3, 0x9C, 0x12),
        "bg_dark": RGBColor(0x14, 0x5A, 0x32),
        "bg_light": RGBColor(0xE8, 0xF8, 0xF0),
        "text": RGBColor(0x22, 0x22, 0x22),
        "text_light": RGBColor(0xFF, 0xFF, 0xFF),
        "text_muted": RGBColor(0x66, 0x66, 0x66),
        "white": RGBColor(0xFF, 0xFF, 0xFF),
    },
    "warm": {
        "primary": RGBColor(0xD3, 0x54, 0x00),
        "primary_dark": RGBColor(0xA0, 0x40, 0x00),
        "accent": RGBColor(0x29, 0x80, 0xB9),
        "bg_dark": RGBColor(0x78, 0x30, 0x00),
        "bg_light": RGBColor(0xFE, 0xF5, 0xE7),
        "text": RGBColor(0x3E, 0x27, 0x23),
        "text_light": RGBColor(0xFF, 0xFF, 0xFF),
        "text_muted": RGBColor(0x8D, 0x6E, 0x63),
        "white": RGBColor(0xFF, 0xFF, 0xFF),
    },
}


def generate_pptx(
    review_content: str,
    title: str = "文献综述报告",
    template: str = "academic",
    color_scheme: str = "blue",
    slide_count: int = 10,
    include_charts: bool = True,
    include_toc: bool = True,
    include_end: bool = True,
    output_path: str = "output.pptx",
):
    """
    生成专业的文献综述答辩PPT。

    Args:
        review_content: Markdown综述内容
        title: PPT标题
        template: 模板风格 (academic / business / modern / minimal)
        color_scheme: 配色方案 (blue / dark / green / warm)
        slide_count: 目标幻灯片数量
        include_charts: 是否包含图表
        include_toc: 是否包含目录
        include_end: 是否包含结尾页
        output_path: 输出路径
    """
    colors = COLOR_SCHEMES.get(color_scheme, COLOR_SCHEMES["blue"])
    prs = Presentation()
    prs.slide_width = Inches(13.333)  # 16:9
    prs.slide_height = Inches(7.5)

    sections = _parse_sections(review_content, slide_count)

    # --- 封面 ---
    _add_cover(prs, title, colors, template)

    # --- 目录 ---
    if include_toc:
        _add_toc(prs, sections, colors, template)

    # --- 内容页 ---
    for i, (sec_title, content) in enumerate(sections):
        if i % 3 == 0 and i > 0 and include_charts:
            _add_chart_slide(prs, colors, template, i + 1)
        _add_content(prs, sec_title, content, colors, template, i + 1)

    # --- 图表页 ---
    if include_charts and len(sections) >= 4:
        _add_summary_chart(prs, sections, colors, template)

    # --- 结尾 ---
    if include_end:
        _add_end(prs, colors, template)

    prs.save(output_path)
    logger.info(f"PPT已生成: {output_path}, {len(prs.slides)}页, 模板:{template}, 配色:{color_scheme}")


def _parse_sections(markdown: str, max_slides: int) -> list[tuple[str, str]]:
    """解析Markdown为幻灯片章节。"""
    sections = []
    lines = markdown.split("\n")
    current_title = ""
    current_lines = []

    for line in lines:
        if re.match(r"^##\s+", line):
            if current_title and current_lines:
                sections.append((current_title, "\n".join(current_lines)))
            current_title = re.sub(r"^##\s+", "", line).strip()
            current_lines = []
        elif current_title:
            cleaned = _clean_text(line)
            if cleaned:
                current_lines.append(cleaned)

    if current_title and current_lines:
        sections.append((current_title, "\n".join(current_lines)))

    if not sections:
        # 按段落拆分
        paras = [p.strip() for p in markdown.split("\n\n") if p.strip()]
        for i, p in enumerate(paras):
            title_line = p.split("\n")[0][:80]
            sections.append((title_line, p))

    # 限制幻灯片数量
    if len(sections) > max_slides:
        sections = sections[:max_slides]

    return sections


def _clean_text(text: str) -> str:
    """清理Markdown标记。"""
    text = re.sub(r"^#{1,6}\s+", "", text)
    text = re.sub(r"\*{1,3}(.+?)\*{1,3}", r"\1", text)
    text = re.sub(r"`{1,3}.*?`{1,3}", "", text)
    text = re.sub(r"\[(.+?)\]\(.+?\)", r"\1", text)
    text = re.sub(r"^[-*+]\s+", "• ", text)
    return text.strip()


# ===================== 幻灯片布局 =====================


def _add_cover(prs: Presentation, title: str, c, template: str):
    """封面幻灯片。"""
    slide = prs.slides.add_slide(prs.slide_layouts[6])

    if template == "modern":
        # 现代风格：左侧色块 + 右侧白色
        left = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0, Inches(5.5), prs.slide_height)
        left.fill.solid(); left.fill.fore_color.rgb = c["primary"]
        left.line.fill.background()
        # 装饰条
        bar = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(5.5), 0, Inches(0.08), prs.slide_height)
        bar.fill.solid(); bar.fill.fore_color.rgb = c["accent"]
        bar.line.fill.background()
        # 标题
        tb = slide.shapes.add_textbox(Inches(0.8), Inches(2), Inches(4.2), Inches(3))
    elif template == "minimal":
        # 极简风格：纯白背景 + 顶部细线
        line = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(2), Inches(3), Inches(9.3), Pt(3))
        line.fill.solid(); line.fill.fore_color.rgb = c["primary"]
        line.line.fill.background()
        tb = slide.shapes.add_textbox(Inches(2), Inches(3.3), Inches(9.3), Inches(3))
        slide.background.fill.solid()
        slide.background.fill.fore_color.rgb = c["white"]
    elif template == "business":
        # 商务风格：深色全屏背景
        bg = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0, prs.slide_width, prs.slide_height)
        bg.fill.solid(); bg.fill.fore_color.rgb = c["bg_dark"]
        bg.line.fill.background()
        # 装饰
        accent_line = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(1), Inches(4), Inches(3), Pt(4))
        accent_line.fill.solid(); accent_line.fill.fore_color.rgb = c["accent"]
        accent_line.line.fill.background()
        tb = slide.shapes.add_textbox(Inches(1), Inches(2), Inches(11.3), Inches(2))
    else:
        # academic：传统学术风格
        bg = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0, prs.slide_width, prs.slide_height)
        bg.fill.solid(); bg.fill.fore_color.rgb = c["primary_dark"]
        bg.line.fill.background()
        tb = slide.shapes.add_textbox(Inches(1.5), Inches(2.5), Inches(10.3), Inches(2.5))

    tf = tb.text_frame; tf.word_wrap = True
    p = tf.paragraphs[0]
    p.text = title; p.font.size = Pt(40); p.font.bold = True
    p.font.color.rgb = c["text_light"]
    p.alignment = PP_ALIGN.LEFT if template == "modern" else PP_ALIGN.CENTER

    # 副标题
    if template == "modern":
        sub = slide.shapes.add_textbox(Inches(0.8), Inches(5.2), Inches(4.2), Inches(0.7))
        sub_tf = sub.text_frame
        sp = sub_tf.paragraphs[0]
        sp.text = "文献综述答辩报告"; sp.font.size = Pt(18)
        sp.font.color.rgb = RGBColor(0xCC, 0xDD, 0xFF)
    elif template != "minimal":
        sub = slide.shapes.add_textbox(Inches(1.5), Inches(5.2), Inches(10.3), Inches(0.7))
        sub_tf = sub.text_frame
        sp = sub_tf.paragraphs[0]
        sp.text = "文献综述 · 答辩报告"; sp.font.size = Pt(20)
        sp.font.color.rgb = c["accent"] if template != "business" else c["text_light"]
        sp.alignment = PP_ALIGN.CENTER


def _add_toc(prs: Presentation, sections: list, c, template: str):
    """目录页。"""
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    slide.background.fill.solid()
    slide.background.fill.fore_color.rgb = c["white"]

    # 标题
    tb = slide.shapes.add_textbox(Inches(1), Inches(0.5), Inches(4), Inches(0.8))
    tf = tb.text_frame
    p = tf.paragraphs[0]; p.text = "目  录"; p.font.size = Pt(32); p.font.bold = True
    p.font.color.rgb = c["primary"]

    # 装饰线
    line = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(1), Inches(1.3), Inches(2), Pt(3))
    line.fill.solid(); line.fill.fore_color.rgb = c["accent"]
    line.line.fill.background()

    # 目录项
    tb2 = slide.shapes.add_textbox(Inches(1.5), Inches(1.8), Inches(10), Inches(5))
    tf2 = tb2.text_frame; tf2.word_wrap = True

    for i, (sec_title, _) in enumerate(sections):
        if i > 0:
            tf2.add_paragraph()
        p = tf2.paragraphs[-1]
        num = ["一","二","三","四","五","六","七","八","九","十"][i] if i < 10 else str(i+1)
        p.text = f"{num}、{sec_title}"
        p.font.size = Pt(18); p.font.color.rgb = c["text"]
        p.space_after = Pt(10)


def _add_content(prs: Presentation, sec_title: str, content: str, c, template: str, idx: int):
    """内容幻灯片。"""
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    slide.background.fill.solid()
    slide.background.fill.fore_color.rgb = c["white"]

    if template in ("academic", "business"):
        # 顶部色条
        bar = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0, prs.slide_width, Inches(1.2))
        bar.fill.solid(); bar.fill.fore_color.rgb = c["primary"]
        bar.line.fill.background()
        # 页眉标题
        tb = slide.shapes.add_textbox(Inches(0.8), Inches(0.2), Inches(11.5), Inches(0.8))
        tf = tb.text_frame
        p = tf.paragraphs[0]; p.text = sec_title; p.font.size = Pt(28); p.font.bold = True
        p.font.color.rgb = c["text_light"]
        # 内容区域
        ctb = slide.shapes.add_textbox(Inches(0.8), Inches(1.5), Inches(11.5), Inches(5.5))
    elif template == "modern":
        # 左侧色条
        bar = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0, Inches(0.15), prs.slide_height)
        bar.fill.solid(); bar.fill.fore_color.rgb = c["primary"]
        bar.line.fill.background()
        # 标题
        tb = slide.shapes.add_textbox(Inches(0.8), Inches(0.4), Inches(11.5), Inches(0.8))
        tf = tb.text_frame
        p = tf.paragraphs[0]; p.text = sec_title; p.font.size = Pt(28); p.font.bold = True
        p.font.color.rgb = c["primary"]
        # 标题下划线
        uline = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0.8), Inches(1.1), Inches(3), Pt(3))
        uline.fill.solid(); uline.fill.fore_color.rgb = c["accent"]
        uline.line.fill.background()
        ctb = slide.shapes.add_textbox(Inches(0.8), Inches(1.5), Inches(11.5), Inches(5.5))
    else:  # minimal
        tb = slide.shapes.add_textbox(Inches(1), Inches(0.4), Inches(11.3), Inches(0.8))
        tf = tb.text_frame
        p = tf.paragraphs[0]; p.text = sec_title; p.font.size = Pt(26); p.font.bold = True
        p.font.color.rgb = c["text"]
        ctb = slide.shapes.add_textbox(Inches(1), Inches(1.3), Inches(11.3), Inches(5.8))

    # 填充正文
    ctf = ctb.text_frame; ctf.word_wrap = True

    paragraphs = content.split("\n")
    lines_added = 0
    for para_text in paragraphs:
        text = para_text.strip()
        if not text or lines_added >= 20:
            continue
        if lines_added > 0:
            ctf.add_paragraph()
        p = ctf.paragraphs[-1]
        p.text = text[:300]
        p.font.size = Pt(14); p.font.color.rgb = c["text"]
        p.space_after = Pt(4)
        if text.startswith("•") or text.startswith("-"):
            p.font.size = Pt(13)
            p.font.color.rgb = c["text_muted"]
        elif text.startswith("**"):
            p.font.bold = True
            p.font.size = Pt(15)
        lines_added += 1

    # 页码
    _add_page_number(slide, idx, c)


def _add_chart_slide(prs: Presentation, c, template: str, idx: int):
    """插入一页图表/进度页来增强视觉节奏。"""
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    slide.background.fill.solid()
    slide.background.fill.fore_color.rgb = c["bg_light"]

    # 标题
    tb = slide.shapes.add_textbox(Inches(1), Inches(0.5), Inches(11.3), Inches(0.8))
    tf = tb.text_frame
    p = tf.paragraphs[0]; p.text = "📊 研究脉络概览"; p.font.size = Pt(28); p.font.bold = True
    p.font.color.rgb = c["primary"]

    # 阶段卡（Timeline风格的色块）
    stages = [
        ("背景调研", "文献收集与\n初步筛选", "🔍"),
        ("深度分析", "全文阅读与\n方法提取", "📖"),
        ("归纳总结", "发现梳理与\n趋势研判", "💡"),
        ("成果输出", "综述撰写与\nPPT制作", "📝"),
    ]

    card_w = Inches(2.7)
    gap = Inches(0.3)
    start_x = Inches(0.8)
    for i, (stage, desc, icon) in enumerate(stages):
        x = start_x + i * (card_w + gap)
        # 卡片背景
        card = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, x, Inches(2.5), card_w, Inches(3))
        card.fill.solid(); card.fill.fore_color.rgb = c["white"]
        card.line.color.rgb = c["primary"]; card.line.width = Pt(1)

        # 图标
        itb = slide.shapes.add_textbox(x, Inches(2.8), card_w, Inches(0.8))
        itf = itb.text_frame
        ip = itf.paragraphs[0]; ip.text = icon; ip.font.size = Pt(32); ip.alignment = PP_ALIGN.CENTER

        # 阶段名
        stb = slide.shapes.add_textbox(x + Inches(0.2), Inches(3.6), card_w - Inches(0.4), Inches(0.6))
        stf = stb.text_frame
        sp = stf.paragraphs[0]; sp.text = stage; sp.font.size = Pt(16); sp.font.bold = True
        sp.font.color.rgb = c["primary"]; sp.alignment = PP_ALIGN.CENTER

        # 描述
        dtb = slide.shapes.add_textbox(x + Inches(0.2), Inches(4.2), card_w - Inches(0.4), Inches(1))
        dtf = dtb.text_frame
        dp = dtf.paragraphs[0]; dp.text = desc; dp.font.size = Pt(11)
        dp.font.color.rgb = c["text_muted"]; dp.alignment = PP_ALIGN.CENTER

        # 连接箭头
        if i < len(stages) - 1:
            arr = slide.shapes.add_textbox(x + card_w, Inches(3.5), gap, Inches(0.5))
            arrf = arr.text_frame
            ap = arrf.paragraphs[0]; ap.text = "→"; ap.font.size = Pt(20)
            ap.font.color.rgb = c["accent"]; ap.alignment = PP_ALIGN.CENTER

    _add_page_number(slide, idx, c)


def _add_summary_chart(prs: Presentation, sections: list, c, template: str):
    """总结性的图表页。"""
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    slide.background.fill.solid()
    slide.background.fill.fore_color.rgb = c["white"]

    tb = slide.shapes.add_textbox(Inches(1), Inches(0.5), Inches(11.3), Inches(0.8))
    tf = tb.text_frame
    p = tf.paragraphs[0]; p.text = "📈 研究主题分布"; p.font.size = Pt(28); p.font.bold = True
    p.font.color.rgb = c["primary"]

    # 简易横向柱状图（用色块模拟）
    bar_colors = [c["primary"], c["accent"],
                  RGBColor(int(c["primary"][0]*0.7), int(c["primary"][1]*0.7), int(c["primary"][2]*0.7)),
                  c["primary_dark"]]

    for i, (sec_title, _) in enumerate(sections[:6]):
        y = Inches(1.8) + i * Inches(0.85)
        # 标签
        ltb = slide.shapes.add_textbox(Inches(1), y, Inches(4), Inches(0.5))
        ltf = ltb.text_frame
        lp = ltf.paragraphs[0]; lp.text = sec_title[:30]; lp.font.size = Pt(13)
        lp.font.color.rgb = c["text"]

        # 横条（宽度按比例）
        bar_w = Inches(1.5 + 5 * (1 - i / 6))
        bar = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(5), y + Inches(0.05), bar_w, Inches(0.4))
        bar.fill.solid()
        bar.fill.fore_color.rgb = bar_colors[i % len(bar_colors)]
        bar.line.fill.background()


def _add_end(prs: Presentation, c, template: str):
    """结尾页。"""
    slide = prs.slides.add_slide(prs.slide_layouts[6])

    if template == "minimal":
        slide.background.fill.solid()
        slide.background.fill.fore_color.rgb = c["white"]
        tb = slide.shapes.add_textbox(Inches(2), Inches(3.2), Inches(9.3), Inches(2))
        color = c["text"]
    else:
        bg = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0, prs.slide_width, prs.slide_height)
        bg.fill.solid(); bg.fill.fore_color.rgb = c["primary_dark"]
        bg.line.fill.background()
        tb = slide.shapes.add_textbox(Inches(1.5), Inches(3), Inches(10.3), Inches(2))
        color = c["text_light"]

    tf = tb.text_frame
    p = tf.paragraphs[0]; p.text = "感谢聆听 · 敬请指导"; p.font.size = Pt(40); p.font.bold = True
    p.font.color.rgb = color; p.alignment = PP_ALIGN.CENTER
    tf.add_paragraph()
    p2 = tf.paragraphs[-1]; p2.text = "Thank you for listening"; p2.font.size = Pt(18)
    p2.font.color.rgb = c["accent"] if template != "minimal" else c["text_muted"]
    p2.alignment = PP_ALIGN.CENTER


def _add_page_number(slide, num: int, c):
    """添加页码。"""
    tb = slide.shapes.add_textbox(Inches(12), Inches(7), Inches(1), Inches(0.4))
    tf = tb.text_frame
    p = tf.paragraphs[0]; p.text = str(num); p.font.size = Pt(10)
    p.font.color.rgb = c["text_muted"]; p.alignment = PP_ALIGN.RIGHT
