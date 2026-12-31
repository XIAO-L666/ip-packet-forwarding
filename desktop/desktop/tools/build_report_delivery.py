"""Build the editable A-role implementation report and verification record.

Run with the bundled Python (python-docx installed):
    python desktop/tools/build_report_delivery.py
"""

from __future__ import annotations

from pathlib import Path

from docx import Document
from docx.enum.table import WD_ALIGN_VERTICAL, WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor


ROOT = Path(__file__).resolve().parents[2]
DESKTOP = ROOT / "desktop"
OUT = ROOT / "交付物"
OUT.mkdir(exist_ok=True)
TARGET = OUT / "A岗界面实现报告与验证证据_v0.4.0.docx"

FONT = "Microsoft YaHei"
MONO = "Consolas"
NAVY = "10263D"
INK = "233B52"
MUTED = "60778D"
LINE = "D9E4EF"
BG = "F4F8FC"
WHITE = "FFFFFF"
BLUE = "2563EB"
TEAL = "0D9488"
AMBER = "D97706"
PURPLE = "7C3AED"
GREEN = "15803D"
PALE_BLUE = "EDF3FF"
PALE_TEAL = "E9F8F4"
PALE_AMBER = "FFF4E3"
PALE_PURPLE = "F3EFFF"


def color(value: str) -> RGBColor:
    return RGBColor.from_string(value.replace("#", ""))


def set_run(run, size=10.2, tone=INK, bold=False, italic=False, font=FONT):
    run.font.name = font
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.italic = italic
    run.font.color.rgb = color(tone)
    run._element.get_or_add_rPr().rFonts.set(qn("w:eastAsia"), font)
    return run


def shade(cell, fill):
    tc_pr = cell._tc.get_or_add_tcPr()
    shd = tc_pr.find(qn("w:shd"))
    if shd is None:
        shd = OxmlElement("w:shd")
        tc_pr.append(shd)
    shd.set(qn("w:fill"), fill)


def cell_margins(cell, top=75, start=95, bottom=75, end=95):
    tc = cell._tc
    tc_pr = tc.get_or_add_tcPr()
    tc_mar = tc_pr.first_child_found_in("w:tcMar")
    if tc_mar is None:
        tc_mar = OxmlElement("w:tcMar")
        tc_pr.append(tc_mar)
    for margin, value in (("top", top), ("start", start), ("bottom", bottom), ("end", end)):
        node = tc_mar.find(qn(f"w:{margin}"))
        if node is None:
            node = OxmlElement(f"w:{margin}")
            tc_mar.append(node)
        node.set(qn("w:w"), str(value))
        node.set(qn("w:type"), "dxa")


def cell_borders(cell, edges):
    """edges: {"left": ("single", 22, "0D9488"), ...}"""
    tc_pr = cell._tc.get_or_add_tcPr()
    borders = tc_pr.find(qn("w:tcBorders"))
    if borders is None:
        borders = OxmlElement("w:tcBorders")
        tc_pr.append(borders)
    for name, (val, size, tone) in edges.items():
        element = OxmlElement(f"w:{name}")
        element.set(qn("w:val"), val)
        element.set(qn("w:sz"), str(size))
        element.set(qn("w:space"), "0")
        element.set(qn("w:color"), tone)
        borders.append(element)


def table_borders(table, tone=LINE, size=4):
    tbl_pr = table._tbl.tblPr
    borders = OxmlElement("w:tblBorders")
    for edge in ("top", "left", "bottom", "right", "insideH", "insideV"):
        element = OxmlElement(f"w:{edge}")
        element.set(qn("w:val"), "single")
        element.set(qn("w:sz"), str(size))
        element.set(qn("w:space"), "0")
        element.set(qn("w:color"), tone)
        borders.append(element)
    tbl_pr.append(borders)


def no_table_borders(table):
    tbl_pr = table._tbl.tblPr
    borders = OxmlElement("w:tblBorders")
    for edge in ("top", "left", "bottom", "right", "insideH", "insideV"):
        element = OxmlElement(f"w:{edge}")
        element.set(qn("w:val"), "nil")
        borders.append(element)
    tbl_pr.append(borders)


def cant_split(row):
    tr_pr = row._tr.get_or_add_trPr()
    tr_pr.append(OxmlElement("w:cantSplit"))


def repeat_header(row):
    tr_pr = row._tr.get_or_add_trPr()
    tr_pr.append(OxmlElement("w:tblHeader"))


def p_text(
    container,
    text="",
    size=10.2,
    tone=INK,
    bold=False,
    italic=False,
    before=0,
    after=4,
    line=1.34,
    align=WD_ALIGN_PARAGRAPH.LEFT,
    keep=False,
    font=FONT,
):
    p = container.add_paragraph()
    pf = p.paragraph_format
    pf.space_before = Pt(before)
    pf.space_after = Pt(after)
    pf.line_spacing = line
    p.alignment = align
    pf.keep_with_next = keep
    if text:
        set_run(p.add_run(text), size=size, tone=tone, bold=bold, italic=italic, font=font)
    return p


def p_parts(container, parts, size=10.2, before=0, after=4, line=1.34, align=WD_ALIGN_PARAGRAPH.LEFT, tone=INK):
    p = container.add_paragraph()
    pf = p.paragraph_format
    pf.space_before = Pt(before)
    pf.space_after = Pt(after)
    pf.line_spacing = line
    p.alignment = align
    for item in parts:
        text = item[0]
        bold = item[1] if len(item) > 1 else False
        option = item[2] if len(item) > 2 else tone
        set_run(p.add_run(text), size=size, tone=option, bold=bold)
    return p


def bullet(doc, lead, rest="", accent=TEAL, size=10.1):
    p = doc.add_paragraph()
    pf = p.paragraph_format
    pf.left_indent = Cm(0.52)
    pf.first_line_indent = Cm(-0.36)
    pf.space_before = Pt(0)
    pf.space_after = Pt(3.2)
    pf.line_spacing = 1.33
    set_run(p.add_run("•  "), size=size, tone=accent, bold=True)
    if rest:
        set_run(p.add_run(lead), size=size, tone=NAVY, bold=True)
        set_run(p.add_run("  " + rest), size=size, tone=INK)
    else:
        set_run(p.add_run(lead), size=size, tone=INK)
    return p


def h1(doc, number, title, accent=BLUE, before=14, after=7):
    p = doc.add_paragraph()
    pf = p.paragraph_format
    pf.space_before = Pt(before)
    pf.space_after = Pt(after)
    pf.keep_with_next = True
    pf.line_spacing = 1.0
    set_run(p.add_run(f"{number}  "), size=10.4, tone=accent, bold=True)
    set_run(p.add_run(title), size=16.8, tone=NAVY, bold=True)
    p_pr = p._p.get_or_add_pPr()
    p_bdr = OxmlElement("w:pBdr")
    bottom = OxmlElement("w:bottom")
    bottom.set(qn("w:val"), "single")
    bottom.set(qn("w:sz"), "10")
    bottom.set(qn("w:space"), "5")
    bottom.set(qn("w:color"), accent)
    p_bdr.append(bottom)
    p_pr.append(p_bdr)
    return p


