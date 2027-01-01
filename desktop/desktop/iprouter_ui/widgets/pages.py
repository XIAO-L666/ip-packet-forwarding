"""Content pages: the dashboard, the working topology editor and pending module entries."""

from __future__ import annotations

from PySide6.QtCore import QPointF, QRectF, Qt, Signal
from PySide6.QtGui import (
    QColor,
    QFont,
    QKeyEvent,
    QLinearGradient,
    QMouseEvent,
    QPainter,
    QPainterPath,
    QPen,
    QRadialGradient,
)
from PySide6.QtWidgets import (
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QScrollArea,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)

from ..content import MODULE_CARDS, NAV_ITEMS, PAGE_META
from ..icons import svg_pixmap
from ..theme import FONT_FAMILY
from ..topology.page import TopologyPage
from ..workspaces.exercise import ExercisePage
from ..workspaces.protocol import ProtocolPage
from ..workspaces.timeline import TimelinePage
from .common import apply_shadow, make_label


def _font(px: int, weight: QFont.Weight = QFont.Weight.Normal) -> QFont:
    font = QFont(FONT_FAMILY)
    font.setPixelSize(px)
    font.setWeight(weight)
    return font


class NetworkIllustration(QWidget):
    """Decorative four-node forwarding path; intentionally contains no live data."""

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.setFixedSize(336, 192)
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)

    def paintEvent(self, event) -> None:  # noqa: N802
        del event
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        w, h = float(self.width()), float(self.height())

        # Soft glass panel
        painter.setPen(QPen(QColor(170, 225, 255, 38), 1))
        painter.setBrush(QColor(255, 255, 255, 16))
        painter.drawRoundedRect(QRectF(0.5, 0.5, w - 1, h - 1), 22, 22)

        # Decorative guide lines behind the topology
        painter.setPen(QPen(QColor(166, 217, 255, 22), 1))
        for offset in range(0, 5):
            y = 36 + offset * 31
            painter.drawLine(QPointF(28, y), QPointF(w - 26, y))
        painter.setPen(QPen(QColor(166, 217, 255, 22), 1, Qt.PenStyle.DotLine))
        for x in range(48, int(w), 44):
            painter.drawLine(QPointF(x, 20), QPointF(x, h - 20))

        pc1 = QPointF(55, 126)
        r1 = QPointF(146, 72)
        r2 = QPointF(242, 72)
        pc2 = QPointF(280, 140)

        # Highlight halo behind the selected router
        halo = QRadialGradient(r1, 45)
        halo.setColorAt(0.0, QColor(96, 165, 250, 100))
        halo.setColorAt(0.65, QColor(59, 130, 246, 35))
        halo.setColorAt(1.0, QColor(59, 130, 246, 0))
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(halo)
        painter.drawEllipse(r1, 46, 46)

        # Forwarding path
        painter.setBrush(Qt.BrushStyle.NoBrush)
        pen = QPen(QColor(142, 205, 246, 170), 2.0)
        pen.setCapStyle(Qt.PenCapStyle.RoundCap)
        painter.setPen(pen)
        painter.drawLine(pc1, r1)
        painter.drawLine(r1, r2)
        curve = QPainterPath()
        curve.moveTo(r2)
        curve.cubicTo(QPointF(299, 88), QPointF(301, 110), pc2)
        painter.drawPath(curve)

        # Small packet in flight
        packet_pos = QPointF(99, 100)
        glow = QRadialGradient(packet_pos, 13)
        glow.setColorAt(0.0, QColor(253, 186, 116, 220))
        glow.setColorAt(0.45, QColor(251, 191, 36, 80))
        glow.setColorAt(1.0, QColor(251, 191, 36, 0))
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(glow)
        painter.drawEllipse(packet_pos, 13, 13)
        painter.setBrush(QColor("#FDE68A"))
        painter.drawEllipse(packet_pos, 4.0, 4.0)

        def node(point: QPointF, radius: float, color: str, edge: str, label: str, glow=False) -> None:
            if glow:
                painter.setPen(Qt.PenStyle.NoPen)
                painter.setBrush(QColor(255, 255, 255, 30))
                painter.drawEllipse(point, radius + 7, radius + 7)
                painter.setBrush(QColor(255, 255, 255, 14))
                painter.drawEllipse(point, radius + 14, radius + 14)
            gradient = QLinearGradient(point.x() - radius, point.y() - radius, point.x() + radius, point.y() + radius)
            gradient.setColorAt(0.0, QColor(color).lighter(118))
            gradient.setColorAt(1.0, QColor(color).darker(108))
            painter.setBrush(gradient)
            painter.setPen(QPen(QColor(edge), 1.3))
            painter.drawEllipse(point, radius, radius)
            painter.setPen(QColor("#FFFFFF"))
            painter.setFont(_font(10 if len(label) > 2 else 11, QFont.Weight.Bold))
            painter.drawText(
                QRectF(point.x() - radius, point.y() - radius, radius * 2, radius * 2),
                int(Qt.AlignmentFlag.AlignCenter),
                label,
            )

        node(pc1, 20, "#0FA99A", "#A4F1E8", "PC1")
        node(r1, 24, "#2563EB", "#A8C8FF", "R1", glow=True)
        node(r2, 24, "#1D4ED8", "#96BDFB", "R2")
        node(pc2, 20, "#0D9488", "#99E9DB", "PC2")

        # Captions under the end hosts
        painter.setPen(QColor("#AFCCE2"))
        painter.setFont(_font(9))
        painter.drawText(QRectF(31, 149, 48, 16), int(Qt.AlignmentFlag.AlignCenter), "发送主机")
        painter.drawText(QRectF(255, 163, 52, 16), int(Qt.AlignmentFlag.AlignCenter), "接收主机")

        # A hint chip that makes clear this is the object of study, not a data result.
        chip = QRectF(18, 16, 146, 24)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor(231, 250, 255, 22))
        painter.drawRoundedRect(chip, 8, 8)
        painter.setPen(QColor("#A8D6E8"))
        painter.setFont(_font(9.5, QFont.Weight.Medium))
        painter.drawText(chip.adjusted(8, 0, 0, 0), int(Qt.AlignmentFlag.AlignVCenter), "演示对象 · 一条转发路径")
        painter.end()


