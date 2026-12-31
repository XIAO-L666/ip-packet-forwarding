"""A05 protocol visualization: offline encapsulation and fragmentation samples.

The page paints and explains fixed fixtures only.  It has no protocol engine,
does not calculate checksums, fragment offsets or reassembly state, and does
not emit simulation events.  Those values come from B/C through D06 later.
"""

from __future__ import annotations

from PySide6.QtCore import QPointF, QRectF, QSize, Qt, Signal
from PySide6.QtGui import QColor, QFont, QPainter, QPen
from PySide6.QtWidgets import (
    QButtonGroup,
    QFrame,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QSizePolicy,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

from . import sample_data as data
from .kit import (
    WorkspaceHeader,
    button,
    label,
    mono_font,
    pill,
    surface_card,
)


class PacketStack(QWidget):
    """Painted packet stack with clickable, fixed-layout field blocks."""

    fieldActivated = Signal(str)

    ROW_H = 48
    ROW_GAP = 20
    ROW_TOP = 8
    LEFT = 92
    RIGHT = 18
    _FALLBACK_WEIGHTS = {
        "application": (100,),
        "transport": (18, 82),
        "network": (15, 17, 68),
        "link": (11, 14, 15, 55, 5),
    }

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.setMinimumHeight(284)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self.setMouseTracking(True)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setAccessibleName("报文逐层封装样式图，点击彩色字段查看静态释义")
        self._direction = "encap"
        self._index = 0
        self._selected = "ip_header"
        self._hits: list[tuple[QRectF, str]] = []
        self._hovered = ""

    # ------------------------------------------------------------------ API
    def set_state(self, direction: str, index: int) -> None:
        self._direction = "decap" if direction == "decap" else "encap"
        self._index = max(0, min(3, index))
        self.update()

    def set_selected(self, field_key: str) -> None:
        self._selected = field_key
        self.update()

    def sizeHint(self) -> QSize:  # noqa: N802
        return QSize(660, 304)

    # ------------------------------------------------------------------ Qt
    def mouseMoveEvent(self, event) -> None:  # noqa: N802
        pos = event.position()
        hovered = next((key for rect, key in reversed(self._hits) if rect.contains(pos)), "")
        if hovered != self._hovered:
            self._hovered = hovered
            self.update()
        super().mouseMoveEvent(event)

    def leaveEvent(self, event) -> None:  # noqa: N802
        self._hovered = ""
        self.update()
        super().leaveEvent(event)

    def mousePressEvent(self, event) -> None:  # noqa: N802
        if event.button() == Qt.MouseButton.LeftButton:
            pos = event.position()
            for rect, key in reversed(self._hits):
                if rect.contains(pos):
                    self.set_selected(key)
                    self.fieldActivated.emit(key)
                    event.accept()
                    return
        super().mousePressEvent(event)

    # --------------------------------------------------------------- paint
    def paintEvent(self, event) -> None:  # noqa: N802
        del event
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        w, h = float(self.width()), float(self.height())
        self._hits = []
        # Quiet drawing sheet; no values are taken from outside the fixture.
        painter.setPen(QPen(QColor("#EEF3F8"), 1))
        for x in range(0, int(w), 28):
            painter.drawLine(x, 0, x, int(h))
        for y in range(0, int(h), 28):
            painter.drawLine(0, y, int(w), y)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor(255, 255, 255, 205))
        painter.drawRoundedRect(QRectF(0.5, 0.5, w - 1, h - 1), 12, 12)

        accent = "#D97706" if self._direction == "decap" else "#2563EB"
        active_tint = "#FFF8ED" if self._direction == "decap" else "#F1F6FF"
        row_h = float(self.ROW_H)
        gap = max(12.0, (h - 16.0 - 4 * row_h) / 3.0)
        ys = [self.ROW_TOP + i * (row_h + gap) for i in range(4)]

        # Small chevrons connect the layers; direction mirrors the operation.
        for i in range(3):
            xmid = 92 + (w - 92 - 18) * 0.50
            y1 = ys[i] + row_h + 2
            y2 = ys[i + 1] - 2
            if y2 <= y1:
                continue
            tone = QColor(accent if i + 1 == self._index or (self._direction == "decap" and i == self._index) else "#B8C8D8")
            tone.setAlpha(180)
            pen = QPen(tone, 1.6)
            pen.setCapStyle(Qt.PenCapStyle.RoundCap)
            painter.setPen(pen)
            if self._direction == "decap":
                painter.drawLine(QPointF(xmid, y2), QPointF(xmid, y1))
                painter.drawLine(QPointF(xmid, y1), QPointF(xmid - 4, y1 + 5))
                painter.drawLine(QPointF(xmid, y1), QPointF(xmid + 4, y1 + 5))
            else:
                painter.drawLine(QPointF(xmid, y1), QPointF(xmid, y2))
                painter.drawLine(QPointF(xmid, y2), QPointF(xmid - 4, y2 - 5))
                painter.drawLine(QPointF(xmid, y2), QPointF(xmid + 4, y2 - 5))

        for i, layer in enumerate(data.ENCAP_LAYERS):
            y = ys[i]
            if self._direction == "encap":
                visible = i <= self._index
            else:
                visible = i <= self._index
            active = i == self._index
            row_rect = QRectF(7, y, w - 14, row_h)

            if active:
                painter.setPen(QPen(QColor(accent), 1.4))
                painter.setBrush(QColor(active_tint))
                painter.drawRoundedRect(row_rect, 10, 10)
                glow = QColor(accent)
                glow.setAlpha(45)
                painter.setPen(QPen(glow, 1.0))
                painter.setBrush(Qt.BrushStyle.NoBrush)
                painter.drawRoundedRect(row_rect.adjusted(3, 3, -3, -3), 8, 8)
            # Layer names
            painter.setFont(_ui_font(13.2, True))
            painter.setPen(QColor("#142D45" if visible else "#A4B2C2"))
            painter.drawText(
                QRectF(20, y, 70, row_h),
                int(Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft),
                layer["layer"],
            )
            if visible:
                painter.setFont(_ui_font(9.2))
                painter.setPen(QColor("#7D90A5"))
                painter.drawText(
                    QRectF(20, y + row_h - 16, 70, 13),
                    int(Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft),
                    f"0{i + 1}",
                )

            inner_w = w - self.LEFT - self.RIGHT
            seg_gap = 4.0
            usable = inner_w - seg_gap * (len(layer["segments"]) - 1)
            segment_count = len(layer["segments"])
            if usable < 300:
                weights = self._FALLBACK_WEIGHTS[layer["key"]]
                widths = [usable * weight / sum(weights) for weight in weights]
            elif segment_count == 1:
                widths = [usable]
            elif layer["key"] == "transport":
                first = max(80.0, usable * 0.20)
                widths = [first, usable - first]
            elif layer["key"] == "network":
                first, second = max(80.0, usable * 0.19), max(90.0, usable * 0.22)
                widths = [first, second, usable - first - second]
            else:
                first = max(66.0, usable * 0.12)
                second = max(68.0, usable * 0.13)
                third = max(74.0, usable * 0.14)
                last = max(32.0, usable * 0.075)
                widths = [first, second, third, usable - first - second - third - last, last]
            link_labels = {
                "frame_header": "帧首部",
                "ip_header": "IP 首部",
                "transport_header": "传输首部",
                "payload": "数据载荷",
                "fcs": "FCS",
            }
            x = float(self.LEFT)
            for (key, text, bg, fg), seg_w in zip(layer["segments"], widths):
                display_text = link_labels[key] if layer["key"] == "link" else text
                seg_rect = QRectF(x, y + 4, seg_w, row_h - 8)
                color = QColor(bg)
                text_color = QColor(fg)
                if not visible:
                    color.setAlphaF(0.30)
                    text_color.setAlphaF(0.55)
                painter.setPen(Qt.PenStyle.NoPen)
                painter.setBrush(color)
                painter.drawRoundedRect(seg_rect, 8, 8)
                if visible and (key == self._selected or (self._hovered == key)):
                    painter.setBrush(Qt.BrushStyle.NoBrush)
                    painter.setPen(QPen(QColor("#0F2D46" if key != self._selected else accent), 2.0))
                    painter.drawRoundedRect(seg_rect.adjusted(1, 1, -1, -1), 7, 7)
                painter.setPen(text_color)
                if seg_w >= 28:
                    px = _fit_text_px(display_text, max(10.0, seg_w - 10.0), 11.8 if layer["key"] == "link" else 12.4)
                    painter.setFont(_ui_font(px, True))
                    painter.drawText(seg_rect, int(Qt.AlignmentFlag.AlignCenter), display_text)
                if visible:
                    self._hits.append((seg_rect, key))
                x += seg_w + seg_gap
        painter.end()


