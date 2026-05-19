"""
HTML 幻灯片生成服务 —— 基于 axi-front-design skill 设计规范。

生成自包含 HTML 文件：1920×1080 画布、响应式缩放、键盘导航、localStorage 持久化。
三版风格：academic (学术经典)、swiss (瑞士现代)、dark (暗色学术)。
"""

import re
import json
import logging
from pathlib import Path

logger = logging.getLogger(__name__)

# ============================================================
# 设计系统 · 三版风格 Token
# ============================================================

VARIANTS = {
    "academic": {
        "name": "学术经典",
        "primary": "#1B2D4F",
        "accent": "#C8963E",
        "bg": "#F5F3EE",
        "bg_white": "#FFFFFF",
        "cover_bg": "#1B2D4F",
        "cover_text": "#FFFFFF",
        "text": "#1A1A1A",
        "text_sub": "#6B7280",
        "heading_font": "Noto Serif SC",
        "body_font": "Noto Sans SC",
        "mono_font": "JetBrains Mono",
    },
    "swiss": {
        "name": "瑞士现代",
        "primary": "#111827",
        "accent": "#E0533D",
        "bg": "#FAFAFA",
        "bg_white": "#FFFFFF",
        "cover_bg": "#111827",
        "cover_text": "#FFFFFF",
        "text": "#111827",
        "text_sub": "#9CA3AF",
        "heading_font": "DM Sans",
        "body_font": "DM Sans",
        "mono_font": "JetBrains Mono",
    },
    "dark": {
        "name": "暗色学术",
        "primary": "#F0C060",
        "accent": "#E8A030",
        "bg": "#14141B",
        "bg_white": "#1E1E28",
        "cover_bg": "#14141B",
        "cover_text": "#FFFFFF",
        "text": "#E8E8ED",
        "text_sub": "#8888A0",
        "heading_font": "DM Serif Display",
        "body_font": "Noto Sans SC",
        "mono_font": "JetBrains Mono",
    },
}

# Google Fonts 映射
FONT_IMPORTS = {
    "Noto Serif SC": "Noto+Serif+SC:wght@400;600;700;900",
    "Noto Sans SC": "Noto+Sans+SC:wght@300;400;500;700",
    "DM Sans": "DM+Sans:wght@400;500;600;700",
    "DM Serif Display": "DM+Serif+Display",
    "JetBrains Mono": "JetBrains+Mono:wght@400;500",
}

SLIDE_W = 1920
SLIDE_H = 1080


def generate_html_slides(
    review_content: str,
    title: str = "文献综述报告",
    variant: str = "academic",
    output_path: str = "output.html",
    slide_count: int = 10,
    include_toc: bool = True,
    include_charts: bool = True,
    include_end: bool = True,
) -> str:
    """
    生成自包含 HTML 幻灯片文件。

    Args:
        review_content: Markdown 综述内容
        title: PPT 标题
        variant: 风格变体 (academic / swiss / dark)
        output_path: 输出文件路径
        slide_count: 最大幻灯片数
        include_toc: 是否包含目录
        include_charts: 是否包含图表页
        include_end: 是否包含结尾页

    Returns:
        输出文件路径
    """
    tokens = VARIANTS.get(variant, VARIANTS["academic"])
    sections = _parse_sections(review_content, slide_count)
    fonts_used = _collect_fonts(tokens)

    html = _build_html(title, sections, tokens, fonts_used, variant, include_toc, include_charts, include_end)

    with open(output_path, "w", encoding="utf-8") as f:
        f.write(html)

    logger.info(
        "HTML幻灯片已生成: %s, %d 页, 变体: %s (%s)",
        output_path, len(sections) + (1 if include_toc else 0) + (1 if include_end else 0),
        variant, tokens["name"],
    )
    return output_path