class GradientHero(QFrame):
    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.setObjectName("Hero")
        self.setFixedHeight(254)
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        self.setStyleSheet("QFrame#Hero { border-radius: 16px; background: transparent; }")

    def paintEvent(self, event) -> None:  # noqa: N802
        del event
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        rect = QRectF(0, 0, self.width(), self.height())
        path = QPainterPath()
        path.addRoundedRect(rect, 17, 17)
        painter.setClipPath(path)
        gradient = QLinearGradient(rect.topLeft(), rect.bottomRight())
        gradient.setColorAt(0.0, QColor("#0B1F34"))
        gradient.setColorAt(0.55, QColor("#102C47"))
        gradient.setColorAt(1.0, QColor("#164262"))
        painter.fillRect(rect, gradient)

        # Soft cool glows at the edges add depth without noisy decoration.
        glow = QRadialGradient(QPointF(self.width() - 120, 22), 310)
        glow.setColorAt(0.0, QColor(45, 212, 191, 62))
        glow.setColorAt(0.55, QColor(37, 99, 235, 20))
        glow.setColorAt(1.0, QColor(13, 148, 136, 0))
        painter.fillRect(rect, glow)
        warm = QRadialGradient(QPointF(self.width() - 20, self.height()), 230)
        warm.setColorAt(0.0, QColor(20, 184, 166, 38))
        warm.setColorAt(1.0, QColor(20, 184, 166, 0))
        painter.fillRect(rect, warm)

        # Fine grid, clipped to the corner for a technical-paper texture.
        painter.setPen(QPen(QColor(255, 255, 255, 10), 1))
        for x in range(int(self.width()) - 390, int(self.width()), 26):
            painter.drawLine(QPointF(x, 0), QPointF(x, self.height()))
        for y in range(0, int(self.height()), 26):
            painter.drawLine(QPointF(self.width() - 390, y), QPointF(self.width(), y))
        painter.end()