class FragmentDiagram(QWidget):
    """Painted overview of the fixed 4020 B → three-fragment sample."""

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.setMinimumHeight(106)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)

    def paintEvent(self, event) -> None:  # noqa: N802
        del event
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        w = float(self.width())
        left, right = 34.0, 34.0
        usable = w - left - right
        # Original datagram: presentational widths make the IPv4 header legible.
        header_w = 108.0
        original = QRectF(left, 9, usable, 27)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor("#DCE9FA"))
        p.drawRoundedRect(original, 8, 8)
        p.setBrush(QColor("#0D9488"))
        p.drawRoundedRect(QRectF(left, 9, header_w, 27), 8, 8)
        p.setPen(QColor("#FFFFFF"))
        p.setFont(_ui_font(11.0, True))
        p.drawText(QRectF(left, 9, header_w, 27), int(Qt.AlignmentFlag.AlignCenter), "IPv4 首部 20 B")
        p.setPen(QColor("#1E3A5F"))
        p.setFont(_ui_font(11.5, True))
        p.drawText(
            QRectF(left + header_w + 10, 9, usable - header_w - 20, 27),
            int(Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft),
            "原始载荷 4000 B   ·   数据报总长 4020 B",
        )

        # Three down arrows and a concise caption between the two rows.
        p.setFont(_ui_font(10.0, True))
        p.setPen(QColor("#7C8FA4"))
        p.drawText(
            QRectF(0, 39, w, 16),
            int(Qt.AlignmentFlag.AlignCenter),
            "按出接口 MTU = 1500 B 拆分 · 每片都有自己的 IPv4 首部",
        )
        p.setPen(QPen(QColor("#9FB1C4"), 1.5))
        for ratio in (0.23, 0.50, 0.77):
            x = left + usable * ratio
            p.drawLine(QPointF(x, 56), QPointF(x, 70))
            p.drawLine(QPointF(x, 70), QPointF(x - 4, 65))
            p.drawLine(QPointF(x, 70), QPointF(x + 4, 65))

        totals = (1500.0, 1500.0, 1060.0)
        colors = (("#2563EB", "#93C5FD", "#EFF6FF"), ("#059669", "#6EE7B7", "#ECFDF5"), ("#D97706", "#FDBE74", "#FFF7ED"))
        gap = 10.0
        width_sum = usable - gap * 2
        x = left
        for total, tone in zip(totals, colors):
            accent, border, fill = tone
            seg_w = width_sum * total / sum(totals)
            bar = QRectF(x, 78, seg_w, 23)
            p.setPen(QPen(QColor(border), 1.2))
            p.setBrush(QColor(fill))
            p.drawRoundedRect(bar, 7, 7)
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QColor(accent))
            p.drawRoundedRect(QRectF(x + 6, 84, 4, 11), 2, 2)
            p.setPen(QColor("#17324D"))
            p.setFont(_ui_font(11.0, True))
            p.drawText(bar.adjusted(16, 0, -6, 0), int(Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft), f"{int(total)} B")
            x += seg_w + gap
        p.end()