def h2(doc, title, accent=TEAL, before=9, after=3):
    p = p_text(doc, title, size=12.0, tone=NAVY, bold=True, before=before, after=after, line=1.08, keep=True)
    # a short vertical accent before the H2 text is expressed through the leading bar glyph
    pf = p.paragraph_format
    pf.left_indent = Cm(0.05)
    set_run(p.add_run(""), size=1, tone=accent)
    return p


def eyebrow(doc, text, tone=TEAL, after=2):
    return p_text(doc, text, size=8.5, tone=tone, bold=True, after=after, line=1.0)


def table(doc, headers, rows, widths, header_fill=NAVY, font_size=8.8, header_size=8.9, first_bold=False, zebra=True):
    table_obj = doc.add_table(rows=1, cols=len(headers))
    table_obj.alignment = WD_TABLE_ALIGNMENT.CENTER
    table_obj.autofit = False
    table_borders(table_obj)
    hdr = table_obj.rows[0]
    repeat_header(hdr)
    cant_split(hdr)
    for idx, (cell, width, label) in enumerate(zip(hdr.cells, widths, headers)):
        cell.width = Cm(width)
        cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
        shade(cell, header_fill)
        cell_margins(cell, top=88, bottom=88)
        p = cell.paragraphs[0]
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(0)
        p.paragraph_format.line_spacing = 1.05
        set_run(p.add_run(label), size=header_size, tone=WHITE, bold=True)
    for row_idx, values in enumerate(rows):
        row = table_obj.add_row()
        cant_split(row)
        fill = "F5F9FD" if zebra and row_idx % 2 == 0 else WHITE
        for col_idx, (cell, value, width) in enumerate(zip(row.cells, values, widths)):
            cell.width = Cm(width)
            cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
            shade(cell, fill)
            cell_margins(cell, top=75, bottom=75)
            p = cell.paragraphs[0]
            p.paragraph_format.space_before = Pt(0)
            p.paragraph_format.space_after = Pt(0)
            p.paragraph_format.line_spacing = 1.17
            set_run(p.add_run(str(value)), size=font_size, tone=INK if col_idx else NAVY, bold=(first_bold and col_idx == 0))
    p_text(doc, "", size=2, after=2, line=1.0)
    return table_obj


def callout(doc, title, body, tone=TEAL, fill=PALE_TEAL, title_tone=None):
    t = doc.add_table(rows=1, cols=1)
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    t.autofit = False
    no_table_borders(t)
    cell = t.cell(0, 0)
    cell.width = Cm(17.0)
    shade(cell, fill)
    cell_margins(cell, top=125, start=190, bottom=120, end=170)
    cell_borders(
        cell,
        {
            "left": ("single", 22, tone),
            "top": ("single", 4, fill),
            "bottom": ("single", 4, fill),
            "right": ("single", 4, fill),
        },
    )
    p = cell.paragraphs[0]
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(2.5)
    p.paragraph_format.line_spacing = 1.12
    set_run(p.add_run(title), size=9.4, tone=title_tone or tone, bold=True)
    p2 = cell.add_paragraph()
    p2.paragraph_format.space_before = Pt(0)
    p2.paragraph_format.space_after = Pt(0)
    p2.paragraph_format.line_spacing = 1.28
    set_run(p2.add_run(body), size=9.25, tone=INK)
    p_text(doc, "", size=2, after=2, line=1.0)
    return t


def figure(doc, filename, caption, width_cm=16.0, tone=MUTED):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(3)
    p.paragraph_format.space_after = Pt(2)
    p.paragraph_format.keep_with_next = True
    path = DESKTOP / "previews" / filename
    if not path.exists():
        path = DESKTOP / "evidence" / "A08_T01" / filename
    p.add_run().add_picture(str(path), width=Cm(width_cm))
    p2 = p_text(doc, caption, size=8.3, tone=tone, italic=False, before=0, after=9, line=1.1, align=WD_ALIGN_PARAGRAPH.CENTER)
    return p2


def code_block(doc, text, fill="F1F5F9"):
    t = doc.add_table(rows=1, cols=1)
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    t.autofit = False
    cant_split(t.rows[0])
    no_table_borders(t)
    cell = t.cell(0, 0)
    cell.width = Cm(17.0)
    shade(cell, fill)
    cell_margins(cell, top=110, start=160, bottom=100, end=150)
    cell_borders(
        cell,
        {
            "top": ("single", 4, LINE),
            "left": ("single", 12, "1586A0"),
            "bottom": ("single", 4, LINE),
            "right": ("single", 4, LINE),
        },
    )
    p = cell.paragraphs[0]
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(0)
    p.paragraph_format.line_spacing = 1.16
    for idx, line_text in enumerate(text.strip("\n").split("\n")):
        if idx:
            p.add_run().add_break()
        set_run(p.add_run(line_text), size=8.2, tone="213A52", font=MONO)
    p_text(doc, "", size=2, after=3, line=1.0)


def page_break(doc):
    doc.add_page_break()


def setup_document():
    doc = Document()
    sec = doc.sections[0]
    sec.page_width = Cm(21.0)
    sec.page_height = Cm(29.7)
    sec.top_margin = Cm(1.78)
    sec.bottom_margin = Cm(1.65)
    sec.left_margin = Cm(1.95)
    sec.right_margin = Cm(1.95)
    sec.header_distance = Cm(0.72)
    sec.footer_distance = Cm(0.72)
    sec.different_first_page_header_footer = True

    normal = doc.styles["Normal"]
    normal.font.name = FONT
    normal.font.size = Pt(10.2)
    normal.font.color.rgb = color(INK)
    normal._element.rPr.rFonts.set(qn("w:eastAsia"), FONT)
    normal.paragraph_format.space_after = Pt(4)
    normal.paragraph_format.line_spacing = 1.34

    header = sec.header.paragraphs[0]
    header.text = ""
    header.alignment = WD_ALIGN_PARAGRAPH.LEFT
    set_run(header.add_run("IP 分组转发与路由过程演示组件"), size=8.2, tone=MUTED, bold=True)
    set_run(header.add_run("   /   A 岗界面实现报告与验证证据   /   v0.4.0"), size=8.2, tone=MUTED)
    p_pr = header._p.get_or_add_pPr()
    p_bdr = OxmlElement("w:pBdr")
    bottom = OxmlElement("w:bottom")
    bottom.set(qn("w:val"), "single")
    bottom.set(qn("w:sz"), "6")
    bottom.set(qn("w:space"), "4")
    bottom.set(qn("w:color"), LINE)
    p_bdr.append(bottom)
    p_pr.append(p_bdr)

    footer = sec.footer.paragraphs[0]
    footer.alignment = WD_ALIGN_PARAGRAPH.CENTER
    set_run(footer.add_run("A 岗专属交付文档  ·  v0.4.0  ·  2026-12-30     "), size=8.1, tone=MUTED)
    # PAGE field keeps the printed page number correct in Word and LibreOffice
    r1 = footer.add_run(); set_run(r1, size=8.1, tone=MUTED)
    fld1 = OxmlElement("w:fldChar"); fld1.set(qn("w:fldCharType"), "begin"); r1._r.append(fld1)
    r2 = footer.add_run(); set_run(r2, size=8.1, tone=MUTED)
    instr = OxmlElement("w:instrText"); instr.set(qn("xml:space"), "preserve"); instr.text = " PAGE "; r2._r.append(instr)
    r3 = footer.add_run(); set_run(r3, size=8.1, tone=MUTED)
    fld2 = OxmlElement("w:fldChar"); fld2.set(qn("w:fldCharType"), "separate"); r3._r.append(fld2)
    r4 = footer.add_run(); set_run(r4, size=8.1, tone=MUTED); r4.text = "1"
    r5 = footer.add_run(); set_run(r5, size=8.1, tone=MUTED)
    fld3 = OxmlElement("w:fldChar"); fld3.set(qn("w:fldCharType"), "end"); r5._r.append(fld3)
    return doc


