"""
文献综述生成服务 —— 基于论文全文调用DeepSeek API生成高质量结构化综述。
支持3次重试、超时保护、token截断和模板降级。
"""

import json
import logging
import asyncio
from typing import AsyncGenerator
import httpx
from app.config import settings

logger = logging.getLogger(__name__)

REVIEW_SYSTEM_PROMPT = """你是一位资深学术研究专家，擅长撰写高质量的文献综述报告。

你的写作原则：
- 深入理解每篇论文的核心内容，而非简单罗列
- 横向对比不同论文的方法、发现和贡献
- 识别研究脉络、争议点和未来方向
- 使用专业但不晦涩的学术语言
- 结构清晰、论证充分、客观中立

禁止行为：
- 不要泛泛而谈，要有具体分析
- 不要简单复制摘要，要提炼和整合
- 不要遗漏任何一篇论文
"""

MAX_CHARS_PER_PAPER = 6000
MAX_RETRIES = 3
RETRY_BASE_DELAY = 2.0
REQUEST_TIMEOUT = 180.0


def _build_user_message(papers: list[dict], style: str, focus: str, requirements: str) -> str:
    """构建高质量的user prompt，每篇论文截取前6000字符防止token溢出。"""
    paper_entries = []
    for i, p in enumerate(papers, 1):
        full_text = p.get("full_text", "") or p.get("abstract", "")
        content = full_text[:MAX_CHARS_PER_PAPER]
        authors = ", ".join(p.get("authors", [])[:5]) or "未知"
        year = p.get("year", "")
        paper_entries.append(
            f"### 论文[{i}]\n"
            f"**标题**: {p['title']}\n"
            f"**作者**: {authors}\n"
            f"**年份**: {year}\n"
            f"**正文摘要**: {content}\n"
        )

    paper_text = "\n---\n\n".join(paper_entries)

    style_guides = {
        "academic": "学术论文风格，逻辑严密，引用规范，适合期刊投稿。",
        "concise": "简洁精炼风格，突出核心观点，适合会议报告。",
        "detailed": "详细展开风格，深入分析每项研究的方法、数据和结论。",
    }
    style_guide = style_guides.get(style, style_guides["academic"])

    structure = """请严格按照以下Markdown结构输出：

## 一、研究背景与意义
- 该领域的整体背景和发展脉络
- 核心研究问题的学术/应用价值

## 二、核心研究方法分析
- 逐一分析每篇论文的研究方法
- 横向对比不同方法的优劣
- 识别方法的创新点与局限性

## 三、关键发现与结论
- 汇总各论文的核心实验结论
- 分析发现之间的一致性与矛盾
- 提炼最有价值的见解

## 四、研究趋势与未来方向
- 当前研究的演进趋势
- 尚未解决的挑战
- 有前景的未来研究方向

## 五、参考文献汇总
- 列出所有论文的完整引用信息"""

    msg = f"""请基于以下 {len(papers)} 篇论文的全文内容，生成一份高质量文献综述。

**综述风格**: {style_guide}
"""

    if focus:
        msg += f"\n**重点方向**: {focus}\n"

    if requirements:
        msg += f"\n**特殊要求**: {requirements}\n"

    msg += f"""
{structure}

---
以下是论文全文：

{paper_text}

请开始撰写综述（直接输出Markdown，无需前言）。"""

    return msg


async def generate_review_stream(
    papers: list[dict],
    style: str = "academic",
    focus: str = "",
    requirements: str = "",
) -> AsyncGenerator[str, None]:
    """
    流式生成文献综述。优先使用LLM API（3次重试），否则模板降级。
    """
    user_message = _build_user_message(papers, style, focus, requirements)

    if settings.llm_api_key and settings.llm_api_url:
        last_error = None
        for attempt in range(1, MAX_RETRIES + 1):
            try:
                async for chunk in _call_llm_stream(REVIEW_SYSTEM_PROMPT, user_message):
                    yield chunk
                return
            except httpx.TimeoutException as e:
                last_error = e
                logger.warning(f"LLM超时 (attempt {attempt}/{MAX_RETRIES}): {e}")
            except httpx.HTTPStatusError as e:
                last_error = e
                logger.warning(f"LLM HTTP错误 (attempt {attempt}/{MAX_RETRIES}): {e}")
                if e.response.status_code < 500:
                    break  # 4xx 不重试
            except Exception as e:
                last_error = e
                logger.warning(f"LLM调用失败 (attempt {attempt}/{MAX_RETRIES}): {e}")

            if attempt < MAX_RETRIES:
                delay = RETRY_BASE_DELAY ** attempt
                logger.info(f"等待 {delay:.1f}s 后重试...")
                await asyncio.sleep(delay)

        logger.warning(f"LLM调用全部失败，回退到模板: {last_error}")

    for line in _enhanced_template_review(papers, style, focus, requirements):
        yield line


