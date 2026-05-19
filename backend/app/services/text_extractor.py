"""
文本提取服务 —— 从PDF、DOCX、TXT文件中提取全文内容。
pdfplumber 为主解析引擎，PyPDF2 为备选。
"""

import io
import re
import logging
from pathlib import Path

logger = logging.getLogger(__name__)


def extract_text(file_path: str, file_type: str, original_filename: str = "") -> dict:
    """
    从文件中提取文本内容。

    Args:
        file_path: 文件路径
        file_type: 文件类型 (pdf / docx / txt)
        original_filename: 原始文件名

    Returns:
        {"title": str, "abstract": str, "full_text": str, "keywords": list, "year": int|None}
    """
    text = ""
    pdf_metadata = {}

    if file_type == "pdf":
        text, pdf_metadata = _extract_from_pdf(file_path)
    elif file_type == "docx":
        text = _extract_from_docx(file_path)
    elif file_type == "txt":
        text = _extract_from_txt(file_path)
    else:
        raise ValueError(f"不支持的文件格式: {file_type}")

    if not text.strip():
        raise ValueError("未能从文件中提取到文本内容，文件可能为扫描版PDF或图片")

    return _parse_paper_content(text, original_filename, pdf_metadata)


def _extract_from_pdf(file_path: str) -> tuple[str, dict]:
    """
    从PDF中提取文本。优先使用 pdfplumber，失败时回退到 PyPDF2。
    返回 (text, metadata_dict)。
    """
    text = ""
    metadata = {}

    # 尝试 pdfplumber
    try:
        import pdfplumber

        with pdfplumber.open(file_path) as pdf:
            metadata = dict(pdf.metadata) if pdf.metadata else {}
            text_parts = []
            for page in pdf.pages[:50]:
                page_text = page.extract_text()
                if page_text:
                    text_parts.append(page_text)
                # 尝试提取表格
                tables = page.extract_tables()
                for table in tables:
                    for row in table:
                        row_text = " | ".join(
                            str(cell) for cell in row if cell and str(cell).strip()
                        )
                        if row_text:
                            text_parts.append(row_text)
            text = "\n\n".join(text_parts)
            if text.strip():
                logger.info("pdfplumber 成功提取 %d 页 (%d 字符)", len(pdf.pages), len(text))
                return text, metadata
            logger.warning("pdfplumber 提取为空，回退到 PyPDF2")
    except ImportError:
        logger.warning("pdfplumber 未安装，使用 PyPDF2")
    except Exception as e:
        logger.warning("pdfplumber 解析失败 (%s)，回退到 PyPDF2", e)

    # 回退到 PyPDF2
    try:
        from PyPDF2 import PdfReader

        reader = PdfReader(file_path)
        if reader.metadata:
            metadata = {k: str(v) for k, v in (reader.metadata or {}).items()}
        text_parts = []
        for page in reader.pages[:50]:
            page_text = page.extract_text()
            if page_text:
                text_parts.append(page_text)
        text = "\n\n".join(text_parts)
        logger.info("PyPDF2 提取完成 (%d 字符)", len(text))
    except Exception as e:
        logger.error("PyPDF2 解析失败: %s", e)
        raise ValueError(f"PDF解析失败: {e}")

    return text, metadata


def _extract_from_docx(file_path: str) -> str:
    """从DOCX中提取文本。"""
    from docx import Document

    doc = Document(file_path)
    paragraphs = []
    for para in doc.paragraphs:
        if para.text.strip():
            paragraphs.append(para.text)

    for table in doc.tables:
        for row in table.rows:
            row_text = []
            for cell in row.cells:
                if cell.text.strip():
                    row_text.append(cell.text.strip())
            if row_text:
                paragraphs.append(" | ".join(row_text))

    return "\n\n".join(paragraphs)


def _extract_from_txt(file_path: str) -> str:
    """从TXT中提取文本，自动检测编码。"""
    for encoding in ["utf-8", "gbk", "gb2312", "gb18030", "latin-1"]:
        try:
            with open(file_path, "r", encoding=encoding) as f:
                return f.read()
        except (UnicodeDecodeError, UnicodeError):
            continue
    with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
        return f.read()


def _parse_paper_content(
    text: str, filename: str = "", pdf_metadata: dict | None = None
) -> dict:
    """
    从全文文本中智能解析论文元数据。

    优先级：
    1. PDF元数据中的标题
    2. 文件名（去扩展名）
    3. "标题/Title"正则匹配
    """
    metadata = pdf_metadata or {}
    text = text.strip()

    # --- 标题 ---
    title = ""
    # PDF元数据标题优先
    for key in ("/Title", "Title", "title"):
        if metadata.get(key) and str(metadata[key]).strip():
            title = str(metadata[key]).strip()
            break
    # 文件名降级
    if not title and filename:
        # 去掉扩展名
        title = Path(filename).stem.strip()
    # 文本中正则匹配标题（第一行非空、长度合理的文本）
    if not title:
        lines = [l.strip() for l in text.split("\n") if l.strip()]
        for line in lines[:5]:
            if 5 <= len(line) <= 200 and not line.startswith(("http", "DOI", "©")):
                title = line
                break
    if not title:
        title = "未命名论文"

    # --- 摘要 ---
    abstract = ""
    # 中文摘要
    abs_match = re.search(
        r"(?:摘\s*要|内容提要)[：:]*\s*(.+?)(?:\n\s*(?:关键词|关键字|关\s*键\s*词|1[\.\s]|一[\.\s、]|引\s*言|前\s*言|\n\s*\n))",
        text, re.DOTALL | re.IGNORECASE
    )
    if abs_match:
        abstract = abs_match.group(1).strip()[:3000]
    # 英文摘要
    if not abstract:
        abs_match = re.search(
            r"(?:Abstract|ABSTRACT)[：:]*\s*(.+?)(?:\n\s*(?:Keywords|KEYWORDS|1[\.\s]|Introduction|\n\s*\n))",
            text, re.DOTALL
        )
        if abs_match:
            abstract = abs_match.group(1).strip()[:3000]
    # 降级：前2000字
    if not abstract:
        abstract = text[:2000].strip()

    # --- 关键词 ---
    keywords = []
    # 中文关键词
    kw_match = re.search(
        r"(?:关键词|关键字|关\s*键\s*词)[：:]\s*(.+?)(?:\n|$)",
        text, re.IGNORECASE
    )
    if kw_match:
        kw_text = kw_match.group(1)
        keywords = [
            kw.strip()
            for kw in re.split(r"[;；,，\s]+", kw_text)
            if kw.strip() and len(kw.strip()) > 1
        ]
    # 英文关键词
    if not keywords:
        kw_match = re.search(
            r"(?:Keywords|KEYWORDS)[：:]\s*(.+?)(?:\n|$)",
            text
        )
        if kw_match:
            kw_text = kw_match.group(1)
            keywords = [
                kw.strip().rstrip(".")
                for kw in re.split(r"[;,]\s*", kw_text)
                if kw.strip() and len(kw.strip()) > 1
            ]

    # --- 年份 ---
    year = None
    year_match = re.search(r"(20\d{2})", text[:1000])
    if year_match:
        year = int(year_match.group(1))

    return {
        "title": title,
        "abstract": abstract,
        "full_text": text,
        "keywords": keywords,
        "year": year,
    }