class ModuleCard(QFrame):
    activated = Signal(str)

    def __init__(self, data: dict, parent=None) -> None:
        super().__init__(parent)
        self._key = data["key"]
        self._accent = data["accent"]
        self.setObjectName("ModuleCard")
        self.setAttribute(Qt.WidgetAttribute.WA_Hover, True)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setAccessibleName(f"打开{data['title']}")
        self.setMinimumHeight(159)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self.setStyleSheet(
            f"""
            QFrame#ModuleCard {{
                background: #FFFFFF; border: 1px solid #DFE7F0; border-radius: 15px;
            }}
            QFrame#ModuleCard:hover {{
                border: 1px solid {data['accent']}; background: #FEFFFF;
            }}
            QFrame#ModuleCard:focus {{
                border: 2px solid {data['accent']};
            }}
            """
        )
        layout = QVBoxLayout(self)
        layout.setContentsMargins(18, 16, 16, 14)
        layout.setSpacing(0)
        top = QHBoxLayout()
        top.setSpacing(11)
        tile = QFrame()
        tile.setFixedSize(38, 38)
        tile.setStyleSheet(f"background: {data['tint']}; border-radius: 10px;")
        tile_layout = QVBoxLayout(tile)
        tile_layout.setContentsMargins(0, 0, 0, 0)
        icon = QLabel()
        icon.setPixmap(svg_pixmap(data["icon"], data["accent"], 20, 1.8))
        icon.setAlignment(Qt.AlignmentFlag.AlignCenter)
        icon.setStyleSheet("background: transparent;")
        tile_layout.addWidget(icon)
        top.addWidget(tile)
        title = make_label(data["title"], 17, "#152C43", QFont.Weight.Bold)
        top.addWidget(title)
        top.addStretch(1)
        small_arrow = QLabel()
        small_arrow.setPixmap(svg_pixmap("arrow_right", "#A5B5C6", 16, 1.8))
        small_arrow.setStyleSheet("background: transparent;")
        top.addWidget(small_arrow, 0, Qt.AlignmentFlag.AlignTop)
        layout.addLayout(top)
        layout.addSpacing(10)
        desc = make_label(data["desc"], 12.2, "#6A7F94", wrap=True)
        desc.setMinimumHeight(37)
        layout.addWidget(desc)
        layout.addStretch(1)
        footer = QHBoxLayout()
        footer.setContentsMargins(0, 3, 0, 0)
        footer.setSpacing(5)
        footer.addWidget(make_label("打开模块", 11.8, self._accent, QFont.Weight.DemiBold))
        arrow = QLabel()
        arrow.setPixmap(svg_pixmap("arrow_right", self._accent, 13, 2.0))
        arrow.setStyleSheet("background: transparent;")
        footer.addWidget(arrow)
        footer.addStretch(1)
        layout.addLayout(footer)
        self._card_layout = layout
        self._top_layout = top
        self._tile = tile
        self._title = title
        self._desc = desc
        self._small_arrow = small_arrow
        self._compact: bool | None = None

    def resizeEvent(self, event) -> None:  # noqa: N802
        super().resizeEvent(event)
        compact = self.width() < 184
        if compact == self._compact:
            return
        self._compact = compact
        if compact:
            self._card_layout.setContentsMargins(14, 14, 10, 12)
            self._top_layout.setSpacing(7)
            self._tile.setFixedSize(34, 34)
            self._title.setFont(_font(16, QFont.Weight.Bold))
            self._desc.setFont(_font(11.6))
            self._small_arrow.setVisible(False)
        else:
            self._card_layout.setContentsMargins(18, 16, 16, 14)
            self._top_layout.setSpacing(11)
            self._tile.setFixedSize(38, 38)
            self._title.setFont(_font(17, QFont.Weight.Bold))
            self._desc.setFont(_font(12.2))
            self._small_arrow.setVisible(True)

    def mouseReleaseEvent(self, event: QMouseEvent) -> None:  # noqa: N802
        if event.button() == Qt.MouseButton.LeftButton and self.rect().contains(event.position().toPoint()):
            self.activated.emit(self._key)
        super().mouseReleaseEvent(event)

    def keyPressEvent(self, event: QKeyEvent) -> None:  # noqa: N802
        if event.key() in (Qt.Key.Key_Return, Qt.Key.Key_Enter, Qt.Key.Key_Space):
            self.activated.emit(self._key)
            event.accept()
            return
        super().keyPressEvent(event)