def _collect_fonts(tokens: dict) -> str:
    """收集需要的 Google Fonts import URL。"""
    fonts = set()
    for key in ("heading_font", "body_font", "mono_font"):
        f = tokens.get(key)
        if f and f in FONT_IMPORTS:
            fonts.add(f"{f.replace(' ', '+')}:{FONT_IMPORTS[f]}")
    if fonts:
        return "https://fonts.googleapis.com/css2?" + "&".join(
            f"family={f}" for f in fonts
        )
    return ""


def _parse_sections(markdown: str, max_slides: int) -> list[tuple[str, str]]:
    """解析 Markdown 为幻灯片章节。"""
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
        paras = [p.strip() for p in markdown.split("\n\n") if p.strip()]
        for p in paras:
            title_line = p.split("\n")[0][:80]
            sections.append((title_line, p))

    if len(sections) > max_slides:
        sections = sections[:max_slides]

    return sections


def _clean_text(text: str) -> str:
    """清理 Markdown 标记。"""
    text = re.sub(r"^#{1,6}\s+", "", text)
    text = re.sub(r"\*{1,3}(.+?)\*{1,3}", r"\1", text)
    text = re.sub(r"`{1,3}.*?`{1,3}", "", text)
    text = re.sub(r"\[(.+?)\]\(.+?\)", r"\1", text)
    text = re.sub(r"^[-*+]\s+", "  ", text)
    return text.strip()


def _esc(text: str) -> str:
    """HTML 转义。"""
    return text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;")


# ============================================================
# HTML 构建
# ============================================================


def _build_html(
    title: str,
    sections: list[tuple[str, str]],
    t: dict,
    fonts_url: str,
    variant: str,
    include_toc: bool,
    include_charts: bool,
    include_end: bool,
) -> str:
    """构建完整 HTML 文档。"""

    css = _build_css(t)
    slides_html = _build_slides(title, sections, t, variant, include_toc, include_charts, include_end)
    total = len(sections) + (1 if include_toc else 0) + (1 if include_end else 0) + (1 if include_charts else 0) + 1  # +1 cover

    return f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>{_esc(title)} - {t["name"]}</title>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="{fonts_url}&display=swap" rel="stylesheet">
<style>
{css}
</style>
</head>
<body>

<div class="stage" id="stage">
  <div class="deck" id="deck">
{slides_html}
  </div>
</div>

<div class="nav" id="nav">
  <button id="prevBtn">&larr; 上一页</button>
  <span class="page-indicator" id="pageIndicator">1 / {total}</span>
  <button id="nextBtn">下一页 &rarr;</button>
</div>

<script>
(function() {{
  const TOTAL = {total};
  const STORAGE_KEY = 'ppt-html-slide-pos';
  let current = 0;

  const saved = localStorage.getItem(STORAGE_KEY);
  if (saved) {{
    try {{ const v = JSON.parse(saved); current = Math.min(v.slide || 0, TOTAL - 1); }} catch(e) {{}}
  }}

  const deck = document.getElementById('deck');
  const prevBtn = document.getElementById('prevBtn');
  const nextBtn = document.getElementById('nextBtn');
  const pageInd = document.getElementById('pageIndicator');

  function resize() {{
    const padX = 120, padY = 200;
    const scale = Math.min((window.innerWidth - padX) / 1920, (window.innerHeight - padY) / 1080);
    deck.style.transform = 'scale(' + scale + ')';
  }}
  window.addEventListener('resize', resize);
  resize();

  function render() {{
    document.querySelectorAll('.slide').forEach(function(s) {{ s.classList.remove('active'); }});
    var sel = '.slide[data-index="' + current + '"]';
    var active = document.querySelector(sel);
    if (active) active.classList.add('active');
    pageInd.textContent = (current + 1) + ' / ' + TOTAL;
    localStorage.setItem(STORAGE_KEY, JSON.stringify({{ slide: current }}));
  }}

  prevBtn.addEventListener('click', function() {{ if (current > 0) {{ current--; render(); }} }});
  nextBtn.addEventListener('click', function() {{ if (current < TOTAL - 1) {{ current++; render(); }} }});

  document.addEventListener('keydown', function(e) {{
    if (e.key === 'ArrowLeft')  {{ if (current > 0) {{ current--; render(); }} e.preventDefault(); }}
    if (e.key === 'ArrowRight') {{ if (current < TOTAL - 1) {{ current++; render(); }} e.preventDefault(); }}
    if (e.key === 'Home') {{ current = 0; render(); e.preventDefault(); }}
    if (e.key === 'End')  {{ current = TOTAL - 1; render(); e.preventDefault(); }}
  }});

  render();
}})();
</script>