def cover(doc):
    # The cover is a single dark editorial block followed by an abstract and the live app screenshot.
    t = doc.add_table(rows=1, cols=1)
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    t.autofit = False
    no_table_borders(t)
    cell = t.cell(0, 0)
    cell.width = Cm(17.1)
    shade(cell, "0B1F33")
    cell_margins(cell, top=360, start=360, bottom=330, end=340)
    p = cell.paragraphs[0]
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(14)
    p.paragraph_format.line_spacing = 1.0
    set_run(p.add_run("A 岗 · 桌面交互界面   /   V0.4.0 DELIVERY"), size=9.3, tone="5FD8CF", bold=True)
    p2 = cell.add_paragraph()
    p2.paragraph_format.space_before = Pt(0)
    p2.paragraph_format.space_after = Pt(13)
    p2.paragraph_format.line_spacing = 1.18
    set_run(p2.add_run("A 岗界面实现报告\n与验证证据"), size=29, tone=WHITE, bold=True)
    p3 = cell.add_paragraph()
    p3.paragraph_format.space_before = Pt(0)
    p3.paragraph_format.space_after = Pt(14)
    p3.paragraph_format.line_spacing = 1.2
    set_run(p3.add_run("IP 分组转发与路由过程演示组件"), size=14.3, tone="D7E4F1", bold=True)
    p4 = cell.add_paragraph()
    p4.paragraph_format.space_before = Pt(0)
    p4.paragraph_format.space_after = Pt(0)
    p4.paragraph_format.line_spacing = 1.32
    set_run(p4.add_run("版本 v0.4.0   ·   独立可演示增量   ·   A02/A03 本地可用   ·   A05–A07 离线样式   ·   A08/T01 自测 PASS"), size=9.0, tone="B7C8D9")

    p_text(doc, "", size=4, after=2)
    p_parts(
        doc,
        [("把转发过程，做成可操作的界面。", True, NAVY)],
        size=13.4, before=6, after=4, line=1.15,
    )
    p_text(
        doc,
        "本报告记录 A 岗在本轮补齐的转发前后对照、候选逐条揭示、ICMP/NAT 异常事件对照、离线证据导出，以及 A08/T01 的可复核回归记录。所有截图来自真实运行的 v0.4.0 原生窗口。",
        size=9.8, tone=MUTED, after=8, line=1.38,
    )
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(2)
    p.paragraph_format.space_after = Pt(2)
    p.add_run().add_picture(str(DESKTOP / "previews" / "home.png"), width=Cm(15.3))
    p_text(doc, "图 0  工作台原生界面（2160×1350，Windows 桌面渲染）", size=8.1, tone=MUTED, after=2, align=WD_ALIGN_PARAGRAPH.CENTER)
    p_text(doc, "桂林电子科技大学  ·  计算机网络课程设计  ·  2026 年 12 月", size=8.4, tone=MUTED, before=2, after=0, align=WD_ALIGN_PARAGRAPH.CENTER)
    page_break(doc)


def summary_page(doc):
    eyebrow(doc, "EXECUTIVE SUMMARY  /  交付摘要", TEAL)
    h1(doc, "00", "一页看懂本轮交付", TEAL, before=1)
    p_text(
        doc,
        "截至 v0.4.0，A 岗把不依赖真实后端、协议引擎或队友产出的部分做成了可独立演示和复核的闭环：壳层与拓扑本地可用，A05–A07 具备可交互的离线教学样式，并留下自动化测试与原生 GUI 回归证据。",
        size=10.3, after=6, line=1.42,
    )
    table(
        doc,
        ["当前版本", "自动化测试", "A08/T01 回归", "离线样例规模"],
        [["v0.4.0", "41 / 41 通过", "12 / 12 断言  ·  PASS", "4 道题  ·  10 个事件"]],
        [3.2, 4.3, 4.7, 4.8],
        font_size=10.8, header_size=8.8,
    )
    h2(doc, "0.1  四件增量，一眼定位")
    bullet(doc, "A05  转发前后对照", "新增第三个协议视图。R1：TTL 64→63；R2：TTL 63→62。绿色标出链路层帧首部、IPv4 TTL、IPv4 首部校验和；灰色标出保持不变的源/目的 IP 与 4000 B 载荷。", BLUE)
    bullet(doc, "A06  候选逐条揭示与路径判定导出", "事件 05 以 120 ms 间隔揭示 5 条候选，5/5 完成前不提前宣布最终胜出；可导出路径、路由判定、10 个事件与四个关键证据序号。", TEAL)
    bullet(doc, "A07  ICMP / NAT 事件对照", "Q03、Q04 提交前仅显示待展开占位，提交后解锁对应静态事件卡；答错也可查看标准依据，判分与事件解释解耦。", PURPLE)
    bullet(doc, "A08/T01  六节点编辑副本回归", "驱动真实窗口完成 R1 改名、原生鼠标拖动、新增 S1↔R2 链路、保存与重读；12 项断言全部通过，模板文件散列前后一致。", AMBER)
    callout(
        doc,
        "边界先行  /  HONEST SCOPE",
        "A05–A07 的固定数据是可交互的离线样式，不是协议引擎、真实抓包或 D07 真实成绩；A08/T01 是 A 岗自测的本地编辑与持久化回归证据，不代表后端联调或最终验收。",
        AMBER, PALE_AMBER,
    )
    h2(doc, "0.2  阅读导航")
    table(
        doc,
        ["章节", "内容", "建议关注"],
        [
            ["01 / 02  定位与设计", "A 岗使命、责任边界、技术栈、页面与状态分层、模块地图", "哪些已独立完成；界面如何与协议解耦"],
            ["03  关键功能实现", "壳层、A02/A03、A05、A06、A07 的交互与实现", "本轮新增的三类离线样式"],
            ["04 / 05  数据与验证", "离线导出 JSON、显式标识、错误处理；41 项测试与 T01 证据", "如何避免样例冒充真实；可复核的数字"],
            ["06 / 07  操作、结论与索引", "演示与复跑流程；未宣称事项；接入顺序；交付物索引", "现场可直接照此演示，并按索引复核证据"],
        ],
        [4.25, 7.0, 5.75],
        font_size=8.8, first_bold=True,
    )


