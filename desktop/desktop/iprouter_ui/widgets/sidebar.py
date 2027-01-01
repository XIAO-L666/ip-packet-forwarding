"""Dark navigation rail for the application shell."""

from __future__ import annotations

from PySide6.QtCore import QSize, Qt, Signal
from PySide6.QtGui import QColor, QFont, QLinearGradient, QPainter, QPen
from PySide6.QtWidgets import (
    QAbstractButton,
    QButtonGroup,
    QFrame,
    QHBoxLayout,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)

from ..content import NAV_ITEMS
from ..icons import svg_pixmap
from ..theme import FONT_FAMILY, TEAL_BRIGHT
from .common import HLine, LogoMark, make_label


class NavButton(QAbstractButton):
    """Custom-painted nav item: an icon, label and a restrained checked state."""

    def __init__(self, key: str, label: str, icon_name: str, parent=None) -> None:
        super().__init__(parent)
        self.key = key
        self._label = label
        self._icon_name = icon_name
        self.setCheckable(True)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.setAccessibleName(label)
        self.setToolTip(f"进入{label}")
        self.setMinimumHeight(44)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)

    def sizeHint(self) -> QSize:  # noqa: N802
        return QSize(206, 46)

    def enterEvent(self, event) -> None:  # noqa: N802
        self.update()
        super().enterEvent(event)

    def leaveEvent(self, event) -> None:  # noqa: N802
        self.update()
        super().leaveEvent(event)

    def paintEvent(self, event) -> None:  # noqa: N802
        del event
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        rect = self.rect().adjusted(0, 0, -1, -1)
        checked = self.isChecked()
        hovered = self.underMouse()

        if checked:
            gradient = QLinearGradient(0, 0, rect.width(), rect.height())
            gradient.setColorAt(0.0, QColor("#1A4564"))
            gradient.setColorAt(1.0, QColor("#173B57"))
            painter.setBrush(gradient)
            painter.setPen(QPen(QColor("#2A5878"), 1))
            painter.drawRoundedRect(rect, 10, 10)
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(QColor(TEAL_BRIGHT))
            painter.drawRoundedRect(0, 11, 3, rect.height() - 22, 1.5, 1.5)
        elif hovered:
            painter.setBrush(QColor("#16364F"))
            painter.setPen(Qt.PenStyle.NoPen)
            painter.drawRoundedRect(rect, 10, 10)

        if self.hasFocus():
            painter.setBrush(Qt.BrushStyle.NoBrush)
            painter.setPen(QPen(QColor(94, 234, 212, 120), 1, Qt.PenStyle.DashLine))
            painter.drawRoundedRect(rect.adjusted(1, 1, -1, -1), 9, 9)

        icon_color = "#6EE7D8" if checked else ("#E2EEF9" if hovered else "#9FB4C9")
        pixmap = svg_pixmap(self._icon_name, icon_color, 20, 1.8)
        painter.drawPixmap(
            16,
            (rect.height() - 20) // 2,
            20,
            20,
            pixmap,
        )

        font = QFont(FONT_FAMILY)
        font.setPixelSize(14)
        font.setWeight(QFont.Weight.DemiBold if checked else QFont.Weight.Medium)
        painter.setFont(font)
        painter.setPen(QColor("#FFFFFF" if checked else ("#E2EEF9" if hovered else "#A9BCD0")))
        painter.drawText(
            rect.adjusted(50, 0, -12, 0),
            int(Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft),
            self._label,
        )
        painter.end()