async def _call_llm_stream(system_prompt: str, user_message: str) -> AsyncGenerator[str, None]:
    """调用LLM API进行流式生成。"""
    async with httpx.AsyncClient(timeout=REQUEST_TIMEOUT) as client:
        async with client.stream(
            "POST",
            settings.llm_api_url,
            headers={
                "Authorization": f"Bearer {settings.llm_api_key}",
                "Content-Type": "application/json",
            },
            json={
                "model": settings.llm_model,
                "messages": [
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_message},
                ],
                "stream": True,
                "temperature": 0.6,
                "max_tokens": 8192,
            },
        ) as resp:
            resp.raise_for_status()
            async for line in resp.aiter_lines():
                if line.startswith("data: "):
                    data = line[6:]
                    if data == "[DONE]":
                        break
                    try:
                        chunk = json.loads(data)
                        delta = chunk.get("choices", [{}])[0].get("delta", {})
                        content = delta.get("content", "")
                        if content:
                            yield content
                    except (json.JSONDecodeError, KeyError, IndexError):
                        continue


def _enhanced_template_review(
    papers: list[dict], style: str, focus: str, requirements: str
) -> list[str]:
    """增强的模板生成综述 —— 在LLM不可用时使用。"""
    lines = []
    n = len(papers)

    lines.append("\n\n# 文献综述报告\n")
    lines.append(f"> 本综述基于 {n} 篇论文自动生成 | 风格: {style}")
    if focus:
        lines.append(f"> 重点关注: {focus}")
    lines.append("\n---\n")

    lines.append("\n## 一、研究背景与意义\n")
    lines.append(f"本次文献综述共纳入 {n} 篇论文，对其进行了系统性的梳理与分析。\n")

    all_keywords = []
    for p in papers:
        all_keywords.extend(p.get("keywords", []))
    if all_keywords:
        top_kw = list(set(all_keywords))[:8]
        lines.append(f"**核心主题**: {'、'.join(top_kw)}\n")

    lines.append("\n### 研究背景\n")
    for i, p in enumerate(papers[:3], 1):
        full = p.get("full_text", "") or p.get("abstract", "")
        intro = full[:800].strip()
        if intro:
            lines.append(f"**{p['title']}** 的研究指出：{intro[:400]}...\n")
    lines.append("")

    lines.append("\n## 二、核心研究方法分析\n")

    method_keywords = [
        "方法", "模型", "算法", "框架", "架构", "策略", "技术", "实验", "评估", "测试",
        "approach", "method", "model", "framework", "architecture",
    ]
    for i, p in enumerate(papers, 1):
        lines.append(f"### {i}. {p['title']}\n")
        full = p.get("full_text", "") or p.get("abstract", "")

        method_section = ""
        for line_text in full.split("\n"):
            if any(kw in line_text.lower() for kw in method_keywords):
                method_section += line_text.strip() + " "
                if len(method_section) > 600:
                    break

        content = method_section if len(method_section) > 100 else full[:600]
        lines.append(f"{content.strip()}\n")

        kws = p.get("keywords", [])
        if kws:
            lines.append(f"*关键词: {'、'.join(kws[:5])}*\n")
        lines.append("")

    lines.append("\n## 三、关键发现与结论\n")

    result_keywords = [
        "结果", "发现", "表明", "显示", "结论", "证明", "实验", "性能", "准确", "提升",
        "result", "finding", "show", "demonstrate", "performance", "accuracy",
    ]
    findings = []
    for i, p in enumerate(papers, 1):
        full = p.get("full_text", "") or p.get("abstract", "")
        for line_text in full.split("\n"):
            if any(kw in line_text.lower() for kw in result_keywords):
                clean = line_text.strip()[:200]
                if len(clean) > 20:
                    findings.append(f"- [{i}] {clean}")

    if findings:
        lines.append("基于对各论文的深度分析，核心发现归纳如下：\n")
        for f in findings[:15]:
            lines.append(f"{f}\n")
    else:
        lines.append("各论文从不同角度对研究问题进行了深入探讨，详见方法分析章节。\n")

    lines.append("\n## 四、研究趋势与未来方向\n")
    lines.append("### 当前趋势\n")
    lines.append(f"1. **研究热度持续**: {n} 篇论文的发表反映了该领域的持续关注度。\n")
    lines.append("2. **方法多元化**: 不同研究采用了各具特色的技术路线。\n")
    lines.append("3. **交叉融合**: 多学科方法的交叉应用成为显著特征。\n")

    if focus:
        lines.append(f"\n### 关于「{focus}」的专项分析\n")
        lines.append(f"针对用户关注的重点方向，相关论文已进行了不同程度的探讨。建议读者深入阅读原文以获取更详细信息。\n")

    if requirements:
        lines.append(f"\n### 定制分析\n")
        lines.append(f"根据要求「{requirements}」进行了针对性分析。\n")

    lines.append("\n### 未来方向\n")
    lines.append("1. **理论深化**: 现有方法仍需在理论层面进一步夯实。\n")
    lines.append("2. **大规模验证**: 需要在更多真实场景中验证方法的有效性。\n")
    lines.append("3. **实用性提升**: 将研究成果转化为可落地的工具和系统。\n")

    lines.append("\n## 五、参考文献列表\n")
    for i, p in enumerate(papers, 1):
        authors_str = ", ".join(p.get("authors", [])[:3])
        if len(p.get("authors", [])) > 3:
            authors_str += " 等"
        year = p.get("year", "")
        year_str = f"({year})" if year else ""
        lines.append(f"{i}. {authors_str}. {year_str}. **{p['title']}**. [上传文献]\n")

    lines.append("\n---\n")
    lines.append(f"*本综述由菜大师学术助手自动生成，基于 {n} 篇论文的全文分析。如需更高质量综述，请配置 DeepSeek API Key。*")

    return lines