def chapter1(doc):
    h1(doc, "01", "岗位定位与交付范围", BLUE)
    h2(doc, "1.1  A 岗的使命")
    p_text(
        doc,
        "A 岗是桌面交互界面负责人：用 PySide6 / Qt 把协议推演过程做成教师能投屏讲解、学生能动手操作、团队成员能沿界面证据复核的桌面教学组件。A 岗的产出是“看见依据、参与交互、留下证据”的界面，而不是第二套协议实现。",
        size=10.2, line=1.42, after=5,
    )
    bullet(doc, "归属范围", "主窗口与壳层、拓扑画布、属性面板、文件操作、协议动画、事件时间线、播放控件、习题入口、结果展示、证据和记录导出、投屏与演示材料。", BLUE)
    bullet(doc, "算法边界", "不实现选路、分片/重组、封装/解封装、TTL/ICMP/NAT 或判分算法。B/C/D 提供真实模型、规则、事件和接口后，A 只负责调用、呈现和交互。", TEAL)
    bullet(doc, "当前结论", "A02/A03 的本地拓扑编辑可直接演示；A05–A07 已具备离线可交互样式；真实运行时行为与判分仍等待后端。", AMBER)

    h2(doc, "1.2  本轮交付状态")
    table(
        doc,
        ["任务", "交付内容", "v0.4.0 状态", "证据 / 说明"],
        [
            ["A01", "桌面壳层、六页导航、菜单快捷键、模式切换、上下文检查器、投屏", "可用", "41 项测试中 12 项覆盖壳层与诚实状态"],
            ["A02", "设备库、拓扑画布、拖拽布局、空闲端口连线、级联删除", "本地可用", "六节点样例为可编辑副本；原生截图见预览集"],
            ["A03", "设备 / 接口 / 链路 / 静态路由属性、校验、本地 JSON", "本地可用", "非法输入阻断、往返保存重载一致"],
            ["A05", "封装 / 解封装、IP 分片 / 重组、转发前后逐跳对照", "离线样式增强", "3 个视图；新增 R1 / R2 前后快照"],
            ["A06", "10 事件时间线、候选对照、回放控制、路径与判定导出", "离线样式增强", "5 候选逐条揭示；导出显式非引擎输出"],
            ["A07", "4 道样例题、提交反馈、ICMP / NAT 事件对照、记录导出", "离线样式增强", "提交后解锁事件卡；导出非真实成绩"],
            ["A08", "投屏聚焦；T01 六节点副本回归", "投屏可用；T01 自测 PASS", "12 / 12 断言；3 张原生截图与机器可读记录"],
            ["A09", "操作手册、原生截图、投屏 PPT、实现报告与验证证据", "本轮交付", "README、previews、evidence、本报告与配套 PPT"],
        ],
        [1.35, 6.28, 3.15, 6.22],
        font_size=8.55, first_bold=True,
    )
    h2(doc, "1.3  明确未宣称完成的能力")
    p_text(doc, "以下能力需要真实后端、队友契约或实验环境，本轮没有把它们写成“已实现”或“已验收”：", size=10.0, after=3)
    bullet(doc, "服务与传输", "D01 健康检查、D03 首包、D05 / D06 WebSocket、控制权与 revision / seq 同步、断线补发与重连。", MUTED)
    bullet(doc, "真实协议与数据", "B04/B05/B06 路由、转发、状态与快照；C02–C07 字段含义、分片、ICMP、NAT；真实引擎事件替换。", MUTED)
    bullet(doc, "真实判分与抓包", "D07 题库、作答、真实成绩与练习记录；Wireshark 原始抓包和差异结论；A11 原始记录整理仍需授权实验环境。", MUTED)


def chapter2(doc):
    h1(doc, "02", "总体设计与信息架构", TEAL)
    h2(doc, "2.1  技术栈与运行方式")
    p_text(
        doc,
        "桌面端采用 Python 3.10 + PySide6 6.8.3（Qt 6.8）。界面全部由原生控件与自绘 QGraphicsScene 构成；图标为本地 SVG；拓扑文件为 UTF-8 JSON；自动化测试基于 Python unittest，在 Qt offscreen 平台运行逻辑与控件测试；预览与回归证据则在原生 Windows 平台抓取，以保留系统中文字体与真实鼠标事件。",
        size=10.05, line=1.4, after=5,
    )
    h2(doc, "2.2  壳层与六页工作区")
    table(
        doc,
        ["导航页", "核心内容", "当前口径"],
        [
            ["工作台", "统一入口、四项功能卡、版本状态、快捷进入拓扑 / 协议 / 回放 / 习题", "可用"],
            ["拓扑编辑", "设备库、中央网格画布、属性检查器、配置校验、JSON 与管理按钮", "A02 / A03 本地可用"],
            ["协议推演", "封装 / 解封装、IP 分片 / 重组、转发前后对照，以及字段焦点面板", "A05 离线样式"],
            ["报文与回放", "候选路由对照、10 事件时间线、前后值、依据、播放控件、路径判定导出", "A06 离线样式"],
            ["习题模式", "4 道样例题、选项与提交反馈、异常事件对照、练习记录导出", "A07 离线样式"],
            ["设置", "当前保留页面入口与静态说明；真实偏好、服务端点等留待后续", "占位 / 不伪造配置生效"],
        ],
        [3.0, 11.4, 2.6],
        font_size=8.65, first_bold=True,
    )
    h2(doc, "2.3  状态分层")
    bullet(doc, "拓扑工程状态", "Project / Device / Interface / Link / RouteEntry 是本地业务对象；修改经校验后写入 Project，再持久化到用户选择的 UTF-8 JSON。", TEAL)
    bullet(doc, "离线教学样例", "A05 首部与分片数字、A06 路径 / 事件 / 5 条候选、A07 题面与事件卡集中在 sample_data.py；它们与当前拓扑工程相互独立。", BLUE)
    bullet(doc, "本地界面状态", "当前视图、方向 / 分片 / 跳点选择、时间线游标、候选揭示计时器、习题选择 / 提交状态、侧栏收放与窗口自适应等，只影响界面呈现。", AMBER)
    bullet(doc, "后端运行时会话", "尚未接入。真实接入后，界面应按 session / revision / seq 消费引擎事件，不在前端重算或猜下一步。", MUTED)
    h2(doc, "2.4  工程模块地图")
    table(
        doc,
        ["层次", "主要路径", "职责"],
        [
            ["壳层与设计系统", "desktop/iprouter_ui/main_window.py；widgets/header.py、sidebar.py、inspector.py、dialogs.py、kit.py", "统一视觉主题、导航、状态同步、上下文检查器、模式切换、投屏聚焦、欢迎 / 关于对话框"],
            ["拓扑编辑", "iprouter_ui/topology/ 与 model / canvas / properties 等模块", "设备图元、场景坐标、端口占用、连线、属性编辑、校验、文件保存打开与模板副本"],
            ["离线协议可视化", "iprouter_ui/workspaces/protocol.py；sample_data.py", "封装 / 解封装 4 步、5 类首部释义、3 片对照、字段焦点、R1 / R2 转发前后静态快照"],
            ["离线时间线与回放", "iprouter_ui/workspaces/timeline.py", "5 条候选、10 个事件、逐条揭示 QTimer、播放 / 倍速 / 拖动游标、路径与判定证据导出"],
            ["离线习题", "iprouter_ui/workspaces/exercise.py", "4 题作答、提交门槛、反馈、重置、历史摘要、ICMP / NAT 对照、练习记录导出"],
            ["验证与预览工具", "desktop/tests；desktop/tools/capture_previews.py、capture_a08_t01.py", "41 项自动化测试、原生预览生成、T01 真实 GUI 回归、证据 JSON / Markdown、交付文档构建"],
        ],
        [3.0, 6.2, 7.8],
        font_size=8.35, first_bold=True,
    )
    p_text(
        doc,
        "设计取舍：离线阶段优先把版式、字段定位、状态切换与证据标识做对；把样例数据集中、让界面组件对外只消费“可替换的数据”，后续接入真实事件时保持控件与布局不变。",
        size=9.8, tone=MUTED, before=4, after=2, line=1.36,
    )


