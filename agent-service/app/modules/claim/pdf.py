"""生成教学用的理赔申请表 PDF（不依赖第三方 PDF 库）。

内容只用 ASCII，避免字体嵌入问题；这是一个最小可打印的单页 PDF。
"""


def _escape(text: str) -> str:
    return text.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")


APPLICATION_FORM_LINES = [
    "Anxinbao Insurance - Claim Application Form (Demo)",
    "",
    "For teaching demonstration only. Not accepted by any insurer.",
    "",
    "1. Policy number : ____________________________________",
    "2. Claim number  : ____________________________________",
    "3. Claimant name : ____________________________________",
    "4. Insured name  : ____________________________________",
    "5. ID number     : ____________________________________",
    "6. Phone number  : ____________________________________",
    "7. Claim type    : ( ) Medical   ( ) Accident",
    "                   ( ) Critical illness   ( ) Life",
    "8. Claim amount  : ____________________________________",
    "9. Incident date : ____________________________________",
    "10. Description  : ____________________________________",
    "                   ____________________________________",
    "11. Bank account : ____________________________________",
    "",
    "Attachments:",
    "  [ ] Medical invoices and expense list",
    "  [ ] Medical record / diagnosis certificate",
    "  [ ] Accident certificate (if applicable)",
    "  [ ] ID copy and bank card copy",
    "",
    "Signature: ____________________     Date: ______________",
]


def build_application_form() -> bytes:
    content = ["BT", "/F1 16 Tf", "72 780 Td", "24 TL"]
    for line in APPLICATION_FORM_LINES:
        if line:
            content.append(f"({_escape(line)}) Tj")
        content.append("T*")
    content.append("ET")
    stream = "\n".join(content)
    stream_bytes = stream.encode("latin-1")

    objects = [
        "<< /Type /Catalog /Pages 2 0 R >>",
        "<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        (
            "<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] "
            "/Resources << /Font << /F1 4 0 R >> >> /Contents 5 0 R >>"
        ),
        "<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica /Encoding /WinAnsiEncoding >>",
        f"<< /Length {len(stream_bytes)} >>\nstream\n{stream}\nendstream",
    ]

    out = bytearray(b"%PDF-1.4\n")
    offsets: list[int] = []
    for index, body in enumerate(objects, start=1):
        offsets.append(len(out))
        out += f"{index} 0 obj\n{body}\nendobj\n".encode("latin-1")

    xref_offset = len(out)
    out += f"xref\n0 {len(objects) + 1}\n".encode("latin-1")
    out += b"0000000000 65535 f \n"
    for offset in offsets:
        out += f"{offset:010d} 00000 n \n".encode("latin-1")
    out += (
        f"trailer\n<< /Size {len(objects) + 1} /Root 1 0 R >>\n"
        f"startxref\n{xref_offset}\n%%EOF\n"
    ).encode("latin-1")

    return bytes(out)
