"""简历文件解析。"""
from pathlib import Path

from markitdown import MarkItDown


def parse_resume(file_path: str | Path) -> str:
    """将 PDF/DOCX 等转为 Markdown 文本。"""
    md = MarkItDown()
    result = md.convert(str(file_path))
    return result.text_content or ""