class FragmentCard(QFrame):
    clicked = Signal(int)

    def __init__(self, index: int, item: dict, parent=None) -> None:
        super().__init__(parent)
        self.index = index
        self.item = item
        self._selected = False
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setAccessibleName(f"{item['title']}，总长 {item['total']}，片偏移 {item['offset']}，MF={item['mf']}。点击查看样式说明。")
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        self.setMinimumHeight(128)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(15, 11, 15, 11)
        layout.setSpacing(5)
        top = QHBoxLayout()
        top.setContentsMargins(0, 0, 0, 0)
        self.title_label = label(item["title"], 14.2, item["accent"], QFont.Weight.Bold)
        top.addWidget(self.title_label)
        top.addStretch(1)
        self.total_label = label(f"总长 {item['total']}", 11.2, item["accent"], QFont.Weight.DemiBold)
        top.addWidget(self.total_label)
        layout.addLayout(top)
        self.payload_label = label(f"载荷 {item['payload']}", 19.0, "#17324D", QFont.Weight.Bold)
        layout.addWidget(self.payload_label)
        layout.addWidget(label(f"+ IP 首部 {item['header']}  =  {item['total']}", 11.2, "#657B90"))
        bottom = QHBoxLayout()
        bottom.setContentsMargins(0, 0, 0, 0)
        bottom.setSpacing(8)
        bottom.addWidget(pill(f"偏移 {item['offset']}", item["accent"], "#FFFFFF", border=item["border"], px=10.2, padding="3px 6px"))
        bottom.addWidget(pill(f"MF={item['mf']}", item["accent"], "#FFFFFF", border=item["border"], px=10.2, padding="3px 6px"))
        bottom.addStretch(1)
        layout.addLayout(bottom)
        self._apply_style()

    def set_selected(self, selected: bool) -> None:
        self._selected = selected
        self._apply_style()

    def _apply_style(self) -> None:
        item = self.item
        border = item["accent"] if self._selected else item["border"]
        width = 2 if self._selected else 1
        self.setStyleSheet(
            f"FragmentCard {{ background: {item['tint']}; border: {width}px solid {border};"
            " border-radius: 12px; }"
        )

    def click(self) -> None:
        self.clicked.emit(self.index)

    def mousePressEvent(self, event) -> None:  # noqa: N802
        if event.button() == Qt.MouseButton.LeftButton:
            self.click()
            event.accept()
            return
        super().mousePressEvent(event)


