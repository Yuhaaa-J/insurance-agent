"""生成中文版《理赔申请书》PDF（教学演示用）。

用法（需要临时安装 fpdf2，不写入项目依赖）：
    uv run --with fpdf2 python scripts/generate_claim_form.py

原理：用 fpdf2 把 Windows 的 SimHei 字体子集嵌入 PDF，保证任何阅读器都能显示中文。
生成后由 app/modules/claim/pdf.py 读取，作为静态资源返回。
"""

from pathlib import Path

from fpdf import FPDF

PROJECT_ROOT = Path(__file__).resolve().parents[1]
OUTPUT = PROJECT_ROOT / "data" / "claim-application-form.pdf"

FONT_CANDIDATES = [
    Path(r"C:\Windows\Fonts\simhei.ttf"),
    Path(r"C:\Windows\Fonts\msyh.ttf"),
    Path("/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc"),
    Path("/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc"),
]


def find_font() -> Path:
    for candidate in FONT_CANDIDATES:
        if candidate.exists():
            return candidate
    raise SystemExit("没有找到可用的中文字体，请用 --font 指定 TTF 字体路径")


class ClaimForm(FPDF):
    def header(self) -> None:
        pass

    def footer(self) -> None:
        self.set_y(-12)
        self.set_font("cjk", size=8)
        self.set_text_color(130, 130, 130)
        self.cell(0, 5, "教学演示版 · 不构成真实理赔申请", align="C")

    def section(self, title: str) -> None:
        self.ln(2)
        self.set_font("cjk", size=11)
        self.set_text_color(20, 20, 20)
        self.cell(0, 7, title, new_x="LMARGIN", new_y="NEXT")

    def field_row(
        self,
        left_label: str,
        left_value: str,
        right_label: str = "",
        right_value: str = "",
        full_width: bool = False,
    ) -> None:
        self.set_font("cjk", size=10)
        self.set_text_color(60, 60, 60)
        self.cell(30, 8, left_label)
        self.set_text_color(20, 20, 20)
        if full_width:
            self.cell(0, 8, left_value, border=1, new_x="LMARGIN", new_y="NEXT")
            return
        self.cell(58, 8, left_value, border=1)
        if right_label:
            self.set_text_color(60, 60, 60)
            self.cell(30, 8, right_label)
            self.set_text_color(20, 20, 20)
            self.cell(0, 8, right_value, border=1)
        self.ln(8)


def build(pdf_path: Path) -> None:
    font = find_font()
    pdf = ClaimForm(format="A4")
    pdf.set_margins(15, 12, 15)
    pdf.set_auto_page_break(auto=True, margin=15)
    pdf.add_font("cjk", "", str(font))
    pdf.add_page()

    # 标题
    pdf.set_font("cjk", size=20)
    pdf.set_text_color(20, 20, 20)
    pdf.cell(0, 12, "理赔申请书", align="C", new_x="LMARGIN", new_y="NEXT")
    pdf.set_font("cjk", size=9)
    pdf.set_text_color(120, 120, 120)
    pdf.cell(0, 5, "（教学演示版 · 仅用于课程演示，不构成真实理赔申请）", align="C", new_x="LMARGIN", new_y="NEXT")
    pdf.ln(2)

    # 一、保单与申请人信息
    pdf.section("一、保单与申请人信息")
    pdf.field_row("保单号：", "", "理赔案件号：", "")
    pdf.field_row("投保人：", "", "被保险人：", "")
    pdf.field_row("身份证号：", "", "联系电话：", "")
    pdf.field_row("理赔类型：", "□ 医疗    □ 意外    □ 重疾    □ 寿险", full_width=True)
    pdf.field_row("出险日期：", "", "报案日期：", "")
    pdf.field_row("理赔金额：", "小写：￥", "大写：", "")

    # 二、事故 / 病情描述
    pdf.section("二、事故或病情描述")
    pdf.set_font("cjk", size=10)
    pdf.set_text_color(20, 20, 20)
    pdf.cell(0, 32, "", border=1, new_x="LMARGIN", new_y="NEXT")
    pdf.ln(2)

    # 三、收款账户
    pdf.section("三、理赔款收款账户")
    pdf.field_row("开户银行：", "", "账户姓名：", "")
    pdf.field_row("银行账号：", "")

    # 四、申请材料
    pdf.section("四、随附申请材料")
    materials = [
        "□ 理赔申请书（本表）",
        "□ 被保险人身份证件",
        "□ 医疗费用发票及费用清单",
        "□ 病历 / 出院小结 / 诊断证明",
        "□ 事故证明（意外险适用）",
        "□ 银行卡复印件",
        "□ 保险合同 / 电子保单",
        "□ 其他：________________",
    ]
    pdf.set_font("cjk", size=9.5)
    for index in range(0, len(materials), 2):
        left = materials[index]
        right = materials[index + 1] if index + 1 < len(materials) else ""
        pdf.cell(88, 8, left)
        pdf.cell(0, 8, right, new_x="LMARGIN", new_y="NEXT")

    # 五、声明与签名
    pdf.section("五、申请人声明")
    pdf.set_font("cjk", size=9.5)
    pdf.set_text_color(60, 60, 60)
    pdf.multi_cell(
        0,
        7,
        "本人保证以上填写内容及所附材料真实、完整，同意承保公司为理赔审核之目的收集、使用相关信息。"
        "本人知悉：本表为教学演示模板，实际理赔须使用承保公司提供的正式申请书。",
    )
    pdf.ln(6)
    pdf.set_text_color(20, 20, 20)
    pdf.cell(90, 9, "申请人签名：____________________")
    pdf.cell(0, 9, "日期：______年____月____日", new_x="LMARGIN", new_y="NEXT")

    # 底部提示
    pdf.ln(6)
    pdf.set_font("cjk", size=8.5)
    pdf.set_text_color(120, 120, 120)
    pdf.multi_cell(
        0,
        5.5,
        "提示：本商城不直接受理、审核或支付理赔。具体材料、时效和结论以承保公司要求为准。",
    )

    pdf.output(str(pdf_path))


if __name__ == "__main__":
    build(OUTPUT)
    print(f"written: {OUTPUT} ({OUTPUT.stat().st_size} bytes)")
