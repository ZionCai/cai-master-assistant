"""
AI修改服务 —— 基于LLM对综述和PPT内容进行迭代修改。
支持流式返回，复用 DeepSeek API。
"""

import json
import logging
from typing import AsyncGenerator
import httpx
from app.config import settings

logger = logging.getLogger(__name__)

REQUEST_TIMEOUT = 120.0
MAX_CHARS = 12000

MODIFY_SYSTEM_PROMPT = """你是一位专业的学术内容编辑，擅长根据用户的修改指令精确地修改文献综述和演示文稿内容。

工作原则：
- 严格按用户的修改指令执行，不随意改变用户未提到的内容
- 保持原有的Markdown结构和格式
- 如果用户要求"更详细"，适当扩充相关内容，增加具体分析
- 如果用户要求"合并"或"精简"，保留核心内容，删减冗余
- 如果用户要求调整风格，以全局一致的方式修改措辞和语气
- 直接输出修改后的完整内容，无需解释修改了什么"""

PPT_MODIFY_SYSTEM_PROMPT = """你是一位专业的演示文稿编辑，擅长根据用户指令修改PPT内容结构。

你会收到一个JSON数组，每项代表一页幻灯片，格式为：
[{"index": 0, "title": "页标题", "content": "要点文本"}]

你需要根据用户的修改指令，返回修改后的JSON数组（同样的结构）。

工作原则：
- 严格按用户的修改指令执行
- 保持JSON结构不变
- 如果用户说"合并第X和第Y页"，则将两页内容整合为一页
- 如果用户说"删掉第X页"，则移除对应项
- 如果用户说"把第X页改得更详细"，则扩充该页content
- 只返回JSON数组，不要包含任何解释文字"""


async def modify_review_stream(
    original_content: str,
    instruction: str,
) -> AsyncGenerator[str, None]:
    """
    流式修改文献综述。

    Args:
        original_content: 原始综述Markdown
        instruction: 用户修改指令
    """
    # 截断过长内容
    content = original_content[:MAX_CHARS]
    truncation_note = ""
    if len(original_content) > MAX_CHARS:
        truncation_note = "\n\n（注意：原始内容过长已截断，请优先修改关键部分）"
        content += truncation_note

    user_msg = f"""以下是一篇文献综述的Markdown内容：

---

{content}

---

用户修改指令：{instruction}

请根据指令修改上述文献综述，直接输出完整的修改后Markdown内容。"""

    if not settings.llm_api_key:
        # 无LLM时返回原文加说明
        yield f"\n\n> ⚠ 未配置LLM API Key，无法进行AI修改。请在 .env 中配置 DEEPSEEK_API_KEY。\n\n---\n\n{original_content}"
        return

    async for chunk in _call_llm_stream(MODIFY_SYSTEM_PROMPT, user_msg):
        yield chunk


async def modify_ppt_content_stream(
    slides: list[dict],
    instruction: str,
) -> AsyncGenerator[str, None]:
    """
    流式修改PPT内容结构，返回JSON。

    Args:
        slides: [{"index": int, "title": str, "content": str}, ...]
        instruction: 用户修改指令
    """
    slides_json = json.dumps(slides, ensure_ascii=False, indent=2)

    user_msg = f"""当前PPT结构（JSON数组）：

{slides_json}

用户修改指令：{instruction}

请根据指令修改PPT结构，直接返回修改后的JSON数组。"""

    if not settings.llm_api_key:
        yield json.dumps(slides, ensure_ascii=False)
        return

    full_response = ""
    async for chunk in _call_llm_stream(PPT_MODIFY_SYSTEM_PROMPT, user_msg):
        full_response += chunk
        yield chunk


async def _call_llm_stream(system_prompt: str, user_message: str) -> AsyncGenerator[str, None]:
    """调用LLM API进行流式生成（非流式响应也转为逐块输出）。"""
    import asyncio

    async with httpx.AsyncClient(timeout=REQUEST_TIMEOUT) as client:
        try:
            resp = await client.post(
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
                    "temperature": 0.5,
                    "max_tokens": 8192,
                },
            )
            resp.raise_for_status()

            async for line in resp.aiter_lines():
                if line.startswith("data: "):
                    data = line[6:]
                    if data.strip() == "[DONE]":
                        break
                    try:
                        chunk = json.loads(data)
                        delta = chunk.get("choices", [{}])[0].get("delta", {})
                        content = delta.get("content", "")
                        if content:
                            yield content
                    except (json.JSONDecodeError, KeyError, IndexError):
                        continue
        except Exception as e:
            logger.error("LLM修改调用失败: %s", e)
            raise