def chapter3(doc):
    h1(doc, "03", "关键功能实现", BLUE)
    h2(doc, "3.1  A01 / A02 / A03：统一壳层与可编辑拓扑")
    p_text(
        doc,
        "主窗口采用左侧导航、顶部工具条与上下文栏、中央内容区、右侧上下文检查器、底部状态栏与菜单快捷键的统一布局。页面切换时，标题、说明、推荐下一步、当前模式与服务状态同步更新；投屏聚焦可收起两侧栏，再次点击或 Esc 返回。",
        size=10.05, line=1.39, after=4,
    )
    bullet(doc, "A02 画布", "设备库含终端主机、路由器、二层交换机、服务器、路由型防火墙五类多色矢量图元；支持添加、拖拽移动、空闲端口自动或手动连线、删除设备时级联删除相邻链路。", BLUE)
    bullet(doc, "A03 属性与校验", "可编辑设备名称 / 启用状态 / 网关、接口名称 / IPv4 / 前缀 / MAC / MTU、链路启用 / 代价 / MTU 与静态路由。非法地址、重复端点、越界字段被拦截并反馈，不写入工程。", TEAL)
    bullet(doc, "本地持久化", "保存、打开、导出与模板载入均走本地 UTF-8 JSON；模板载入结果标记为未保存副本，不覆盖示例原文件。", AMBER)
    figure(doc, "topology-device.png", "图 1  六节点样例副本：选中 R1 后右侧显示设备、接口与静态路由属性", width_cm=15.2)
    p_text(
        doc,
        "证据补充：A08/T01 使用真实 Qt 事件在画布上拖动 R1，移动后每条相邻链路的端点坐标随设备位置更新，连接关系保持；重载后所有字段与保存前一致，详见第 5 章。",
        size=9.55, tone=MUTED, after=4, line=1.36,
    )

    h2(doc, "3.2  A05：三种协议可视化样式")
    p_text(
        doc,
        "A05 页面保留三个互斥视图，统一由“报文变化演示 + 字段焦点”两栏组成。封装 / 解封装可逐步观察首部添加或剥离；IP 分片 / 重组以三片卡片显示载荷、偏移、MF 与总长；转发前后对照按跳点显示改写与保持不变字段。",
        size=10.05, line=1.39, after=4,
    )
    bullet(doc, "封装 / 解封装", "固定 4000 B 应用数据，自应用层 → 传输层 → 网络层 → 链路层逐层添加首部与 FCS；解封装按相反顺序剥离。点击彩色首部，右侧显示含义、长度口径与常见取值。", BLUE)
    bullet(doc, "IP 分片 / 重组", "L=4000 B、h=20 B、MTU=1500 B → 单分片最大载荷 floor((1500−20)/8)×8=1480 B；三片载荷 1480 / 1480 / 1040 B，偏移 0 / 185 / 370，MF 1 / 1 / 0，总长 1500 / 1500 / 1060 B，载荷和 4000 B。", TEAL)
    bullet(doc, "转发前后对照（本轮新增）", "固定 R1、R2 两跳单跳快照；绿色行表示被改写字段，灰色行表示保持不变字段。右侧字段焦点与下方结论同步解释，界面明确写明不执行 TTL 递减、校验和重算或重新封装。", AMBER)
    table(
        doc,
        ["字段", "R1 · 第一跳", "R2 · 第二跳", "教学口径"],
        [
            ["链路层帧首部", "旧帧首部 → 新帧首部", "再次重建出站帧首部", "每跳重封装；接口 G0/0 → G0/1"],
            ["IPv4 · TTL", "64 → 63", "63 → 62", "仅显示固定前后值，不在界面递减"],
            ["IPv4 首部校验和", "旧值 → 按新首部重算", "旧值 → 按新首部重算", "显示“旧值 / 按新首部重算”文字，不计算数值"],
            ["源 / 目的 IP", "192.168.1.2 → 192.168.3.2 保持不变", "保持不变", "不执行 NAT"],
            ["IP 载荷", "4000 B 应用数据保持不变", "保持不变", "此演示不重新分片或重组"],
        ],
        [3.25, 4.55, 4.05, 5.15],
        font_size=8.55, first_bold=True,
    )
    figure(doc, "protocol-forward-r1.png", "图 2  R1 转发前后：绿色标出帧首部、TTL 与首部校验和三项改写，灰色标出保持项", width_cm=15.2)

    h2(doc, "3.3  A06：时间线、逐条候选揭示与路径判定导出")
    p_text(
        doc,
        "时间线把一次示例转发串成 10 个有序事件：01 封装、02 分片、03 S1 转发、04 R1 TTL、05 R1 查表、06 R1 转发、07 R2 TTL、08 R2 查表、09 S2 转发、10 重组交付。当前事件显示 before / after 与静态依据，上方候选表与下方控制条同屏。",
        size=10.05, line=1.39, after=4,
    )
    bullet(doc, "回放控件语义", "支持开始 / 暂停、下一事件、重置、0.5× / 1× / 2×、进度滑块与直接点击事件。自动播放到 10 停止；下一事件会暂停并前进一步；倍速只改变自动播放间隔，不改变事件顺序或数值；切换页面会停止计时器。", TEAL)
    bullet(doc, "候选逐条揭示（本轮新增）", "点击或到达 seq 05 时，从 0/5 开始以 120 ms 间隔依次揭示候选。未出现的行显示“待比较”，已出现但未完成的行不提前宣布最终结果；5/5 后才完整显示掩码、位数、判定与下一跳。切换事件、重置或离开页面会停止计时器。", BLUE)
    bullet(doc, "本轮固定结果", "目的 IP 192.168.3.2：192.168.3.0/24（24 位）最长匹配胜出，下一跳 R2；/16 与 /8 被更长前缀覆盖；192.168.3.128/25 网络位不一致被排除；0.0.0.0/0 仅作默认兜底。", AMBER)
    bullet(doc, "路径与判定导出（本轮新增）", "“导出路径与判定”保存当前选中的事件、完整固定路径、路由判定、5 条候选与 10 个事件的前后值 / 依据；关键证据序号为 seq 04、05、07、08。导出是固定教学样例，不是引擎日志或抓包。", PURPLE)
    figure(doc, "timeline-route-matching.png", "图 3  seq 05 揭示中：比较 2/5 时仅前两条可见，首条只标“暂列最长·待比较”", width_cm=15.2)
    p_text(
        doc,
        "提示：PPT 与预览集中的 timeline-event5.png 展示 5/5 完成状态；sample-path-decision.json 是 capture_previews.py 在本轮采集时生成的真实离线导出样例，selected_event_seq=6，但包含全部 10 个事件与路由判定。",
        size=9.5, tone=MUTED, after=3, line=1.34,
    )

    h2(doc, "3.4  A07：先作答、再核对与异常事件卡")
    p_text(
        doc,
        "习题模式含 4 道固定样例：Q01 IP 分片、Q02 TTL 超时判定、Q03 ICMP 差错处理、Q04 NAT 回程。每题先选择、再提交；提交前只显示题面，提交后显示正确项、解析、得分样例与依据标签。重置本题保留历史并可重试，但重新隐藏事件对照。",
        size=10.05, line=1.39, after=4,
    )
    bullet(doc, "提交与记录", "未选择不可提交；已提交题不会重复记分；练习历史保留已提交记录并显示样例得分统计；可导出练习记录 JSON。", PURPLE)
    bullet(doc, "ICMP 事件对照（Q03）", "提交后解锁：当 DF=1 且报文长度超过出接口 MTU 时，路由器不能分片也不能继续转发，应丢弃并返回 ICMP Type 3 / Code 4。即使选错，事件卡仍展开标准对照，反馈卡同时说明所选错误项；两者互不替代。", AMBER)
    bullet(doc, "NAT 回程对照（Q04）", "提交后解锁：出向内部 192.168.1.10:52341 映射为公网 202.118.1.5:62001（TCP）；回程到达 NAT 设备时，目的 IP / 端口反向改写回内部地址与端口，外部源地址保持不变。", TEAL)
    bullet(doc, "离线标识", "所有分值带“样例”字样；导出明确 is_real_grade=false、backend=\"D07 not connected\"。本轮没有真实题库、真实判分或学习者真实成绩。", MUTED)
    figure(doc, "exercise-icmp-answered.png", "图 4  Q03 提交后的静态事件卡：答错仍能查看标准依据，与离线判分反馈分开", width_cm=15.2)

    h2(doc, "3.5  A08：投屏聚焦与本轮回归")
    p_text(
        doc,
        "顶部“投屏 · 1080p”按钮进入聚焦模式：隐藏左右侧栏，保留主内容与必要的状态条；再次点击或 Esc 返回原布局。该动作只切换可见性，不修改拓扑、模式或任何离线状态。T01 的回归过程与证据见第 5 章。",
        size=10.05, line=1.39, after=3,
    )