class NavigationSidebar(QFrame):
    navigateRequested = Signal(str)

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.setObjectName("Sidebar")
        self.setFixedWidth(236)
        self.setStyleSheet(
            """
            QFrame#Sidebar {
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                            stop:0 #0B1F33, stop:0.55 #0D2339, stop:1 #102B45);
                border-right: 1px solid #1B3853;
            }
            """
        )
        self._buttons: dict[str, NavButton] = {}
        self._group = QButtonGroup(self)
        self._group.setExclusive(True)
        self._build()

    def _build(self) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(14, 20, 14, 14)
        layout.setSpacing(0)

        # Brand block
        brand = QWidget()
        brand_layout = QHBoxLayout(brand)
        brand_layout.setContentsMargins(5, 0, 0, 0)
        brand_layout.setSpacing(11)
        brand_layout.addWidget(LogoMark(42), 0, Qt.AlignmentFlag.AlignVCenter)
        brand_text = QVBoxLayout()
        brand_text.setContentsMargins(0, 0, 0, 0)
        brand_text.setSpacing(2)
        title = make_label("IP 转发演示平台", 17, "#FFFFFF", QFont.Weight.Bold)
        subtitle = make_label("NETWORK LAYER · 教学辅助", 9.5, "#7F9AB4", QFont.Weight.Medium)
        brand_text.addWidget(title)
        brand_text.addWidget(subtitle)
        brand_layout.addLayout(brand_text, 1)
        layout.addWidget(brand)
        layout.addSpacing(19)

        divider = HLine("#203B54")
        layout.addWidget(divider)
        layout.addSpacing(15)

        previous_group = None
        for item in NAV_ITEMS:
            if item["group"] != previous_group:
                if previous_group is not None:
                    layout.addSpacing(12)
                section = make_label(item["group"], 11, "#7692AC", QFont.Weight.Medium)
                section.setContentsMargins(12, 0, 0, 6)
                layout.addWidget(section)
                previous_group = item["group"]
            button = NavButton(item["key"], item["label"], item["icon"])
            button.clicked.connect(lambda checked=False, key=item["key"]: self._on_clicked(key))
            self._group.addButton(button)
            self._buttons[item["key"]] = button
            layout.addWidget(button)
            layout.addSpacing(4)

        layout.addStretch(1)
        self._service_card = self._build_service_card()
        layout.addWidget(self._service_card)
        layout.addSpacing(11)
        version = make_label("v0.4.0  ·  离线工作区可用", 10.5, "#657F98")
        version.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(version)

    def _build_service_card(self) -> QFrame:
        card = QFrame()
        card.setObjectName("ServiceCard")
        card.setStyleSheet(
            """
            QFrame#ServiceCard {
                background: rgba(20, 51, 76, 190);
                border: 1px solid #254762;
                border-radius: 12px;
            }
            """
        )
        card.setToolTip("本地服务状态由 D01 健康检查提供；当前尚未接入。")
        layout = QVBoxLayout(card)
        layout.setContentsMargins(13, 11, 13, 11)
        layout.setSpacing(4)
        top = QHBoxLayout()
        top.setContentsMargins(0, 0, 0, 0)
        top.addWidget(make_label("本地服务", 12, "#B7C9DA", QFont.Weight.Medium))
        top.addStretch(1)
        state = make_label("●  未连接", 11.5, "#FBBF24", QFont.Weight.DemiBold)
        top.addWidget(state)
        layout.addLayout(top)
        endpoint = make_label("127.0.0.1:8000  ·  等待 D01", 10.5, "#7895B0")
        layout.addWidget(endpoint)
        return card

    def set_service_state(self, connected: bool, detail: str = "") -> None:
        """Small seam used later when the D01 health client is connected."""
        # Kept as a deliberate API boundary; the shell itself never fakes connectivity.
        for label in self._service_card.findChildren(type(make_label("x"))):
            text = label.text()
            if text.startswith("●"):
                label.setText("●  已连接" if connected else "●  未连接")
                label.setStyleSheet(f"color: {'#34D399' if connected else '#FBBF24'}; background: transparent;")
            elif text.startswith("127.0.0.1"):
                label.setText(detail or ("127.0.0.1:8000  ·  API 可用" if connected else "127.0.0.1:8000  ·  等待 D01"))

    def _on_clicked(self, key: str) -> None:
        self.navigateRequested.emit(key)

    def set_active(self, key: str) -> None:
        button = self._buttons.get(key)
        if button is None:
            return
        button.setChecked(True)
        self._buttons.get("home")

    def active_key(self) -> str | None:
        for key, button in self._buttons.items():
            if button.isChecked():
                return key
        return None