class ForwardingDiffView(QWidget):
    """A05 static before/after snapshot for one forwarding hop.

    Rows come straight from the fixed fixtures.  Clicking R1/R2 only switches
    the displayed teaching snapshot; it never runs TTL or checksum logic.
    """

    hopChanged = Signal(int)

    ACCENT = "#0D9488"
    TINT = "#E8F8F5"

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self._hop_index = 0
        self._build_ui()
        self._apply_hop()

    def _build_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 3, 0, 0)
        layout.setSpacing(6)
        top = QHBoxLayout()
        top.setSpacing(5)
        hint = label(
            "固定单跳样例 · 只高亮被改写的字段；不读取会话、不计算。",
            10.8,
            "#6A8096",
            wrap=True,
        )
        hint.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)
        top.addWidget(hint, 1)
        self.hop_buttons: list[QPushButton] = []
        for i, item in enumerate(data.FORWARD_HOPS):
            control = QPushButton(f"{item['device']} · {item['hop']}")
            control.setCheckable(True)
            control.setCursor(Qt.CursorShape.PointingHandCursor)
            control.setFont(_ui_font(10.8, True))
            control.setMinimumHeight(30)
            control.setAccessibleName(f"查看 {item['device']} {item['hop']}转发前后对照")
            control.clicked.connect(lambda checked=False, index=i: self.set_hop(index))
            self.hop_buttons.append(control)
            top.addWidget(control)
        layout.addLayout(top)
        self.route_label = label("", 11.4, "#0A6660", QFont.Weight.DemiBold)
        layout.addWidget(self.route_label)

        head = QWidget()
        head_row = QHBoxLayout(head)
        head_row.setContentsMargins(10, 0, 10, 0)
        head_row.setSpacing(6)
        field_head = label("字段", 10.2, "#7890A5", QFont.Weight.DemiBold)
        field_head.setFixedWidth(115)
        head_row.addWidget(field_head)
        before_head = label("改写前", 10.2, "#7890A5", QFont.Weight.DemiBold)
        before_head.setAlignment(Qt.AlignmentFlag.AlignCenter)
        head_row.addWidget(before_head, 1)
        arrow_head = label("→", 11.2, "#9AAEBF", QFont.Weight.Bold)
        arrow_head.setAlignment(Qt.AlignmentFlag.AlignCenter)
        arrow_head.setFixedWidth(24)
        head_row.addWidget(arrow_head)
        after_head = label("改写后", 10.2, "#7890A5", QFont.Weight.DemiBold)
        after_head.setAlignment(Qt.AlignmentFlag.AlignCenter)
        head_row.addWidget(after_head, 1)
        layout.addWidget(head)

        self.rows: list[QFrame] = []
        self._row_labels: list[tuple[QLabel, QLabel, QLabel, QLabel]] = []
        for _field in data.FORWARD_HOPS[0]["fields"]:
            row = QFrame()
            row.setObjectName("ForwardDiffRow")
            row.setFixedHeight(36)
            row_layout = QHBoxLayout(row)
            row_layout.setContentsMargins(10, 0, 10, 0)
            row_layout.setSpacing(6)
            name = label("", 10.6, "#526C83", QFont.Weight.DemiBold)
            name.setFixedWidth(115)
            row_layout.addWidget(name)
            before = label("", 10.2, "#6C8297")
            before.setAlignment(Qt.AlignmentFlag.AlignCenter)
            row_layout.addWidget(before, 1)
            arrow = label("→", 12.0, "#9AAEBF", QFont.Weight.Bold)
            arrow.setAlignment(Qt.AlignmentFlag.AlignCenter)
            arrow.setFixedWidth(24)
            row_layout.addWidget(arrow)
            after = label("", 10.2, "#36516A")
            after.setAlignment(Qt.AlignmentFlag.AlignCenter)
            row_layout.addWidget(after, 1)
            self._row_labels.append((name, before, arrow, after))
            self.rows.append(row)
            layout.addWidget(row)

        self.summary_label = label("", 10.8, "#0A6258", QFont.Weight.Medium, wrap=True)
        self.summary_label.setStyleSheet(
            "color:#0A6258; background:#E8F8F5; border:1px solid #C7EFE7;"
            " border-radius:8px; padding:7px 10px;"
        )
        layout.addSpacing(1)
        layout.addWidget(self.summary_label)
        layout.addStretch(1)

    @property
    def hop_index(self) -> int:
        return self._hop_index

    @property
    def current_hop(self) -> dict:
        return data.FORWARD_HOPS[self._hop_index]

    def set_hop(self, index: int, *, notify: bool = True) -> None:
        if not (0 <= index < len(data.FORWARD_HOPS)):
            return
        self._hop_index = index
        self._apply_hop()
        if notify:
            self.hopChanged.emit(index)

    def _apply_hop(self) -> None:
        hop = self.current_hop
        for i, control in enumerate(self.hop_buttons):
            control.blockSignals(True)
            control.setChecked(i == self._hop_index)
            control.blockSignals(False)
            control.setStyleSheet(
                f"""
                QPushButton {{
                    background:#FFFFFF; color:#446079; border:1px solid #D5DFEA;
                    border-radius:8px; padding:5px 9px; font-weight:600;
                }}
                QPushButton:hover {{ background:{self.TINT}; border-color:{self.ACCENT}; }}
                QPushButton:checked {{ background:{self.ACCENT}; color:#FFFFFF; border-color:{self.ACCENT}; }}
                """
            )
        self.route_label.setText(f"{hop['device']} · {hop['hop']}    {hop['route']}")
        for row, labels, field in zip(self.rows, self._row_labels, hop["fields"]):
            changed = bool(field["changed"])
            if changed:
                row.setStyleSheet(
                    "QFrame#ForwardDiffRow { background:#F0FBF7; border:1px solid #A7E8DC;"
                    " border-radius:8px; }"
                )
            else:
                row.setStyleSheet(
                    "QFrame#ForwardDiffRow { background:#F8FAFD; border:1px solid #E5ECF3;"
                    " border-radius:8px; }"
                )
            name, before, arrow, after = labels
            name.setText(("● " if changed else "○ ") + field["name"])
            name.setStyleSheet(
                f"color:{'#08796C' if changed else '#60788E'}; background:transparent; border:none;"
            )
            before.setText(field["before"])
            before.setStyleSheet("color:#657D92; background:transparent; border:none;")
            arrow.setStyleSheet(
                f"color:{self.ACCENT if changed else '#A0B3C4'}; background:transparent; border:none;"
            )
            after.setText(field["after"])
            after.setFont(_ui_font(10.2, changed))
            after.setStyleSheet(
                f"color:{'#075E55' if changed else '#456078'}; background:transparent; border:none;"
                f" font-weight:{700 if changed else 500};"
            )
        self.summary_label.setText(hop["summary"])
        self.summary_label.setAccessibleName(hop["summary"])