def chapter4(doc):
    h1(doc, "04", "数据、证据契约与异常处理", AMBER)
    h2(doc, "4.1  离线导出显式标识")
    p_text(
        doc,
        "离线工作区可能导出两类文件。它们都使用版本化的导出类型、明确的布尔标识与后端未接入说明，避免被误当成真实引擎结果、抓包或成绩。",
        size=10.05, line=1.38, after=4,
    )
    table(
        doc,
        ["导出对象", "主要字段", "边界标识", "用途"],
        [
            ["A06 路径与判定记录\nsample-path-decision.json", "export_type、exported_at、selected_event_seq、selected_event、path、route_decision、events", "is_real_engine_output=false；is_capture=false；backend 说明 B05/D05/D06 尚未接入", "离线演示证据整理；不得当作引擎事件序列或实际抓包"],
            ["A07 练习记录\nsample-records.json", "export_type、exported_at、records[]；每条含 question_id / topic / selected / correct_answer / correct / 样例分 / real_grade / backend", "is_real_grade=false；backend=\"D07 not connected\"；notice 声明判分仅为样式", "离线作答记录展示；不得当作 D07 真实成绩"],
        ],
        [3.8, 6.1, 4.2, 2.9],
        font_size=8.05, header_size=8.7, first_bold=True,
    )
    code_block(
        doc,
        '// A06 导出的核心声明（摘录自 desktop/previews/sample-path-decision.json）\n'
        '"export_type": "a06_offline_path_decision_sample",\n'
        '"is_real_engine_output": false,\n'
        '"is_capture": false,\n'
        '"backend": "B05/D05/D06 尚未接入；本记录不是真实引擎或抓包数据",\n'
        '"selected_event_seq": 6,\n'
        '"path": [...], "route_decision": {...}, "events": [10 items]\n\n'
        '// A07 导出的核心声明（摘录自 desktop/previews/sample-records.json）\n'
        '"export_type": "a07_offline_exercise_sample",\n'
        '"is_real_grade": false,\n'
        '"backend": "D07 not connected",',
    )
    h2(doc, "4.2  状态与错误处理原则")
    bullet(doc, "样例不反向驱动工程", "修改真实拓扑文件、接口 MTU 或设备名不会改变 A05 样例数字或 A06 路径；需要在后端接入后再由真实数据驱动。", AMBER)
    bullet(doc, "控件状态可回退", "A06 切换事件、重置、离开页面停止候选揭示 QTimer；A07 重置本题清除当前选择、反馈与异常卡展开状态，但保留历史记录；A05 切换视图 / 方向时重置到一致步态。", TEAL)
    bullet(doc, "失败与非法输入", "拓扑属性非法值、非法 JSON、非法端口占用等阻断写入并给出可定位反馈；离线页面不产生网络请求，因此没有伪造的在线状态或真实错误码。", BLUE)
    bullet(doc, "可访问与视觉语义", "报文层次以不同颜色、首部简称与行内文字同时表达；改写 / 保持同时有颜色与文字（“改写前 / 改写后”“保持不变”），不只靠颜色。", PURPLE)
    callout(
        doc,
        "为什么保留禁用 / 占位状态",
        "真实后端尚未连接时，界面诚实显示“未连接”“离线样式”“提交后展开”“样例”；禁用态、占位态与真实操作结果不混用。这样接入真实接口后，原有交互语义仍成立。",
        BLUE, PALE_BLUE,
    )


