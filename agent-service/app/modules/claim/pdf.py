"""理赔申请表 PDF（中文版，静态资源）。

文件由 scripts/generate_claim_form.py 生成（fpdf2 + 内嵌中文字体），
这里只负责读取字节，因此运行时不依赖任何 PDF 库。
"""

from pathlib import Path

FORM_PATH = Path(__file__).resolve().parents[3] / "data" / "claim-application-form.pdf"


def build_application_form() -> bytes:
    """返回中文版理赔申请表 PDF；文件缺失时抛 FileNotFoundError。"""
    return FORM_PATH.read_bytes()