class ProtocolPage(QWidget):
    statusMessage = Signal(str)

    ACCENT = "#0D9488"
    TINT = "#E8F8F5"

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.setStyleSheet("ProtocolPage { background: #F3F6FB; }")
        self._field_key = "ip_header"
        self._fragment_index = 0
        self._direction = "encap"
        self._stack_step = 0
        self._view = "encap"
        self._build_ui()
        self._select_field("ip_header", emit=False)

    # ------------------------------------------------------------------ UI
    def _build_ui(self) -> None:
        root = QVBoxLayout(self)
        root.setContentsMargins(30, 22, 30, 18)
        root.setSpacing(14)
        self.header = WorkspaceHeader(
            "A05 / 协议可视化",
            "协议推演 · 封装、分片与重组",
            "点击彩色字段查看静态释义，用上一步 / 下一步观察首部如何逐层添加与剥离。",
            data.OFFLINE_LABEL,
            accent=self.ACCENT,
            tint=self.TINT,
        )
        root.addWidget(self.header)
        body = QHBoxLayout()
        body.setSpacing(14)
        body.addWidget(self._build_demo_card(), 1)
        self.inspector = FieldInspector()
        self.inspector.setFixedWidth(322)
        body.addWidget(self.inspector)
        root.addLayout(body, 1)

    def _build_demo_card(self) -> QFrame:
        card = surface_card()
        layout = QVBoxLayout(card)
        layout.setContentsMargins(20, 16, 20, 17)
        layout.setSpacing(9)
        top = QHBoxLayout()
        top.setSpacing(8)
        top.addWidget(label("报文变化演示", 16.2, "#162D45", QFont.Weight.Bold))
        top.addStretch(1)
        self.view_group = QButtonGroup(self)
        self.view_group.setExclusive(True)
        self._view_buttons: dict[str, QPushButton] = {}
        for key, text in (
            ("encap", "封装 / 解封装"),
            ("fragment", "IP 分片 / 重组"),
            ("forward", "转发前后对照"),
        ):
            tab = QPushButton(text)
            tab.setCheckable(True)
            tab.setCursor(Qt.CursorShape.PointingHandCursor)
            tab.setFont(_ui_font(12, True))
            tab.setMinimumHeight(32)
            tab.setStyleSheet(_segment_style(self.ACCENT, self.TINT))
            self.view_group.addButton(tab)
            self._view_buttons[key] = tab
            top.addWidget(tab)
            tab.clicked.connect(lambda checked=False, name=key: self.set_view(name))
        self._view_buttons["encap"].setChecked(True)
        layout.addLayout(top)
        self.stack_widget = QStackedWidget()
        self.stack_widget.setStyleSheet("QStackedWidget { background: transparent; border: none; }")
        self.stack_widget.addWidget(self._build_encap_view())
        self.stack_widget.addWidget(self._build_fragment_view())
        self.forwarding_view = ForwardingDiffView()
        self.forwarding_view.hopChanged.connect(self._on_forward_hop)
        self.stack_widget.addWidget(self.forwarding_view)
        layout.addWidget(self.stack_widget, 1)
        return card

    def _build_encap_view(self) -> QWidget:
        view = QWidget()
        layout = QVBoxLayout(view)
        layout.setContentsMargins(0, 2, 0, 0)
        layout.setSpacing(7)
        self.packet_stack = PacketStack()
        self.packet_stack.fieldActivated.connect(self._select_field)
        layout.addWidget(self.packet_stack, 1)
        caption = QFrame()
        caption.setObjectName("StepCaption")
        caption.setStyleSheet(
            "QFrame#StepCaption { background: #F1F7FD; border: 1px solid #DDEAF6; border-radius: 9px; }"
        )
        caption_layout = QHBoxLayout(caption)
        caption_layout.setContentsMargins(12, 8, 12, 8)
        self.encap_caption = label(data.ENCAP_STEPS[0], 12.2, "#35546E", QFont.Weight.Medium, wrap=True)
        caption_layout.addWidget(self.encap_caption, 1)
        layout.addWidget(caption)
        footer = QHBoxLayout()
        footer.setContentsMargins(0, 0, 0, 0)
        footer.setSpacing(8)
        self.prev_button = button("←  上一步", accent=self.ACCENT, tint=self.TINT)
        self.next_button = button("下一步  →", accent=self.ACCENT, tint=self.TINT, kind="primary")
        self.prev_button.clicked.connect(lambda: self._move_stack(-1))
        self.next_button.clicked.connect(lambda: self._move_stack(1))
        footer.addWidget(self.prev_button)
        footer.addWidget(self.next_button)
        footer.addSpacing(6)
        self.step_label = label("", 11.8, "#42627D", QFont.Weight.DemiBold)
        footer.addWidget(self.step_label)
        footer.addStretch(1)
        self.operation_label = label("当前方向：发送端逐层添加首部", 11.4, "#7B8FA3")
        footer.addWidget(self.operation_label)
        layout.addLayout(footer)
        self._sync_stack_controls()
        return view

    def _build_fragment_view(self) -> QWidget:
        view = QWidget()
        layout = QVBoxLayout(view)
        layout.setContentsMargins(0, 3, 0, 0)
        layout.setSpacing(8)
        formula_row = QHBoxLayout()
        formula_row.setSpacing(8)
        formula = label(data.FRAGMENT_INFO["formula"], 11.5, "#0A6660", QFont.Weight.DemiBold)
        formula.setFont(mono_font(11.5, True))
        formula.setStyleSheet("color: #0A6660; background: #E8F8F5; border: 1px solid #C7EFE7; border-radius: 8px; padding: 7px 11px;")
        formula_row.addWidget(formula)
        formula_row.addStretch(1)
        layout.addLayout(formula_row)
        self.fragment_diagram = FragmentDiagram()
        layout.addWidget(self.fragment_diagram)
        cards = QHBoxLayout()
        cards.setContentsMargins(0, 2, 0, 0)
        cards.setSpacing(10)
        self.fragment_cards: list[FragmentCard] = []
        for i, item in enumerate(data.FRAGMENTS):
            frag = FragmentCard(i, item)
            frag.clicked.connect(self._select_fragment)
            self.fragment_cards.append(frag)
            cards.addWidget(frag, 1)
        layout.addLayout(cards)
        note = QFrame()
        note.setObjectName("FragmentNote")
        note.setStyleSheet(
            "QFrame#FragmentNote { background: #FFF8EC; border: 1px solid #F8E5C1; border-radius: 9px; }"
        )
        note_layout = QHBoxLayout(note)
        note_layout.setContentsMargins(12, 8, 12, 8)
        note_layout.addWidget(label("重组提示", 11.3, "#9A5D08", QFont.Weight.Bold))
        note_layout.addSpacing(4)
        note_text = label("三个分片到达目的主机 PC2 后，按标识、片偏移、长度与 MF 位重组成原始载荷；不在中间路由器重组。", 11.4, "#765B37", wrap=True)
        note_text.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)
        note_layout.addWidget(note_text, 1)
        layout.addWidget(note)
        layout.addStretch(1)
        return view

    # ------------------------------------------------------------- actions
    def set_view(self, name: str) -> None:
        if name not in ("encap", "fragment", "forward"):
            return
        self._view = name
        for key, tab in self._view_buttons.items():
            tab.blockSignals(True)
            tab.setChecked(key == name)
            tab.blockSignals(False)
        self.stack_widget.setCurrentIndex(0 if name == "encap" else (1 if name == "fragment" else 2))
        if name == "forward":
            self.header.title_label.setText("转发前后对照 · 同一数据报的单跳快照")
            self.header.subtitle_label.setText("沿 R1 → R2 固定教学样例对照被改写的字段；只呈现前后关系，不执行计算与重封装。")
        else:
            self.header.title_label.setText("协议推演 · 封装、分片与重组")
            self.header.subtitle_label.setText("点击彩色字段查看静态释义，用上一步 / 下一步观察首部如何逐层添加与剥离。")
        if name == "encap":
            self.inspector.show_info(data.FIELD_INFO[self._field_key])
        elif name == "fragment":
            self._sync_fragment()
        else:
            self._sync_forward()
        self.statusMessage.emit(
            "●  协议页 · 样式视图已切换  ·  当前为离线样例，不连接引擎"
        )

    def set_direction(self, direction: str) -> None:
        if direction not in ("encap", "decap"):
            return
        self._direction = direction
        self._stack_step = 0 if direction == "encap" else 3
        self._sync_stack_controls()

    def _move_stack(self, delta: int) -> None:
        target = self._stack_step + (delta if self._direction == "encap" else -delta)
        if not (0 <= target <= 3):
            return
        self._stack_step = target
        self._sync_stack_controls()
        self.statusMessage.emit("●  协议页 · 已切换至静态步骤  ·  仅演示首部层次变化")

    def _sync_stack_controls(self) -> None:
        self.packet_stack.set_state(self._direction, self._stack_step)
        if self._direction == "encap":
            text = data.ENCAP_STEPS[self._stack_step]
            step_text = f"封装步骤 {self._stack_step + 1} / 4"
            op_text = "当前方向：发送端逐层添加首部"
            at_end = self._stack_step == 3
            at_start = self._stack_step == 0
        else:
            # Decapsulation starts from the complete frame at step 3.
            text = data.DECAP_STEPS[3 - self._stack_step]
            step_text = f"解封装步骤 {4 - self._stack_step} / 4"
            op_text = "当前方向：接收端逐层校验并剥离"
            at_end = self._stack_step == 0
            at_start = self._stack_step == 3
        self.encap_caption.setText(text)
        self.step_label.setText(step_text)
        self.operation_label.setText(op_text)
        self.prev_button.setEnabled(not at_start)
        self.next_button.setEnabled(not at_end)

    def _select_field(self, key: str, *, emit: bool = True) -> None:
        if key not in data.FIELD_INFO:
            return
        self._field_key = key
        self.packet_stack.set_selected(key)
        self.inspector.show_info(data.FIELD_INFO[key])
        if emit:
            self.statusMessage.emit(f"●  已聚焦字段：{data.FIELD_INFO[key]['title']}  ·  显示的是静态释义")

    def _select_fragment(self, index: int) -> None:
        self._fragment_index = index
        self._sync_fragment()
        self.statusMessage.emit(f"●  分片样式：{data.FRAGMENTS[index]['title']}  ·  数值为固定教学样例")

    def _sync_fragment(self) -> None:
        for i, card in enumerate(self.fragment_cards):
            card.set_selected(i == self._fragment_index)
        item = data.FRAGMENTS[self._fragment_index]
        self.inspector.show_info(
            {
                "title": f"{item['title']} · {item['payload']} 载荷",
                "meta": f"总长 {item['total']} · 片偏移 {item['offset']} · MF={item['mf']}",
                "accent": item["accent"],
                "tint": item["tint"],
                "glyph": f"F{self._fragment_index + 1}",
                "text": item["note"] + " " + data.FRAGMENT_INFO["text"],
                "facts": [
                    ("IP 首部", item["header"]),
                    ("片偏移（8 B 单位）", item["offset"]),
                    ("MF", item["mf"]),
                    ("重装位置", "目的主机 PC2"),
                ],
            }
        )

    def _on_forward_hop(self, index: int) -> None:
        self._sync_forward()
        hop = data.FORWARD_HOPS[index]
        self.statusMessage.emit(
            f"●  转发前后对照：{hop['device']} · {hop['hop']}  ·  TTL {hop['ttl_before']} → {hop['ttl_after']}，离线固定样例"
        )

    def set_forward_hop(self, index: int) -> None:
        """Switch the fixed R1/R2 snapshot (public helper for keyboard/tests)."""

        self.forwarding_view.set_hop(index)

    def _sync_forward(self) -> None:
        hop = self.forwarding_view.current_hop
        self.inspector.show_info(
            {
                "title": f"{hop['device']} · 转发前后对照",
                "meta": f"{hop['hop']} · 固定样例 · TTL {hop['ttl_before']} → {hop['ttl_after']}",
                "accent": self.ACCENT,
                "tint": self.TINT,
                "glyph": "Δ",
                "text": (
                    "同一 IPv4 数据报经过当前路由器的单跳静态快照。"
                    "绿色行是会被改写的字段，灰色行保持不变；"
                    "此页只呈现前后关系，不执行 TTL 递减、校验和计算或重封装。"
                ),
                "facts": [
                    ("路由视角", hop["route"]),
                    ("本跳改写", "帧首部 / TTL / 首部校验和"),
                    ("保持不变", "源 / 目的 IP、IP 载荷"),
                    ("数据来源", "固定教学样例（非引擎事件）"),
                ],
            }
        )

    def current_view(self) -> str:
        return self._view