</body>
</html>"""


def _build_css(t: dict) -> str:
    """构建 CSS。"""
    return f"""
*, *::before, *::after {{ box-sizing: border-box; margin: 0; padding: 0; }}

body {{
  font-family: "{t['body_font']}", system-ui, sans-serif;
  background: #1A1A1A;
  display: flex;
  flex-direction: column;
  align-items: center;
  min-height: 100vh;
  overflow-x: hidden;
}}

.stage {{
  width: 100%;
  display: flex;
  justify-content: center;
  padding: 40px 60px 140px;
  flex: 1;
}}

.deck {{
  position: relative;
  width: {SLIDE_W}px;
  height: {SLIDE_H}px;
  background: {t['bg_white']};
  box-shadow: 0 20px 80px rgba(0,0,0,0.5);
  overflow: hidden;
  transform-origin: top center;
}}

.slide:not(.active) {{ display: none !important; }}

.slide {{
  position: absolute;
  inset: 0;
  width: {SLIDE_W}px;
  height: {SLIDE_H}px;
}}

.page-footer {{
  position: absolute;
  bottom: 60px;
  left: 120px;
  right: 120px;
  font-size: 14px;
  opacity: 0.35;
}}

.nav {{
  display: flex;
  align-items: center;
  gap: 24px;
  padding: 24px 0 48px;
  z-index: 10;
}}
.nav button {{
  padding: 10px 28px;
  border: 1px solid #555;
  background: transparent;
  color: #CCC;
  font-size: 14px;
  border-radius: 6px;
  cursor: pointer;
  letter-spacing: 0.5px;
  transition: all 0.15s;
}}
.nav button:hover {{ background: #333; color: #FFF; border-color: #777; }}
.nav .page-indicator {{ color: #888; font-size: 14px; min-width: 60px; text-align: center; }}

/* Cover */
.s-cover {{
  background: {t['cover_bg']};
  display: flex;
  align-items: center;
  justify-content: center;
  text-align: center;
  padding: 0 180px;
  position: relative;
  width: 100%;
  height: 100%;
}}
.s-cover .cover-wrap {{
  display: flex;
  flex-direction: column;
  align-items: center;
}}
.s-cover .cover-rule {{
  width: 60px;
  height: 2px;
  background: {t['accent']};
  margin-bottom: 48px;
}}
.s-cover h1 {{
  font-family: "{t['heading_font']}", serif;
  font-size: 76px;
  font-weight: 700;
  color: {t['cover_text']};
  line-height: 1.35;
  letter-spacing: 2px;
  max-width: 1400px;
}}
.s-cover .cover-sub {{
  font-size: 22px;
  color: {t['cover_text']};
  margin-top: 32px;
  font-weight: 300;
  opacity: 0.6;
}}
.s-cover .cover-meta {{
  position: absolute;
  bottom: 80px;
  left: 0;
  width: 100%;
  text-align: center;
  font-size: 15px;
  color: {t['cover_text']};
  opacity: 0.35;
  letter-spacing: 1px;
}}
.s-cover .cover-accent-bar {{
  position: absolute;
  bottom: 0;
  left: 0;
  width: 100%;
  height: 4px;
  background: {t['accent']};
}}

/* TOC */
.s-toc {{
  background: {t['bg_white']};
  padding: 90px 140px 100px;
  display: flex;
  flex-direction: column;
  position: relative;
  width: 100%;
  height: 100%;
}}
.s-toc h2 {{
  font-family: "{t['heading_font']}", serif;
  font-size: 44px;
  font-weight: 700;
  color: {t['text']};
  margin-bottom: 44px;
}}
.s-toc .toc-list {{
  flex: 1;
  display: flex;
  flex-direction: column;
  gap: 0;
}}
.s-toc .toc-item {{
  display: flex;
  align-items: baseline;
  gap: 24px;
  padding: 16px 0;
  border-bottom: 1px solid {t['text_sub']}22;
}}
.s-toc .toc-num {{
  font-family: "{t['mono_font']}", monospace;
  font-size: 24px;
  color: {t['accent']};
  min-width: 44px;
}}
.s-toc .toc-title {{
  font-size: 22px;
  color: {t['text']};
}}
.s-toc .toc-dot {{
  flex: 1;
  border-bottom: 1px dotted {t['text_sub']}44;
  margin: 0 12px;
}}
.s-toc .toc-page {{
  font-size: 15px;
  color: {t['text_sub']};
  min-width: 28px;
  text-align: right;
}}

/* Content */
.s-content {{
  background: {t['bg']};
  display: flex;
  flex-direction: column;
  padding: 90px 120px 100px;
  position: relative;
  width: 100%;
  height: 100%;
}}
.s-content .sec-label {{
  font-family: "{t['mono_font']}", monospace;
  font-size: 13px;
  color: {t['accent']};
  letter-spacing: 2px;
  margin-bottom: 12px;
}}
.s-content h2 {{
  font-family: "{t['heading_font']}", serif;
  font-size: 52px;
  font-weight: 700;
  color: {t['text']};
  line-height: 1.3;
  margin-bottom: 44px;
  max-width: 80%;
}}
.s-content .body-text {{
  flex: 1;
  font-size: 22px;
  line-height: 1.85;
  color: {t['text_sub']};
  column-count: 2;
  column-gap: 60px;
  max-width: 100%;
  overflow: hidden;
}}
.s-content .body-text p {{
  margin-bottom: 16px;
  break-inside: avoid;
}}

/* Chart / 阶段卡 */
.s-chart {{
  background: {t['bg_white']};
  padding: 90px 100px 100px;
  display: flex;
  flex-direction: column;
  position: relative;
  width: 100%;
  height: 100%;
}}
.s-chart h2 {{
  font-family: "{t['heading_font']}", serif;
  font-size: 44px;
  font-weight: 700;
  color: {t['text']};
  margin-bottom: 48px;
}}
.s-chart .stages {{
  flex: 1;
  display: flex;
  gap: 24px;
  align-items: stretch;
}}
.s-chart .stage-card {{
  flex: 1;
  background: {t['bg']};
  padding: 40px 28px;
  display: flex;
  flex-direction: column;
  align-items: center;
  text-align: center;
  border-top: 3px solid {t['accent']};
}}
.s-chart .stage-card .num {{
  font-family: "{t['mono_font']}", monospace;
  font-size: 36px;
  font-weight: 700;
  color: {t['accent']};
  margin-bottom: 16px;
}}
.s-chart .stage-card h3 {{
  font-size: 22px;
  color: {t['text']};
  margin-bottom: 12px;
  font-weight: 600;
}}
.s-chart .stage-card p {{
  font-size: 16px;
  color: {t['text_sub']};
  line-height: 1.6;
}}
.s-chart .arrow {{
  display: flex;
  align-items: center;
  font-size: 28px;
  color: {t['accent']};
  font-weight: 300;
}}

/* End */
.s-end {{
  background: {t['cover_bg']};
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  text-align: center;
  padding: 0 180px;
  position: relative;
  width: 100%;
  height: 100%;
}}
.s-end h2 {{
  font-family: "{t['heading_font']}", serif;
  font-size: 56px;
  font-weight: 700;
  color: {t['cover_text']};
  letter-spacing: 2px;
  margin-bottom: 20px;
}}
.s-end .end-sub {{
  font-size: 20px;
  color: {t['accent']};
  letter-spacing: 1px;
}}
"""


def _build_slides(
    title: str,
    sections: list[tuple[str, str]],
    t: dict,
    variant: str,
    include_toc: bool,
    include_charts: bool,
    include_end: bool,
) -> str:
    """构建所有幻灯片的 HTML。"""
    slides = []
    idx = 0

    # Cover
    slides.append(_cover_html(title, t, idx))
    idx += 1

    # TOC
    if include_toc:
        slides.append(_toc_html(sections, t, idx))
        idx += 1

    # Content slides
    for i, (sec_title, content) in enumerate(sections):
        slides.append(_content_html(sec_title, content, t, idx, i + 1))
        idx += 1
        # 每 3 个内容页插入图表页
        if include_charts and (i + 1) % 3 == 0 and i + 1 < len(sections):
            slides.append(_chart_html(t, idx))
            idx += 1

    # End
    if include_end:
        slides.append(_end_html(t, idx))
        idx += 1

    return "\n".join(slides)


def _cover_html(title: str, t: dict, idx: int) -> str:
    return f"""    <div class="slide s-cover active" data-index="{idx}">
      <div class="cover-wrap">
        <div class="cover-rule"></div>
        <h1>{_esc(title)}</h1>
        <div class="cover-sub">文献综述答辩报告</div>
      </div>
      <div class="cover-meta">Literature Review &middot; Defense Presentation</div>
      <div class="cover-accent-bar"></div>
    </div>"""


def _toc_html(sections: list[tuple[str, str]], t: dict, idx: int) -> str:
    items = []
    for i, (sec_title, _) in enumerate(sections):
        num = f"{i + 1:02d}"
        items.append(f"""      <div class="toc-item">
        <span class="toc-num">{num}</span>
        <span class="toc-title">{_esc(sec_title)}</span>
        <span class="toc-dot"></span>
        <span class="toc-page">{i + 3 + idx}</span>
      </div>""")
    items_html = "\n".join(items)

    return f"""    <div class="slide s-toc" data-index="{idx}">
      <h2>目  录</h2>
      <div class="toc-list">
{items_html}
      </div>
      <div class="page-footer">文献综述答辩报告</div>
    </div>"""


def _content_html(sec_title: str, content: str, t: dict, idx: int, chapter: int) -> str:
    # 将内容拆为段落
    paragraphs = [p.strip() for p in content.split("\n") if p.strip()]
    # 限制段落数
    paragraphs = paragraphs[:12]
    body = "\n".join(f"        <p>{_esc(p)}</p>" for p in paragraphs)

    return f"""    <div class="slide s-content" data-index="{idx}">
      <div class="sec-label">Section {chapter:02d}</div>
      <h2>{_esc(sec_title)}</h2>
      <div class="body-text">
{body}
      </div>
      <div class="page-footer">文献综述答辩报告 &middot; 第 {chapter} 章</div>
    </div>"""


def _chart_html(t: dict, idx: int) -> str:
    stages = [
        ("01", "背景调研", "文献收集与初步筛选，确定研究范围"),
        ("02", "深度分析", "全文阅读与方法提取，横向对比"),
        ("03", "归纳总结", "发现梳理与趋势研判，提炼见解"),
        ("04", "成果输出", "综述撰写与演示文稿制作"),
    ]
    cards = []
    for i, (num, stage, desc) in enumerate(stages):
        arrow = "" if i == len(stages) - 1 else '<div class="arrow">&rarr;</div>'
        cards.append(f"""        <div class="stage-card">
          <div class="num">{num}</div>
          <h3>{stage}</h3>
          <p>{desc}</p>
        </div>
{arrow}""")

    return f"""    <div class="slide s-chart" data-index="{idx}">
      <h2>研究脉络概览</h2>
      <div class="stages">
{chr(10).join(cards)}
      </div>
      <div class="page-footer">文献综述答辩报告</div>
    </div>"""


def _end_html(t: dict, idx: int) -> str:
    return f"""    <div class="slide s-end" data-index="{idx}">
      <h2>感谢聆听 &middot; 敬请指导</h2>
      <div class="end-sub">Thank you for listening</div>
    </div>"""
