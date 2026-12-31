"""Build the editable A-role interface presentation from the final v0.4.0 previews.

Run with the bundled Python (python-pptx installed):
    python desktop/tools/build_ppt_delivery.py
"""

from __future__ import annotations

from pathlib import Path

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Inches, Pt


ROOT = Path(__file__).resolve().parents[2]
DESKTOP = ROOT / "desktop"
SHOTS = DESKTOP / "previews"
OUT = ROOT / "交付物"
OUT.mkdir(exist_ok=True)
TARGET = OUT / "A岗界面方案与成果_v0.4.0.pptx"

FONT = "Microsoft YaHei"
NAVY = "10263D"
DEEP = "0A1D31"
INK = "172D43"
MUTED = "60778D"
LINE = "DCE7F2"
BG = "F4F8FC"
WHITE = "FFFFFF"
BLUE = "2563EB"
TEAL = "0D9488"
AMBER = "D97706"
PURPLE = "7C3AED"
RED = "DC2626"
GREEN = "15803D"
PALE_BLUE = "ECF3FF"
PALE_TEAL = "E8F8F4"
PALE_AMBER = "FFF4E3"
PALE_PURPLE = "F2EDFF"


def rgb(value: str) -> RGBColor:
    return RGBColor.from_string(value.replace("#", ""))


def rect(slide, x, y, w, h, fill, line=None, radius=False, line_width=0.8):
    kind = MSO_SHAPE.ROUNDED_RECTANGLE if radius else MSO_SHAPE.RECTANGLE
    shape = slide.shapes.add_shape(kind, Inches(x), Inches(y), Inches(w), Inches(h))
    shape.fill.solid()
    shape.fill.fore_color.rgb = rgb(fill)
    if line:
        shape.line.color.rgb = rgb(line)
        shape.line.width = Pt(line_width)
    else:
        shape.line.fill.background()
    if radius:
        try:
            shape.adjustments[0] = 0.12
        except Exception:
            pass
    return shape


def textbox(
    slide,
    x,
    y,
    w,
    h,
    text,
    size=14,
    color=INK,
    bold=False,
    align=PP_ALIGN.LEFT,
    valign=MSO_ANCHOR.TOP,
    font=FONT,
    line_spacing=1.12,
    margins=(0, 0, 0, 0),
):
    shape = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = shape.text_frame
    tf.clear()
    tf.word_wrap = True
    tf.margin_left = Inches(margins[0])
    tf.margin_right = Inches(margins[1])
    tf.margin_top = Inches(margins[2])
    tf.margin_bottom = Inches(margins[3])
    tf.vertical_anchor = valign
    lines = text.split("\n")
    for index, line in enumerate(lines):
        p = tf.paragraphs[0] if index == 0 else tf.add_paragraph()
        p.alignment = align
        p.line_spacing = line_spacing
        p.space_before = Pt(0)
        p.space_after = Pt(0)
        r = p.add_run()
        r.text = line
        r.font.name = font
        r.font.size = Pt(size)
        r.font.bold = bold
        r.font.color.rgb = rgb(color)
    return shape


def rich_lines(slide, x, y, w, h, lines, size=12, color=INK, spacing=1.12):
    """Lines are (text, bold, optional colour) tuples, one paragraph per line."""
    shape = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = shape.text_frame
    tf.clear()
    tf.word_wrap = True
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    for i, item in enumerate(lines):
        text, bold = item[:2]
        tone = item[2] if len(item) >= 3 else color
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.space_before = Pt(0)
        p.space_after = Pt(0)
        p.line_spacing = spacing
        r = p.add_run()
        r.text = text
        r.font.name = FONT
        r.font.size = Pt(size)
        r.font.bold = bold
        r.font.color.rgb = rgb(tone)
    return shape


def pill(slide, x, y, w, h, text, fill, color, size=9.2, bold=True):
    rect(slide, x, y, w, h, fill, None, True)
    return textbox(
        slide,
        x + 0.04,
        y + 0.01,
        w - 0.08,
        h - 0.02,
        text,
        size=size,
        color=color,
        bold=bold,
        align=PP_ALIGN.CENTER,
        valign=MSO_ANCHOR.MIDDLE,
    )