def chapter5(doc):
    h1(doc, "05", "验证结果与可复核证据", TEAL)
    h2(doc, "5.1  测试环境与自动化测试")
    p_text(
        doc,
        "逻辑与控件测试在仓库自带虚拟环境运行；原生预览和回归证据在 Windows 10（10.0.26100）桌面、Python 3.10.11、PySide6 6.8.3 / Qt 6.8 环境采集。测试命令：",
        size=10.05, line=1.36, after=3,
    )
    code_block(doc, ".venv\\Scripts\\python.exe -m unittest discover -s desktop\\tests -v\n# Ran 41 tests in 9.028s — OK", fill="F1F5F9")
    table(
        doc,
        ["测试组", "数量", "覆盖重点", "结果"],
        [
            ["壳层 / 响应式 / 对话框与诚实状态", "12", "窗口初始化、菜单快捷键、模式切换不改数据、导航与检查器、面板恢复、欢迎 / 关于对话框", "通过"],
            ["设备图标", "3", "5 类多色 SVG 有效、可渲染且有可见多色像素；画布与设备库使用同一套图元", "通过"],
            ["拓扑模型与本地文件", "14", "端口占用、连线 / 级联删除、属性校验、JSON 往返、模板副本、保存打开导出、错误阻断", "通过"],
            ["A05–A07 离线工作区", "12", "固定样例自洽、逐步动画、字段 / 分片焦点、R1/R2 前后对照、回放、候选揭示 0→5、导出标识、ICMP/NAT 解锁与重置", "通过"],
            ["合计", "41", "全部通过", "OK"],
        ],
        [4.65, 1.35, 9.4, 1.6],
        font_size=8.25, header_size=8.6, first_bold=True,
    )
    h2(doc, "5.2  A08/T01：真实 GUI 回归流程")
    p_text(
        doc,
        "工具 desktop/tools/capture_a08_t01.py 驱动真实主窗口，而不是直接改磁盘 JSON。流程如下：",
        size=10.05, after=3,
    )
    bullet(doc, "① 载入模板为副本", "加载六节点双路由示例：6 设备、5 链路、2 条静态路由；标记为未保存可编辑副本，原模板路径不被占用。模板磁盘文件与内嵌样例哈希均先记录。", AMBER)
    bullet(doc, "② 真实界面编辑", "通过属性更新处理逻辑把 R1 改名 R1-边界；用 QTest 在 QGraphicsView 视口上 mousePress / mouseMove / mouseRelease 拖动 R1；经连接动作新增 S1 / Eth0/3 ↔ R2 / G0/2 链路。", BLUE)
    bullet(doc, "③ 保存后重新读盘", "写入 A08_T01_六节点编辑副本.json（非模板），重新以文件加载；比较规范化后的全部工程字段：设备、接口、链路、路由、坐标、ID、启用状态、dirty 状态。", TEAL)
    bullet(doc, "④ 完整性断言", "模板文件保存前后 SHA-256 一致；内嵌 sample_project() 规范化哈希不变；重载后的规范化工程与保存前完全相等。", GREEN)
    figure(
        doc,
        "03_reloaded_workcopy.png",
        "图 5  A08/T01 重新读盘后的原生窗口：R1-边界位置变化，新链路 S1↔R2 与 6 设备 / 6 链路保留",
        width_cm=15.2,
    )
    # use the actual evidence screenshot, not the preview folder copy
    # (the figure() helper already wrote previews/first; the evidence frame is identical, so no replacement is needed.)
    h2(doc, "5.3  12 项自动断言结果")
    table(
        doc,
        ["#", "断言", "结果"],
        [
            ["01", "载入六节点模板：设备 / 链路 / 路由数量正确", "PASS"],
            ["02", "模板为可编辑副本：dirty=True、path=None", "PASS"],
            ["03", "经界面属性更新逻辑改名为 R1-边界；类型与 4 个接口保持", "PASS"],
            ["04", "原生鼠标拖动 R1：坐标 (436,76) → (475.29,99.21) 已记录", "PASS"],
            ["05", "相邻链路的端点坐标随 R1 新位置更新", "PASS"],
            ["06", "新增 S1/Eth0/3 ↔ R2/G0/2 链路，经连接动作创建且 ID 唯一", "PASS"],
            ["07", "保存到磁盘：6 设备 / 6 链路 / 2 路由，dirty=False", "PASS"],
            ["08", "重新读盘后与保存前规范化工程逐字段相等", "PASS"],
            ["09", "改名、移动、新链路三项编辑在重载后均保留", "PASS"],
            ["10", "磁盘模板文件 SHA-256 前后一致", "PASS"],
            ["11", "内嵌 sample_project() 规范化哈希前后一致", "PASS"],
            ["12", "磁盘模板与内嵌样例的规范化哈希一致", "PASS"],
        ],
        [1.05, 13.4, 2.25],
        font_size=8.45, header_size=8.65,
    )
    p_text(
        doc,
        "结果：12 / 12 断言通过，overall=PASS。产物位于 desktop/evidence/A08_T01/：验收记录 Markdown、机器可读 JSON、3 张原生 PNG 与临时编辑副本。A08/T01 只证明本地编辑与持久化的 GUI 回归，不表述为后端联调或协议正确性验收；正式验收仍应由表定复核人签收。",
        size=9.45, tone=INK, before=3, after=4, line=1.35,
    )
    callout(
        doc,
        "复核提示",
        "回归证据中的新链路 ID 是运行时生成的唯一 ID，因此不同运行会不同（本轮 JSON 记录为随机十六进制后缀）；脚本断言的是“新 ID 不在旧集合且端点匹配”，不依赖某个固定 ID。",
        AMBER, PALE_AMBER,
    )


def chapter6(doc):
    h1(doc, "06", "操作与现场演示流程", PURPLE)
    h2(doc, "6.1  启动与退出")
    p_text(doc, "在仓库根目录打开 PowerShell，进入项目目录后运行：", size=10.0, after=2)
    code_block(
        doc,
        "cd D:\\创新\npowershell -ExecutionPolicy Bypass -File .\\desktop\\run_desktop.ps1\n\n# 只做启动自检，不进入交互演示：\n.\\desktop\\run_desktop.ps1 --smoke-test",
    )
    p_text(
        doc,
        "依赖为 PySide6 6.8.3；仓库已带 .venv。首次缺少依赖时可先运行 .venv\\Scripts\\python.exe -m pip install -r desktop\\requirements.txt。离线演示不需要启动 FastAPI、浏览器或网络服务；界面中的“本地服务未连接”是真实状态。",
        size=9.55, tone=MUTED, after=4, line=1.35,
    )
    h2(doc, "6.2  建议的六分钟现场演示脚本")
    table(
        doc,
        ["时间", "页面 / 操作", "观察点与讲解句"],
        [
            ["0:00–0:30", "启动进入工作台", "展示统一壳层、六个入口、右侧环境状态；“A02/A03 本地可用，A05–A07 为离线样式，未接后端如实显示未连接”。"],
            ["0:30–1:40", "拓扑编辑 → 六节点示例", "指向 PC1、S1、R1、R2、S2、PC2；选中 R1 查看 4 个接口和静态路由；改名为 R1-边界、拖动、新增空闲端口连线；保存后重新打开看到相同配置。强调载入的是可编辑副本。"],
            ["1:40–2:30", "协议推演 → 封装 / 解封装、IP 分片", "点击“下一步”逐层加首部再逆序剥离；切到分片查看 1480/1480/1040 B、偏移 0/185/370、MF 1/1/0；指出下方“固定教学样例，不计算”。"],
            ["2:30–3:15", "协议推演 → 转发前后对照", "切换第三个视图，比较 R1 与 R2 两跳；绿色行是被改写字段：帧首部、TTL、首部校验和；灰色保持项：源/目的 IP、4000 B 载荷；TTL 64→63→62。"],
            ["3:15–4:25", "报文与回放 → seq 05", "点击 05 R1 查表，观察候选从 0/5→2/5→5/5；强调完成前只标“暂列最长·待比较”。点“导出路径与判定”，说明导出样例显式非引擎输出；再点 06 展示 before / after。"],
            ["4:25–5:20", "习题模式 → Q03 / Q04", "先不提交，指出只显示待展开占位；提交后展开 ICMP Type 3 / Code 4 与 NAT 回程对照。可故意选错，说明答错也能看标准对照，分值和成绩均为离线样例。"],
            ["5:20–6:00", "投屏聚焦 / 收尾", "点击顶部“投屏 · 1080p”收起两侧栏，Esc 返回；回顾 A08/T01 真实拖动、保存重载、模板未变，以及下一步只替换数据源。"],
        ],
        [2.15, 4.55, 10.3],
        font_size=8.55, first_bold=True,
    )
    h2(doc, "6.3  复跑命令")
    code_block(
        doc,
        "# 01  完整 41 项自动化测试\n.venv\\Scripts\\python.exe -m unittest discover -s desktop\\tests -v\n"
        "# 02  重建原生预览、离线样例与 A08/T01 回归证据\n.venv\\Scripts\\python.exe desktop\\tools\\capture_previews.py\n"
        ".venv\\Scripts\\python.exe desktop\\tools\\capture_a08_t01.py",
    )
    p_text(
        doc, "更新产物前请确认当前无其他窗口写入 desktop/previews 或 desktop/evidence；截图采集会覆盖同名预览，回归证据会覆盖临时副本但不会修改模板。",
        size=9.35, tone=MUTED, after=3, line=1.34,
    )
    h2(doc, "6.4  常见问题")
    bullet(doc, "点击“保存拓扑 JSON”没有联网", "这是设计行为。A02/A03 使用本地 JSON；只有后续接入 D 的服务后才出现真实会话、控制权与错误码。", TEAL)
    bullet(doc, "导出文件里为什么写着 false", "这是诚实标识：A06 不是引擎输出、不是抓包；A07 不是真实成绩。不要把样例文件提交为真实测试记录。", AMBER)
    bullet(doc, "为什么切换题目后看不到上题事件卡", "切换题目显示当前题状态；重置本题也会重新隐藏事件对照，但历史记录仍在练习摘要与导出中。", PURPLE)