class HomePage(QWidget):
    newTopologyRequested = Signal()
    openCaseRequested = Signal()
    moduleRequested = Signal(str)

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(30, 24, 30, 24)
        layout.setSpacing(0)

        hero = GradientHero()
        apply_shadow(hero, blur=30, y_offset=8, alpha=22)
        hero_body = QHBoxLayout(hero)
        hero_body.setContentsMargins(29, 22, 22, 22)
        hero_body.setSpacing(12)

        copy = QVBoxLayout()
        copy.setContentsMargins(0, 2, 0, 3)
        copy.setSpacing(0)
        copy.addWidget(make_label("IP ROUTING  ·  INTERACTIVE LAB", 10.5, "#71E6D5", QFont.Weight.Bold))
        copy.addSpacing(8)
        title = make_label("把转发过程\n变成看得见的证据。", 33, "#FFFFFF", QFont.Weight.Bold, wrap=True)
        title.setStyleSheet("color: #FFFFFF; background: transparent;")
        copy.addWidget(title)
        copy.addSpacing(8)
        subtitle = make_label(
            "从可编辑拓扑出发，逐层观察报文变化，回放每一次判定。",
            13.2,
            "#C6DAEE",
            wrap=True,
        )
        copy.addWidget(subtitle)
        copy.addStretch(1)

        buttons = QHBoxLayout()
        buttons.setContentsMargins(0, 0, 0, 0)
        buttons.setSpacing(10)
        primary = QPushButton("＋  新建拓扑")
        primary.setObjectName("HeroPrimary")
        primary.setCursor(Qt.CursorShape.PointingHandCursor)
        primary.setToolTip("创建一个空白拓扑，并进入拓扑编辑工作区")
        primary.setFixedHeight(35)
        primary.setStyleSheet(
            """
            QPushButton#HeroPrimary {
                background: #FFFFFF; color: #123653; border: none; border-radius: 9px;
                padding: 0 18px; font-weight: 700; font-size: 12.5px;
            }
            QPushButton#HeroPrimary:hover { background: #E9F7FF; }
            QPushButton#HeroPrimary:pressed { background: #D7EFFC; }
            """
        )
        primary.clicked.connect(self.newTopologyRequested.emit)
        buttons.addWidget(primary)

        secondary = QPushButton("打开 JSON")
        secondary.setCursor(Qt.CursorShape.PointingHandCursor)
        secondary.setToolTip("打开本地拓扑 JSON 文件")
        secondary.setFixedHeight(35)
        secondary.setStyleSheet(
            """
            QPushButton {
                background: rgba(255,255,255,0.08); color: #EDF7FF;
                border: 1px solid rgba(190,225,250,0.38); border-radius: 9px;
                padding: 0 17px; font-weight: 600; font-size: 12.5px;
            }
            QPushButton:hover { background: rgba(255,255,255,0.16); border-color: rgba(210,236,255,0.68); }
            QPushButton:pressed { background: rgba(255,255,255,0.22); }
            """
        )
        secondary.clicked.connect(self.openCaseRequested.emit)
        buttons.addWidget(secondary)

        facts = QHBoxLayout()
        facts.setContentsMargins(0, 0, 0, 0)
        facts.setSpacing(17)
        for value, caption in (("10 项", "A 岗主责任务"), ("4 个", "核心功能模块"), ("3 周", "稳交 P0 基线")):
            fact = QHBoxLayout()
            fact.setContentsMargins(0, 0, 0, 0)
            fact.setSpacing(4)
            fact.addWidget(make_label(value, 15, "#F6FCFF", QFont.Weight.Bold))
            fact.addWidget(make_label(caption, 10.8, "#9DBFD9"))
            facts.addLayout(fact)
        buttons.addStretch(1)
        copy.addLayout(buttons)
        copy.addSpacing(9)
        copy.addLayout(facts)
        hero_body.addLayout(copy, 1)
        self.illustration = NetworkIllustration()
        hero_body.addWidget(self.illustration, 0, Qt.AlignmentFlag.AlignVCenter)
        layout.addWidget(hero)
        # Extra vertical space is shared: a little above the module row,
        # more below it, so the dashboard stays balanced on taller windows.
        layout.addSpacing(12)
        layout.addStretch(1)
        layout.addSpacing(7)

        heading = QHBoxLayout()
        heading.setContentsMargins(2, 0, 2, 0)
        heading.addWidget(make_label("功能入口", 20, "#142C44", QFont.Weight.Bold))
        heading.addSpacing(10)
        heading.addWidget(make_label("从一个模块开始，逐步完成一次完整的转发推演", 12, "#8395A9"))
        heading.addStretch(1)
        heading.addWidget(make_label("A02 / A03 可用 · A05–A07 离线样式", 11.5, "#70879D", QFont.Weight.Medium))
        layout.addLayout(heading)
        layout.addSpacing(11)

        grid = QGridLayout()
        grid.setContentsMargins(0, 0, 0, 0)
        grid.setHorizontalSpacing(13)
        grid.setVerticalSpacing(13)
        for index, data in enumerate(MODULE_CARDS):
            card = ModuleCard(data)
            card.activated.connect(self.moduleRequested.emit)
            grid.addWidget(card, index // 4, index % 4)
        for col in range(4):
            grid.setColumnStretch(col, 1)
        layout.addLayout(grid)
        layout.addStretch(2)
        layout.addSpacing(14)

        baseline = QFrame()
        baseline.setObjectName("BaselineNote")
        baseline.setStyleSheet(
            "QFrame#BaselineNote { background: #ECF6FB; border: 1px solid #D9EAF4; border-radius: 11px; }"
        )
        baseline_layout = QHBoxLayout(baseline)
        baseline_layout.setContentsMargins(13, 10, 13, 10)
        baseline_layout.setSpacing(9)
        info = QLabel()
        info.setPixmap(svg_pixmap("info", "#2C7E9A", 17, 1.8))
        info.setStyleSheet("background: transparent;")
        baseline_layout.addWidget(info)
        baseline_layout.addWidget(
            make_label(
                "当前版本：拓扑编辑已可用；协议推演、报文回放与习题模式为离线样式样例，不连接后端，也不产生真实判定或成绩。",
                11.8,
                "#406982",
            ),
            1,
        )
        layout.addWidget(baseline)

    def resizeEvent(self, event) -> None:  # noqa: N802
        super().resizeEvent(event)
        self.illustration.setVisible(self.width() >= 800)


class PlaceholderPage(QWidget):
    newTopologyRequested = Signal()

    def __init__(self, key: str, parent=None) -> None:
        super().__init__(parent)
        self.key = key
        meta = PAGE_META[key]
        nav = next((item for item in NAV_ITEMS if item["key"] == key), NAV_ITEMS[0])
        accent, tint = nav["accent"], nav["tint"]
        layout = QVBoxLayout(self)
        layout.setContentsMargins(32, 26, 32, 27)
        layout.setSpacing(0)

        top = QHBoxLayout()
        top.setContentsMargins(2, 0, 0, 0)
        top.setSpacing(12)
        title_col = QVBoxLayout()
        title_col.setSpacing(0)
        eyebrow_row = QHBoxLayout()
        eyebrow_row.setSpacing(7)
        bar = QFrame()
        bar.setFixedSize(4, 13)
        bar.setStyleSheet(f"background: {accent}; border-radius: 2px;")
        eyebrow_row.addWidget(bar)
        eyebrow_row.addWidget(make_label(meta["eyebrow"], 10.5, accent, QFont.Weight.Bold))
        eyebrow_row.addStretch(1)
        title_col.addLayout(eyebrow_row)
        title_col.addSpacing(7)
        title_col.addWidget(make_label(meta["title"], 30, "#11283E", QFont.Weight.Bold))
        title_col.addSpacing(5)
        title_col.addWidget(make_label(meta["subtitle"], 13.2, "#6A8096"))
        top.addLayout(title_col)
        top.addStretch(1)
        badge = QLabel("●  模块占位 · 待接入")
        badge.setFont(_font(12, QFont.Weight.DemiBold))
        badge.setStyleSheet(
            f"color: {accent}; background: {tint}; border: 1px solid #DCE7F0;"
            " border-radius: 10px; padding: 7px 12px;"
        )
        top.addWidget(badge, 0, Qt.AlignmentFlag.AlignTop)
        layout.addLayout(top)
        layout.addSpacing(21)

        card = QFrame()
        card.setObjectName("PlaceholderCard")
        card.setStyleSheet(
            "QFrame#PlaceholderCard { background: #FFFFFF; border: 1px solid #DFE7F0; border-radius: 17px; }"
        )
        apply_shadow(card, blur=28, y_offset=7, alpha=18)
        card_layout = QVBoxLayout(card)
        card_layout.setContentsMargins(32, 30, 32, 29)
        card_layout.setSpacing(0)
        card_layout.addStretch(1)

        tile = QFrame()
        tile.setFixedSize(68, 68)
        tile.setStyleSheet(f"background: {tint}; border-radius: 19px;")
        tile_layout = QVBoxLayout(tile)
        tile_layout.setContentsMargins(0, 0, 0, 0)
        icon = QLabel()
        icon.setPixmap(svg_pixmap(nav["icon"], accent, 31, 1.75))
        icon.setAlignment(Qt.AlignmentFlag.AlignCenter)
        icon.setStyleSheet("background: transparent;")
        tile_layout.addWidget(icon)
        card_layout.addWidget(tile, 0, Qt.AlignmentFlag.AlignHCenter)
        card_layout.addSpacing(17)
        caption = make_label("THIS WORKSPACE IS A PLACEHOLDER", 10, accent, QFont.Weight.Bold)
        caption.setAlignment(Qt.AlignmentFlag.AlignCenter)
        card_layout.addWidget(caption)
        card_layout.addSpacing(7)
        card_title = make_label(meta["placeholder_title"], 24, "#152D44", QFont.Weight.Bold, wrap=True)
        card_title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        card_layout.addWidget(card_title)
        card_layout.addSpacing(10)
        card_text = make_label(meta["placeholder_text"], 13.5, "#6D8297", wrap=True)
        card_text.setAlignment(Qt.AlignmentFlag.AlignCenter)
        card_text.setFixedWidth(560)
        card_text.setMinimumHeight(56)
        card_text.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Minimum)
        card_layout.addWidget(card_text, 0, Qt.AlignmentFlag.AlignHCenter)
        card_layout.addSpacing(19)

        tags_row = QHBoxLayout()
        tags_row.setSpacing(8)
        tags_row.addStretch(1)
        for tag in meta.get("tags", []):
            pill = QLabel(tag)
            pill.setFont(_font(11.5, QFont.Weight.Medium))
            pill.setStyleSheet(
                f"color: {accent}; background: {tint}; border-radius: 8px; padding: 5px 12px;"
            )
            tags_row.addWidget(pill)
        tags_row.addStretch(1)
        card_layout.addLayout(tags_row)
        card_layout.addStretch(1)

        hint = QHBoxLayout()
        hint.setSpacing(7)
        small_info = QLabel()
        small_info.setPixmap(svg_pixmap("info", "#8CA0B4", 14, 1.8))
        small_info.setStyleSheet("background: transparent;")
        hint.addWidget(small_info)
        hint.addWidget(make_label("仅搭建页面容器与导航入口，后续按接口契约接入真实组件。", 11.5, "#8A9CAE"))
        hint.addStretch(1)
        card_layout.addLayout(hint)
        layout.addWidget(card, 1)
        layout.addSpacing(13)

        boundary = QFrame()
        boundary.setObjectName("BoundaryNote")
        boundary.setStyleSheet(
            f"QFrame#BoundaryNote {{ background: {tint}; border: 1px solid #DCE7F0; border-radius: 11px; }}"
        )
        boundary_layout = QHBoxLayout(boundary)
        boundary_layout.setContentsMargins(13, 10, 13, 10)
        boundary_layout.setSpacing(9)
        spark = QLabel()
        spark.setPixmap(svg_pixmap("spark", accent, 16, 1.8))
        spark.setStyleSheet("background: transparent;")
        boundary_layout.addWidget(spark)
        boundary_layout.addWidget(
            make_label(
                "接入边界：本页不放大规模结果与协议结论；所有后续数值、事件与判分都只来源于后端引擎返回。",
                11.8,
                "#4D657C",
            ),
            1,
        )
        layout.addWidget(boundary)