def footer(slide, number, dark=False):
    fg = "7F98AE" if dark else "8A9DAF"
    if not dark:
        rect(slide, 0.55, 7.09, 12.23, 0.012, "DCE7F2")
        textbox(slide, 0.55, 7.15, 7.0, 0.2, "计算机网络课程设计  ·  A 岗桌面交互界面  ·  v0.4.0", 8.5, fg)
    textbox(slide, 10.9, 7.15, 1.88, 0.2, f"{number:02d} / 11", 8.5, fg, align=PP_ALIGN.RIGHT)


def header(slide, eyebrow, title, subtitle="", accent=BLUE, title_size=25.5):
    rect(slide, 0.55, 0.42, 0.075, 0.24, accent)
    textbox(slide, 0.72, 0.405, 11.8, 0.28, eyebrow, 9.6, accent, True)
    textbox(slide, 0.55, 0.73, 12.15, 0.55, title, title_size, NAVY, True)
    if subtitle:
        textbox(slide, 0.57, 1.25, 12.0, 0.31, subtitle, 10.8, MUTED)


def shot(slide, name, x, y, w, caption=None, caption_color=MUTED):
    path = SHOTS / name
    h = w * 0.625
    rect(slide, x - 0.025, y - 0.025, w + 0.05, h + 0.05, WHITE, LINE, True, 0.8)
    slide.shapes.add_picture(str(path), Inches(x), Inches(y), width=Inches(w), height=Inches(h))
    if caption:
        textbox(slide, x, y + h + 0.065, w, 0.22, caption, 8.9, caption_color, align=PP_ALIGN.CENTER)
    return h


def notes(slide, text):
    slide.notes_slide.notes_text_frame.text = text


def new_slide(prs, bg=BG):
    s = prs.slides.add_slide(prs.slide_layouts[6])
    s.background.fill.solid()
    s.background.fill.fore_color.rgb = rgb(bg)
    return s