class FieldInspector(QFrame):
    """Right-hand static glossary for the selected field / fragment."""

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.setObjectName("InspectorCard")
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        self.setStyleSheet(
            "QFrame#InspectorCard { background:#FFFFFF; border:1px solid #DFE7F0; border-radius:15px; }"
        )
        layout = QVBoxLayout(self)
        layout.setContentsMargins(21, 20, 21, 18)
        layout.setSpacing(0)
        head = QHBoxLayout()
        head.setSpacing(7)
        self.kicker = label("字段聚焦", 11.4, "#0D9488", QFont.Weight.Bold)
        head.addWidget(self.kicker)
        head.addStretch(1)
        self.tag = pill("静态释义", "#0D9488", "#E8F8F5", px=10.6, padding="4px 8px")
        head.addWidget(self.tag)
        layout.addLayout(head)
        layout.addSpacing(15)
        identity = QHBoxLayout()
        identity.setSpacing(11)
        self.glyph = label("I", 19, "#0D9488", QFont.Weight.Bold)
        self.glyph.setFixedSize(42, 42)
        self.glyph.setAlignment(Qt.AlignmentFlag.AlignCenter)
        identity.addWidget(self.glyph)
        title_col = QVBoxLayout()
        title_col.setSpacing(2)
        self.title_label = label("IPv4 首部", 19.5, "#142D45", QFont.Weight.Bold, wrap=True)
        self.meta_label = label("", 11.2, "#71869B", wrap=True)
        title_col.addWidget(self.title_label)
        title_col.addWidget(self.meta_label)
        identity.addLayout(title_col, 1)
        layout.addLayout(identity)
        layout.addSpacing(14)
        self.description_label = label("", 12.7, "#405970", wrap=True)
        self.description_label.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)
        layout.addWidget(self.description_label)
        layout.addSpacing(16)
        self.facts_heading = label("关键属性", 11.4, "#1A354E", QFont.Weight.Bold)
        layout.addWidget(self.facts_heading)
        layout.addSpacing(7)
        self._facts_layout = QVBoxLayout()
        self._facts_layout.setContentsMargins(0, 0, 0, 0)
        self._facts_layout.setSpacing(6)
        layout.addLayout(self._facts_layout)
        layout.addStretch(1)
        layout.addSpacing(12)
        self.tip = QFrame()
        self.tip.setObjectName("InspectorTip")
        tip_layout = QHBoxLayout(self.tip)
        tip_layout.setContentsMargins(11, 9, 11, 9)
        self._tip_text = label(
            "点击左侧色块或分片卡片查看静态释义；页面不计算校验和、偏移或重组状态。",
            10.8,
            "#526C83",
            wrap=True,
        )
        tip_layout.addWidget(self._tip_text)
        layout.addWidget(self.tip)

    def show_info(self, info: dict) -> None:
        accent, tint = info["accent"], info["tint"]
        self.title_label.setText(info["title"])
        self.meta_label.setText(info.get("meta", ""))
        self.description_label.setText(info["text"])
        self.glyph.setText(info.get("glyph", info["title"][:1]))
        self.glyph.setStyleSheet(
            f"color:{accent}; background:{tint}; border-radius:11px; font-weight:700;"
        )
        self.kicker.setStyleSheet(f"color:{accent}; background:transparent;")
        self.tag.setText("分片样式" if "fragmentation" == info.get("key", "") else "静态释义")
        self.tag.setStyleSheet(
            f"color:{accent}; background:{tint}; border:1px solid transparent;"
            " border-radius:9px; padding:4px 8px;"
        )
        self.glyph.setText("IP" if info["title"].startswith("IPv4") else info.get("glyph", info["title"][:1]))
        self.glyph.setFont(_ui_font(15 if len(self.glyph.text()) > 1 else 19, True))
        while self._facts_layout.count():
            item = self._facts_layout.takeAt(0)
            widget = item.widget()
            if widget is not None:
                widget.hide()
                widget.setParent(None)
                widget.deleteLater()
        for key, value in info.get("facts", []):
            row = QFrame()
            row.setObjectName("FactRow")
            row.setStyleSheet(f"QFrame#FactRow {{ background:{tint}; border-radius:8px; }}")
            row_layout = QHBoxLayout(row)
            row_layout.setContentsMargins(10, 7, 10, 7)
            row_layout.setSpacing(8)
            key_label = label(key, 11.1, "#5A7187")
            key_label.setMinimumWidth(118)
            value_label = label(str(value), 11.4, accent, QFont.Weight.DemiBold, wrap=True)
            row_layout.addWidget(key_label)
            row_layout.addWidget(value_label, 1)
            self._facts_layout.addWidget(row)
        self.tip.setStyleSheet(
            f"QFrame#InspectorTip {{ background:{tint}; border-radius:9px; }}"
        )


def _ui_font(px: float, bold: bool = False) -> QFont:
    font = QFont("Microsoft YaHei UI")
    font.setPixelSize(int(round(px)))
    # Keep fractional bold weights out of QPainter where integer weights matter.
    font.setWeight(QFont.Weight.Bold if bold else QFont.Weight.Normal)
    return font


def _segment_style(accent: str, tint: str) -> str:
    return f"""
        QPushButton {{
            border: 1px solid #DCE6F0; background: #F4F7FB; color: #536B82;
            border-radius: 8px; padding: 5px 11px;
        }}
        QPushButton:hover {{ border-color: {accent}; color: {accent}; }}
        QPushButton:checked {{
            border-color: {accent}; color: {accent}; background: {tint}; font-weight: 700;
        }}
    """


def _fit_text_px(text: str, available: float, preferred: float) -> float:
    """Approximate text width for the compact painted blocks; never clips labels."""

    def width(px: float) -> float:
        return sum(px if ord(ch) > 127 else px * (0.61 if ch != " " else 0.35) for ch in text)

    px = preferred
    while px > 9.0 and width(px) > available:
        px -= 0.25
    return px