class ContentArea(QScrollArea):
    """Scroll host for pages, with a quiet background and no horizontal scrolling."""

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.setWidgetResizable(True)
        self.setFrameShape(QFrame.Shape.NoFrame)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.setStyleSheet("QScrollArea { background: #F3F6FB; border: none; }")
        self._stack = QWidget()
        self._stack.setStyleSheet("background: #F3F6FB;")
        self._stack.setMinimumWidth(700)
        self.setWidget(self._stack)
        self._pages: dict[str, QWidget] = {}
        self._layout = QVBoxLayout(self._stack)
        self._layout.setContentsMargins(0, 0, 0, 0)
        self._layout.setSpacing(0)
        self.home = HomePage()
        self._pages["home"] = self.home
        self._layout.addWidget(self.home)
        self.topology = TopologyPage()
        self._pages["topology"] = self.topology
        self._layout.addWidget(self.topology)
        self.protocol = ProtocolPage()
        self.timeline = TimelinePage()
        self.exercise = ExercisePage()
        for key, page in (
            ("protocol", self.protocol),
            ("timeline", self.timeline),
            ("exercise", self.exercise),
        ):
            self._pages[key] = page
            self._layout.addWidget(page)
        self.settings = PlaceholderPage("settings")
        self._pages["settings"] = self.settings
        self._layout.addWidget(self.settings)
        self.set_current("home")

    def set_current(self, key: str) -> None:
        for name, page in self._pages.items():
            page.setVisible(name == key)
        self.verticalScrollBar().setValue(0)

    def current_page(self) -> QWidget:
        return next(page for page in self._pages.values() if page.isVisible())