def build():
    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    prs.core_properties.title = "A 岗界面方案与成果 · IP 分组转发与路由过程演示组件"
    prs.core_properties.subject = "计算机网络课程设计 · A 岗桌面交互界面 v0.4.0"
    prs.core_properties.author = "A 岗 · 桌面交互界面"
    prs.core_properties.keywords = "PySide6, 协议可视化, 离线样式, A08/T01, v0.4.0"

    # ── 01 cover ────────────────────────────────────────────────────────
    s = new_slide(prs, DEEP)
    rect(s, 0, 0, 13.333, 0.09, "2F6BFF")
    # restrained geometric decoration on the dark canvas
    c = s.shapes.add_shape(MSO_SHAPE.OVAL, Inches(10.25), Inches(-1.55), Inches(5.0), Inches(5.0))
    c.fill.solid(); c.fill.fore_color.rgb = rgb("0E2A43"); c.line.fill.background()
    c = s.shapes.add_shape(MSO_SHAPE.OVAL, Inches(-1.45), Inches(5.1), Inches(4.6), Inches(4.6))
    c.fill.solid(); c.fill.fore_color.rgb = rgb("0D2439"); c.line.fill.background()
    textbox(s, 0.72, 0.62, 5.6, 0.25, "A 岗 · 桌面交互界面  /  V0.4.0 DELIVERY", 10.2, "5FD8CF", True)
    textbox(s, 0.7, 1.35, 5.4, 1.55, "把转发过程\n做成可操作的界面", 35, WHITE, True, line_spacing=1.1)
    textbox(s, 0.72, 2.95, 5.3, 0.35, "A 岗界面方案与成果", 18.5, "D7E4F1", True)
    rect(s, 0.74, 3.5, 1.12, 0.045, "2DD4BF")
    textbox(
        s, 0.72, 3.78, 5.25, 0.92,
        "IP 分组转发与路由过程演示组件\n从可编辑拓扑出发，逐层观察字段、\n转发前后、事件回放与样例练习。",
        13.2, "B7C8D9", line_spacing=1.32,
    )
    cover_pills = [
        (0.72, 1.48, "A02 / A03  本地可用", TEAL),
        (2.3, 1.9, "A05–A07  离线样式", BLUE),
        (4.3, 1.28, "A08 / T01  PASS", AMBER),
    ]
    for x, w, text, tone in cover_pills:
        rect(s, x, 5.15, w, 0.35, "12314A", "28506C", True, 0.8)
        textbox(s, x + 0.04, 5.17, w - 0.08, 0.29, text, 9.1, "DDECF8", True, PP_ALIGN.CENTER, MSO_ANCHOR.MIDDLE)
    textbox(s, 0.72, 6.83, 5.4, 0.24, "桂林电子科技大学  ·  计算机网络课程设计  ·  2026 年 12 月", 8.8, "7F98AE")
    # native screenshot on the right
    rect(s, 6.06, 1.32, 6.74, 4.29, "12314A", "2A5874", True, 1.0)
    s.shapes.add_picture(str(SHOTS / "home.png"), Inches(6.14), Inches(1.40), width=Inches(6.58), height=Inches(4.1125))
    textbox(s, 6.14, 5.69, 6.5, 0.24, "原生窗口截图 2160×1350  ·  工作台与上下文检查器", 8.7, "8FAAC0", align=PP_ALIGN.RIGHT)
    footer(s, 1, dark=True)
    notes(s, "本汇报只讲 A 岗独立完成的桌面交互界面。所有数字来自本地工程或原生截图；未接入后端的能力明确标为离线样式，不冒充真实引擎输出。")

    # ── 02 four completed increments ────────────────────────────────────
    s = new_slide(prs)
    header(s, "01 / 本轮增量", "本轮补齐的四件独立交付", "全部不依赖后端、队友或真实判分：先把可见、可点、可导出、可复核做扎实。", TEAL)
    cards = [
        ("A05", "协议可视化", "3 个视图  ·  2 跳逐字段对照", "封装 / 解封装、IP 分片 / 重组、转发前后对照。", "新增：TTL 64→63→62；帧首部、TTL、首部校验和标绿，源/目的 IP 与载荷保持不变。", BLUE, PALE_BLUE),
        ("A06", "时间线与回放", "10 个事件  ·  5 条候选逐条揭示", "seq 05 以 120 ms 逐条揭示；未完成前只标“暂列最长·待比较”。", "新增：5/5 后才宣布 R2 胜出；可导出路径、候选判定与关键事件证据 JSON。", TEAL, PALE_TEAL),
        ("A07", "习题与异常对照", "4 道样例题  ·  2 张 ICMP / NAT 事件卡", "先独立作答，提交后才显示正确项、解析与关联事件。", "新增：Q03 / Q04 解锁静态异常对照；答错也能看标准依据，判分与对照解耦。", PURPLE, PALE_PURPLE),
        ("A08", "T01 回归证据", "12 / 12 自动断言  ·  PASS", "真实窗口改名、原生鼠标拖动 R1、新增 S1↔R2 链路，再保存重载。", "新增：重载后 6 设备 / 6 链路 / 2 路由全字段一致；模板文件散列前后不变。", AMBER, PALE_AMBER),
    ]
    for idx, (code, title, metric, line1, line2, tone, pale) in enumerate(cards):
        col, row = idx % 2, idx // 2
        x = 0.55 + col * 6.2
        y = 1.72 + row * 2.52
        rect(s, x, y, 6.03, 2.26, WHITE, LINE, True, 0.8)
        rect(s, x, y + 0.18, 0.065, 0.48, tone)
        pill(s, x + 0.22, y + 0.21, 0.82, 0.36, code, pale, tone, 12.2)
        textbox(s, x + 1.18, y + 0.2, 4.6, 0.34, title, 17.4, NAVY, True)
        textbox(s, x + 0.24, y + 0.75, 5.55, 0.28, metric, 10.4, tone, True)
        textbox(s, x + 0.24, y + 1.13, 5.55, 0.3, line1, 10.4, INK)
        textbox(s, x + 0.24, y + 1.62, 5.55, 0.46, line2, 9.6, MUTED)
    footer(s, 2)
    notes(s, "四张卡片对应本轮改动：A05 新增转发前后对照；A06 新增候选逐条揭示与导出；A07 增加 ICMP/NAT 事件对照；A08 完成 T01 的真实窗口回归证据。")

    # ── 03 shell ────────────────────────────────────────────────────────
    s = new_slide(prs)
    header(s, "02 / 壳层与入口", "完整壳层让每个工作区都能独立演示", "六页导航、上下文检查器、演示/习题模式与一键投屏；未连接状态如实显示。", BLUE)
    shot(s, "home.png", 0.55, 1.66, 8.25, "v0.4.0 原生工作台：左侧导航、中央工作区、右侧上下文检查器")
    rect(s, 9.08, 1.68, 3.68, 4.93, DEEP, None, True, 0.8)
    textbox(s, 9.34, 1.93, 3.14, 0.26, "壳层不是空壳", 9.4, "5FD8CF", True)
    textbox(s, 9.33, 2.3, 3.15, 0.48, "一组稳定、诚实的\n桌面交互骨架", 18.3, WHITE, True, line_spacing=1.14)
    rows = [
        ("01", "统一入口", "工作台 / 拓扑编辑 / 协议推演 / 报文与回放 / 习题模式 / 设置"),
        ("02", "上下文同步", "页面名、描述、下一步与底部状态同步；投屏时收起两侧栏，Esc 返回"),
        ("03", "真实状态", "演示 / 习题切换只改界面提示；本地服务显示“未连接”，不伪造在线"),
    ]
    yy = 3.18
    for code, title, body in rows:
        pill(s, 9.34, yy, 0.38, 0.29, code, "183B55", "6EDCD0", 8.2)
        textbox(s, 9.84, yy - 0.015, 2.55, 0.27, title, 11.2, WHITE, True)
        textbox(s, 9.34, yy + 0.37, 3.05, 0.55, body, 9.1, "B8C9D8", line_spacing=1.28)
        yy += 1.02
    footer(s, 3)
    notes(s, "壳层从主页直接进入各工作区。右侧上下文检查器会随页面改变。演示模式与习题模式是界面提示切换，不会修改任何协议或判分状态。")

    # ── 04 topology ─────────────────────────────────────────────────────
    s = new_slide(prs)
    header(s, "03 / A02 · A03  拓扑编辑", "先画得对：六节点模板、属性和 JSON 都可操作", "侧栏设备库、中央画布、右侧属性面板三段式布局；全部是本地编辑，不依赖后端。", TEAL)
    shot(s, "topology-device.png", 0.55, 1.69, 8.3, "加载六节点样例副本，选中 R1 查看设备、接口与静态路由属性")
    yy = 1.78
    items = [
        ("A02", "拓扑画布", "PC / 路由器 / 交换机 / 服务器 / 防火墙；添加、拖拽、空闲端口自动或手动连线、级联删除。", BLUE),
        ("A03", "属性与校验", "设备启用状态、接口 IP/前缀/MAC/MTU、链路代价；非法 IP、重复端点、悬空引用会被拦截。", TEAL),
        ("JSON", "本地持久化", "保存 / 打开 UTF-8 JSON；模板载入就是可编辑副本，保存重载连接与配置一致。", AMBER),
    ]
    for code, title, body, tone in items:
        rect(s, 9.1, yy, 3.68, 1.45, WHITE, LINE, True, 0.8)
        pill(s, 9.29, yy + 0.18, 0.78 if code != "JSON" else 0.86, 0.3, code, {BLUE: PALE_BLUE, TEAL: PALE_TEAL, AMBER: PALE_AMBER}[tone], tone, 8.6)
        textbox(s, 10.27, yy + 0.18, 2.25, 0.32, title, 12.2, NAVY, True)
        textbox(s, 9.3, yy + 0.62, 3.24, 0.72, body, 9.2, MUTED, line_spacing=1.26)
        yy += 1.62
    footer(s, 4)
    notes(s, "A02/A03 已经本地可用。右侧面板可以看到 R1 的 4 个接口和静态路由。持久化是本地文件，不调用 D 的服务。")

    # ── 05 A05 encap and fragment ───────────────────────────────────────
    s = new_slide(prs)
    header(s, "04 / A05  协议可视化", "把封装、分片和改写字段摊在同一屏", "封装 / 解封装 4 步，IP 分片三片对照；彩色首部、分片卡与字段焦点联动。", BLUE)
    shot(s, "protocol-encap-full.png", 0.55, 1.73, 6.0, "封装 4/4：以太网帧首部 + IPv4 首部 + 传输层首部 + 3200 B 数据 + FCS")
    shot(s, "protocol-fragment.png", 6.78, 1.73, 6.0, "分片 / 重组：4000 B 载荷拆为 1480 / 1480 / 1040 B，总长 1500 / 1500 / 1060 B")
    rect(s, 0.55, 6.27, 12.23, 0.62, WHITE, LINE, True, 0.8)
    facts = [
        ("4 步", "封装逐层建立 · 解封装逆序剥离", BLUE),
        ("3 片", "偏移 0 / 185 / 370  ·  MF 1 / 1 / 0", TEAL),
        ("5 类字段", "IP、TTL、传输层、链路首部、FCS 均可点选释义", AMBER),
    ]
    for i, (big, small, tone) in enumerate(facts):
        x = 0.77 + i * 4.03
        textbox(s, x, 6.39, 0.85, 0.3, big, 13.1, tone, True)
        textbox(s, x + 0.92, 6.42, 2.9, 0.27, small, 9.1, INK)
    footer(s, 5)
    notes(s, "封装四条步骤逐层加首部，解封装逆序。分片样例只展示计算好的固定数字：L=4000B,h=20B,MTU=1500B得到1480/1480/1040，界面不实时计算。")

    # ── 06 forwarding diff ──────────────────────────────────────────────
    s = new_slide(prs)
    header(s, "05 / A05  本轮新增", "转发前后对照：只改该改的，其余保持", "同一 IPv4 数据报经过 R1、R2 的单跳快照；绿色为改写行，灰色为保持行。", BLUE)
    shot(s, "protocol-forward-r1.png", 0.55, 1.73, 6.0, "R1 · 第一跳：TTL 64→63，改写新帧首部与 IPv4 首部校验和")
    shot(s, "protocol-forward-r2.png", 6.78, 1.73, 6.0, "R2 · 第二跳：TTL 63→62，源/目的 IP 与 4000 B 载荷仍保持不变")
    bottom = [
        ("改写 3 项", "链路层帧首部 · IPv4 TTL · IPv4 首部校验和", BLUE, PALE_BLUE),
        ("保持 2 项", "源 / 目的 IP 地址 · IP 载荷 4000 B 应用数据", MUTED, "EEF2F6"),
        ("边界", "固定教学样例，不执行 TTL 递减、校验和重算或重新封装的算法", AMBER, PALE_AMBER),
    ]
    for i, (title, body, tone, pale) in enumerate(bottom):
        x = 0.55 + i * 4.1
        rect(s, x, 6.02, 3.96, 0.9, pale, None, True, 0.8)
        textbox(s, x + 0.18, 6.13, 3.6, 0.24, title, 10.2, tone, True)
        textbox(s, x + 0.18, 6.43, 3.6, 0.39, body, 8.6, INK, line_spacing=1.2)
    footer(s, 6)
    notes(s, "这是本轮 A05 新增的第三视图。R1 从 G0/0 到 G0/1，TTL64变63；R2再变成62。界面仅呈现固定前后快照，不能作为真实引擎结果。")

    # ── 07 timeline ─────────────────────────────────────────────────────
    s = new_slide(prs)
    header(s, "06 / A06  时间线与回放", "候选逐条揭示，5/5 完成后才宣布胜出", "事件 05 触发 120 ms 候选比较；所有播放控制只移动本地查看游标。", TEAL)
    shot(s, "timeline-route-matching.png", 0.55, 1.73, 6.0, "比较中 2/5：只揭示前两条，首条仅标“暂列最长·待比较”")
    shot(s, "timeline-event5.png", 6.78, 1.73, 6.0, "比较完成 5/5：/25 最长匹配胜出 → 下一跳 R2；其余四条给出淘汰原因")
    rect(s, 0.55, 6.16, 12.23, 0.72, WHITE, LINE, True, 0.8)
    chip_text = [
        ("10", "个顺序事件", "封装→分片→转发→查表→重组"),
        ("5", "条候选依据", "掩码 / 前缀 / 判定 / 下一跳"),
        ("4", "个关键证据", "seq 04 · 05 · 07 · 08 可导出"),
        ("0", "次引擎调用", "全程固定教学样例，仅 UI 状态"),
    ]
    for i, (num, title, body) in enumerate(chip_text):
        x = 0.75 + i * 3.03
        textbox(s, x, 6.24, 0.48, 0.36, num, 17.5, TEAL, True)
        textbox(s, x + 0.52, 6.23, 2.25, 0.22, title, 9.6, INK, True)
        textbox(s, x + 0.52, 6.52, 2.35, 0.22, body, 8.1, MUTED)
    footer(s, 7)
    notes(s, "当播放或点击到 seq05，会看到候选逐条揭示。实现上是 QTimer 逐个改变行的可见性与判定文本，不是协议引擎。导出文件明确写 is_real_engine_output=false。")

    # ── 08 exercise ─────────────────────────────────────────────────────
    s = new_slide(prs)
    header(s, "07 / A07  习题与异常对照", "先作答，再核对：判分与事件依据分开", "Q03 / Q04 提交前只显示占位；提交后解锁对应 ICMP 差错或 NAT 回程静态对照。", PURPLE)
    shot(s, "exercise-feedback-right.png", 0.55, 1.73, 3.95, "Q01 答对：+10 分（样例）＋解析＋依据标签")
    shot(s, "exercise-icmp-answered.png", 4.69, 1.73, 3.95, "Q03 提交后：DF=1 且超 MTU → ICMP Type 3 / Code 4")
    shot(s, "exercise-nat-answered.png", 8.83, 1.73, 3.95, "Q04 提交后：回程目的地址 / 端口反向还原")
    # three concise reading notes under the screenshots
    y = 4.62
    notes_items = [
        ("提交门槛", "只选择不算提交；同一已提交题不会重复记分。重置本题保留历史、重新隐藏异常事件对照。", PURPLE, PALE_PURPLE),
        ("答错也能看标准对照", "Q03 图中选 A 得 0 分，事件卡仍展开\nType 3 / Code 4；判分与事件依据解耦，不混淆。", AMBER, PALE_AMBER),
        ("导出明示样例", "记录 JSON 含 is_real_grade:false、scoring:“sample_only / D07 not connected”；本轮没有真实成绩。", TEAL, PALE_TEAL),
    ]
    for i, (title, body, tone, pale) in enumerate(notes_items):
        x = 0.55 + i * 4.1
        rect(s, x, y, 3.96, 1.37, pale, None, True, 0.8)
        textbox(s, x + 0.18, y + 0.14, 3.55, 0.27, title, 10.8, tone, True)
        textbox(s, x + 0.18, y + 0.52, 3.55, 0.74, body, 9.2, INK, line_spacing=1.3)
    textbox(s, 0.57, 6.25, 12.15, 0.29, "内置 4 道离线样例题：IP 分片、TTL 超时判定、ICMP 对差错、NAT 回程；均可重置重试与导出练习记录。", 9.2, MUTED)
    footer(s, 8)
    notes(s, "三张截图分别是普通判分样例、ICMP答错后依然解锁对照、NAT回程对照。Q03/Q04只是静态事件样例，不参与评分。导出记录明确不是真实成绩。")

    # ── 09 A08 T01 evidence ─────────────────────────────────────────────
    s = new_slide(prs, "0A1D31")
    rect(s, 0.55, 0.42, 0.075, 0.24, AMBER)
    textbox(s, 0.72, 0.405, 11.8, 0.28, "08 / A08 · T01  回归证据", 9.6, "F6B657", True)
    textbox(s, 0.55, 0.73, 12.2, 0.55, "保存、重载、模板不动：T01 回归 PASS 12/12", 25.5, WHITE, True)
    textbox(s, 0.57, 1.25, 12.0, 0.31, "capture_a08_t01.py 驱动真实主窗口；不是手工修 JSON，也不是只比对截图。", 10.8, "9FB3C6")
    rect(s, 0.53, 1.75, 8.56, 4.98, "12314A", "2A506B", True, 0.8)
    s.shapes.add_picture(str(DESKTOP / "evidence" / "A08_T01" / "03_reloaded_workcopy.png"), Inches(0.6), Inches(1.82), width=Inches(8.42), height=Inches(5.2625))
    # crop bottom slightly with footer? image goes to 7.08, footer overlays at 7.15; okay
    textbox(s, 9.38, 1.78, 3.37, 0.25, "A08_T01 · 真实 GUI 回归", 9.3, "61D8CF", True)
    textbox(s, 9.35, 2.10, 3.4, 0.64, "12 / 12", 34, "F6B657", True)
    textbox(s, 9.4, 2.82, 3.35, 0.32, "自动断言通过 · PASS", 12.2, WHITE, True)
    facts = [
        ("真实拖动", "QTest 在 QGraphicsView 视口上按下、移动、释放；R1 (436,76) → (475.29,99.21)，相邻链路跟随。"),
        ("真实输入", "R1 通过属性处理逻辑改名为 R1-边界；经连接动作新增 S1/Eth0/3 ↔ R2/G0/2。"),
        ("完整读盘", "保存后新建加载，6 设备 / 6 链路 / 2 路由全部字段与保存前规范化 JSON 相等。"),
        ("模板不变", "示例模板磁盘 SHA-256 前后一致；内存样例与磁盘模板一致。"),
    ]
    yy = 3.32
    for title, body in facts:
        rect(s, 9.4, yy + 0.06, 0.055, 0.29, AMBER)
        textbox(s, 9.55, yy, 3.1, 0.26, title, 10.3, WHITE, True)
        textbox(s, 9.55, yy + 0.29, 3.14, 0.55, body, 8.7, "AEC1D2", line_spacing=1.26)
        yy += 0.84
    textbox(s, 9.4, 6.8, 3.3, 0.22, "证据：desktop/evidence/A08_T01/", 8.0, "7895AC")
    footer(s, 9, dark=True)
    notes(s, "T01 的正式回归证据保存在 evidence/A08_T01。报告有完整断言、坐标、ID、哈希和3张原生截图。此项只证明本地编辑与持久化，不代表后端联调验收。")

    # ── 10 engineering quality ─────────────────────────────────────────
    s = new_slide(prs)
    header(s, "09 / 工程实现与验证", "界面与协议解耦，离线结果也可复核", "PySide6 6.8.3 · Qt 6.8 · Python 3.10；统一主题、独立工作区、显式样例标识与自动化回归。", BLUE)
    # implementation map
    layers = [
        (0.55, 1.78, 7.55, 0.72, "A01 壳层", "main_window · header · sidebar · inspector · dialogs", NAVY, WHITE),
        (0.55, 2.67, 7.55, 0.95, "A02 / A03  拓扑编辑", "Project / Device / Interface / Link / RouteEntry  ·  graphics canvas  ·  property editors  ·  UTF-8 JSON", TEAL, WHITE),
        (0.55, 3.80, 7.55, 1.30, "A05–A07  离线工作区", "protocol.py  ·  timeline.py  ·  exercise.py  ·  sample_data.py\n固定样例数据 + QTimer 本地 UI 状态 + 可导出证据；不调用真实引擎", BLUE, WHITE),
        (0.55, 5.28, 7.55, 0.72, "验证与交付材料", "tests 41  ·  capture_previews.py  ·  capture_a08_t01.py  ·  README / PPT / 报告", AMBER, WHITE),
    ]
    for x, y, w, h, title, sub, tone, fg in layers:
        rect(s, x, y, w, h, tone, None, True, 0.8)
        textbox(s, x + 0.22, y + 0.12, w - 0.44, 0.28, title, 12.0, fg, True)
        textbox(s, x + 0.22, y + 0.45, w - 0.44, max(0.24, h - 0.49), sub, 8.7, "D8E4EF", line_spacing=1.22)
    # right quality cards
    metric_cards = [
        ("41 / 41", "自动化测试通过", "壳层 12 · 图标 3 · 拓扑 14 · 离线工作区 12", BLUE, PALE_BLUE),
        ("12 / 12", "A08_T01 回归断言", "六节点副本编辑 → 保存 → 重载 → 模板不动", AMBER, PALE_AMBER),
        ("0", "隐藏的协议重算", "界面只展示事件/固定样例；未实现第二套算法", TEAL, PALE_TEAL),
    ]
    for i, (num, title, body, tone, pale) in enumerate(metric_cards):
        y = 1.78 + i * 1.43
        rect(s, 8.45, y, 4.33, 1.23, pale, None, True, 0.8)
        textbox(s, 8.66, y + 0.15, 1.33, 0.5, num, 22, tone, True)
        textbox(s, 10.03, y + 0.17, 2.55, 0.27, title, 10.8, NAVY, True)
        textbox(s, 10.03, y + 0.55, 2.55, 0.48, body, 8.6, MUTED, line_spacing=1.2)
    footer(s, 10)
    notes(s, "工程上没有为每个演示做孤立贴图，而是分成壳层、拓扑编辑、离线工作区、验证工具。离线工作区共用固定样例数据，所有产物可重复生成。")

    # ── 11 next step ───────────────────────────────────────────────────
    s = new_slide(prs)
    header(s, "10 / 边界与下一步", "不重写界面，只把样例数据源换成真实接口", "A 岗的下一阶段依赖队友契约与联调；以下能力本轮没有宣称完成。", TEAL)
    cols = [
        ("现在 · v0.4.0", "推荐现场演示路径", [
            "工作台 → 六节点示例\n改名 / 拖动 / 连线 / 保存重载",
            "协议推演 → 解封装 → 分片\nR1 / R2 转发前后对照",
            "报文与回放 → seq 05 查表\n看 5 条候选揭示 → 导出路径判定",
            "习题模式 → 先答 Q03 / Q04\n再看 ICMP / NAT 静态对照",
        ], TEAL, PALE_TEAL),
        ("之后 · 联调接入", "替换为真实数据与输入", [
            "D01 / D03：本地服务、HTTP 请求与握手",
            "D05 / D06：WebSocket\nrevision / seq、控制接口与断线补发",
            "B / C：真实路由、转发、ICMP、NAT 事件",
            "D07：真实题库、提交、判分与记录",
        ], BLUE, PALE_BLUE),
        ("验收底线", "仍然保持同一事实源", [
            "界面不自行计算 TTL、偏移、校验和或判分",
            "每个结论能回到 session / revision / seq",
            "样例导出显式标记，不混入真实成绩或抓包",
            "A08 T01 是本地回归；不代表后端协议正确性",
        ], AMBER, PALE_AMBER),
    ]
    for i, (eyebrow, title, lines, tone, pale) in enumerate(cols):
        x = 0.55 + i * 4.1
        rect(s, x, 1.75, 3.96, 4.45, WHITE, LINE, True, 0.8)
        rect(s, x, 1.75, 3.96, 0.075, tone)
        textbox(s, x + 0.23, 2.02, 3.45, 0.24, eyebrow, 9.1, tone, True)
        textbox(s, x + 0.23, 2.39, 3.45, 0.35, title, 15.0, NAVY, True)
        yy = 3.04
        for line in lines:
            rect(s, x + 0.26, yy + 0.09, 0.07, 0.07, tone, None, True)
            textbox(s, x + 0.46, yy, 3.17, 0.69, line, 10.0, INK, line_spacing=1.3)
            yy += 0.72
    rect(s, 0.55, 6.4, 12.23, 0.45, DEEP, None, True, 0.8)
    textbox(s, 0.8, 6.475, 11.8, 0.32, "交付定位：A 岗离线工作区已经可以直接展示；真实联调以队伍契约为准，不用演示样本冒充最终系统。", 10.2, WHITE, True, PP_ALIGN.CENTER, MSO_ANCHOR.MIDDLE)
    footer(s, 11)
    notes(s, "结尾强调边界。当前所有离线能力可独立演示，真实联调仍需要 D01/D03/D05/D06/D07 以及 B/C 的事件接口。收到真实数据后只需要替换数据源与状态处理。")

    prs.save(TARGET)
    print(f"Saved {TARGET} ({TARGET.stat().st_size:,} bytes, {len(prs.slides)} slides)")


if __name__ == "__main__":
    build()