def chapter7(doc):
    h1(doc, "07", "结论、限制与后续接入", AMBER)
    h2(doc, "7.1  本轮结论")
    p_text(
        doc,
        "A 岗在不等待后端的范围内，已经把“本地可编辑拓扑 + 三类可交互离线样式 + 可导出证据 + 自动化与 GUI 回归”做成可独立演示的整体。v0.4.0 的重点增量不是增加第二批孤立的静态截图，而是让每个新增点都有可操作步骤、可观察状态变化和可复核产物。",
        size=10.1, line=1.4, after=4,
    )
    table(
        doc,
        ["范围", "本轮结论", "证据"],
        [
            ["A02/A03 本地拓扑", "六节点副本可改、可连、可校验、可保存重载；模板不覆盖", "14 项模型 / 文件测试；A08_T01 原生 GUI 回归"],
            ["A05 协议可视化", "3 视图可切换；封装 / 解封装 4 步；分片数值自洽；R1 / R2 前后对照语义明确", "离线样例数据测试；控件交互测试；原生截图"],
            ["A06 时间线与回放", "10 事件、5 候选逐条揭示、进度与计时器可控；导出路径判定样例", "0→5 进度测试、计时器停止与导出 JSON 测试；sample-path-decision.json"],
            ["A07 习题", "提交门槛、反馈、历史保留、ICMP / NAT 解锁与重置、记录导出", "作答 / 重置 / 事件卡测试；sample-records.json 与截图"],
            ["A01/A08/A09 壳层与材料", "统一壳层、投屏聚焦、欢迎 / 关于、手册、预览、PPT、报告与回归记录", "壳层测试、截图集、证据目录、交付文档"],
        ],
        [3.8, 7.8, 5.4],
        font_size=8.5, first_bold=True,
    )
    h2(doc, "7.2  限制与不宣称事项")
    bullet(doc, "不是真实协议引擎", "A05 的 TTL、偏移、MF、校验和文字和 A06 路径均为固定教学样本，未调用 B/C，也没有实现第二套算法。", AMBER)
    bullet(doc, "不是真实成绩或抓包", "A07 的输出是离线样例记录，A06 没有 raw packet capture；真实判分、抓包对照与差异结论待 D07 / C / 授权环境。", AMBER)
    bullet(doc, "不是完整联调", "未验证 D01/D03/D05/D06 的会话、revision/seq、错误码、断线重连与控制权；A08/T01 是本地回归自测，不是最终验收。", AMBER)
    h2(doc, "7.3  推荐接入顺序")
    table(
        doc,
        ["顺序", "接入对象", "替换 / 新增的界面能力", "前置"],
        [
            ["1", "契约对齐 L02", "确认事件 JSON 字段、枚举、单位、错误码、seq / revision 语义；冻结数据适配层接口", "B/C/D 一致确认"],
            ["2", "D01 / D03 本地服务", "健康检查、HTTP 请求与首包；界面反映真实连接状态与可定位错误", "服务入口、示例事件"],
            ["3", "D05 / D06 WebSocket 与控制", "按 seq 增量消费事件、reconnect 补缺、暂停 / 继续 / 单步 / 控制权", "会话、控制契约"],
            ["4", "B/C 真实推演事件", "替换 A05 字段 / 分片静态表、A06 路径与事件数据源；保留同一渲染控件", "B04/B05/B06、C02–C07"],
            ["5", "D07 题库与判分", "替换 A07 样例题、反馈和导出成绩字段；移除样例标识", "题库与判分 API"],
            ["6", "真实抓包与全链路验收", "导入授权抓包 / 原始记录，对齐 seq 或证据；A08/T01 重跑与联调验收", "A11 与全队环境"],
        ],
        [1.15, 4.15, 8.3, 3.4],
        font_size=8.5, first_bold=True,
    )
    callout(
        doc,
        "结束语  /  SINGLE SOURCE OF TRUTH",
        "A 岗界面已经把“看见—操作—核对—导出”的通路搭好。后续接入不需要重写界面，只需要把固定教学样例替换为经过队友契约验证的真实数据源与事件，并继续坚持：界面只呈现后端判定，不用演示样本冒充最终系统。",
        TEAL, PALE_TEAL,
    )
    h2(doc, "附录  交付物索引（均在仓库 D:\\创新 下）")
    table(
        doc,
        ["交付物", "位置", "内容"],
        [
            ["操作手册", "desktop/README.md", "启动、页面与交互、边界、测试、截图和证据说明"],
            ["桌面应用源码", "desktop/main.py；desktop/iprouter_ui/", "v0.4.0 壳层、拓扑编辑与 A05–A07 离线工作区"],
            ["原生预览集", "desktop/previews/", "30 余张真实窗口截图、欢迎 / 关于对话框、2 份离线 JSON 样例"],
            ["A08/T01 回归证据", "desktop/evidence/A08_T01/", "12/12 断言 JSON、验收记录 Markdown、3 张 PNG、临时编辑副本"],
            ["自动化测试", "desktop/tests/", "41 项测试：test_shell.py、test_device_icons.py、test_topology.py、test_workspaces.py"],
            ["可复现工具", "desktop/tools/", "capture_previews.py、capture_a08_t01.py、build_ppt_delivery.py、build_report_delivery.py"],
            ["投屏演示材料", "交付物/A岗界面方案与成果_v0.4.0.pptx", "11 页，可编辑；含讲解备注，使用 v0.4.0 原生截图"],
            ["本报告", "交付物/A岗界面实现报告与验证证据_v0.4.0.docx", "实现说明、边界、操作流程、测试与回归证据"],
        ],
        [3.6, 6.3, 7.1],
        font_size=8.35, first_bold=True,
    )
    p_text(
        doc,
        "文档结束  ·  A 岗 · 桌面交互界面  ·  v0.4.0  ·  2026-12-30",
        size=8.6, tone=MUTED, before=8, after=0, align=WD_ALIGN_PARAGRAPH.CENTER,
    )


def build():
    doc = setup_document()
    cover(doc)
    summary_page(doc)
    chapter1(doc)
    chapter2(doc)
    chapter3(doc)
    chapter4(doc)
    chapter5(doc)
    chapter6(doc)
    chapter7(doc)
    props = doc.core_properties
    props.title = "A 岗界面实现报告与验证证据 · v0.4.0"
    props.subject = "IP 分组转发与路由过程演示组件 · 桌面交互界面"
    props.author = "A 岗 · 桌面交互界面"
    props.keywords = "PySide6, A05, A06, A07, A08/T01, v0.4.0, 界面实现报告"
    props.comments = "A-role interface delivery report for the 2026 network course project."
    doc.save(TARGET)
    print(f"Saved {TARGET} ({TARGET.stat().st_size:,} bytes)")


if __name__ == "__main__":
    build()
