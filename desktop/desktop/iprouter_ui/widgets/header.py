"""Top workspace header: navigation context, mode switch and shell actions."""

from __future__ import annotations

from PySide6.QtCore import QSize, Qt, Signal
from PySide6.QtGui import QFont, QIcon
from PySide6.QtWidgets import (
    QButtonGroup,
    QFrame,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QWidget,
)

from ..icons import svg_icon, svg_pixmap
from ..theme import FONT_FAMILY
from .common import make_label


def _icon_button(icon_name: str, tooltip: str, color: str = "#516A82") -> QPushButton:
    button = QPushButton()
    button.setIcon(QIcon(svg_pixmap(icon_name, color, 19, 1.8)))
    button.setIconSize(QSize(19, 19))
    button.setFixedSize(34, 34)
    button.setCursor(Qt.CursorShape.PointingHandCursor)
    button.setToolTip(tooltip)
    button.setStyleSheet(
        """
        QPushButton {
            border: none; border-radius: 8px; background: transparent;
        }
        QPushButton:hover { background: #EDF3F9; }
        QPushButton:pressed { background: #E2ECF6; }
        """
    )
    return button


class ModeSwitch(QFrame):
    modeChanged = Signal(str)

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.setObjectName("ModeSwitch")
        self.setStyleSheet("QFrame#ModeSwitch { background: #E9EFF6; border-radius: 11px; }")
        layout = QHBoxLayout(self)
        layout.setContentsMargins(3, 3, 3, 3)
        layout.setSpacing(2)
        self._group = QButtonGroup(self)
        self._group.setExclusive(True)
        self._buttons: dict[str, QPushButton] = {}
        for key, label, tip in (
            ("demo", "演示模式", "演示模式：面向课堂投屏逐步讲解"),
            ("exercise", "习题模式", "习题模式：先作答，再核对与判分"),
        ):
            button = QPushButton(label)
            button.setCheckable(True)
            button.setCursor(Qt.CursorShape.PointingHandCursor)
            button.setToolTip(tip)
            button.setMinimumHeight(30)
            button.setStyleSheet(
                """
                QPushButton {
                    border: none; border-radius: 8px; padding: 5px 15px;
                    color: #64788E; font-weight: 500; background: transparent;
                }
                QPushButton:hover:!checked { color: #294860; background: rgba(255,255,255,0.45); }
                QPushButton:checked {
                    background: #FFFFFF; color: #123550; font-weight: 700;
                }
                """
            )
            font = QFont(FONT_FAMILY)
            font.setPixelSize(12)
            button.setFont(font)
            self._group.addButton(button)
            self._buttons[key] = button
            layout.addWidget(button)
            button.clicked.connect(lambda checked=False, name=key: self._changed(name))
        self._buttons["demo"].setChecked(True)

    def _changed(self, key: str) -> None:
        label = "演示模式" if key == "demo" else "习题模式"
        self.modeChanged.emit(label)

    def set_mode(self, key: str) -> None:
        button = self._buttons.get(key)
        if button is not None and not button.isChecked():
            button.setChecked(True)
            self.modeChanged.emit("演示模式" if key == "demo" else "习题模式")

    def active_label(self) -> str:
        return "演示模式" if self._buttons["demo"].isChecked() else "习题模式"


class TopHeader(QFrame):
    toggleSidebarRequested = Signal()
    toggleInspectorRequested = Signal()
    modeChanged = Signal(str)
    projectionRequested = Signal(bool)

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.setObjectName("TopHeader")
        self.setFixedHeight(68)
        self.setStyleSheet(
            "QFrame#TopHeader { background: #FFFFFF; border-bottom: 1px solid #E0E8F1; }"
        )
        self._build()

    def _build(self) -> None:
        layout = QHBoxLayout(self)
        layout.setContentsMargins(19, 0, 17, 0)
        layout.setSpacing(9)

        self.sidebar_button = _icon_button("menu", "显示或隐藏导航栏  (Ctrl+B)")
        self.sidebar_button.clicked.connect(self.toggleSidebarRequested.emit)
        layout.addWidget(self.sidebar_button)

        chevron = QLabel()
        chevron.setPixmap(svg_pixmap("chevron_right", "#9AACC0", 13, 2.0))
        chevron.setStyleSheet("background: transparent;")
        layout.addWidget(chevron)
        layout.addWidget(make_label("工作空间", 13, "#788DA3", QFont.Weight.Normal))
        chevron_two = QLabel()
        chevron_two.setPixmap(svg_pixmap("chevron_right", "#9AACC0", 13, 2.0))
        layout.addWidget(chevron_two)
        self.page_label = make_label("工作台", 14, "#14263D", QFont.Weight.DemiBold)
        layout.addWidget(self.page_label)
        layout.addStretch(1)

        self.mode_switch = ModeSwitch()
        self.mode_switch.modeChanged.connect(self.modeChanged.emit)
        layout.addWidget(self.mode_switch)
        layout.addSpacing(3)

        self.project_label = QLabel("未命名项目")
        self.project_label.setToolTip("项目名称将在打开或保存案例后更新")
        self.project_label.setStyleSheet(
            "QLabel { color: #526B83; background: #F2F6FA; border: 1px solid #E7EEF6;"
            " border-radius: 8px; padding: 6px 11px; }"
        )
        self.project_label.setFont(self._font(12))
        layout.addWidget(self.project_label)

        self.service_pill = QFrame()
        self.service_pill.setObjectName("ServicePill")
        self.service_pill.setStyleSheet(
            "QFrame#ServicePill { background: #FFFAF0; border: 1px solid #F8E6BD; border-radius: 9px; }"
        )
        service_layout = QHBoxLayout(self.service_pill)
        service_layout.setContentsMargins(10, 6, 11, 6)
        service_layout.setSpacing(6)
        dot = QLabel("●")
        dot.setStyleSheet("color: #E3A008; background: transparent; font-size: 10px;")
        self._service_text = make_label("本地服务未连接", 12, "#93620A", QFont.Weight.Medium)
        service_layout.addWidget(dot)
        service_layout.addWidget(self._service_text)
        self.service_pill.setToolTip("后端服务由 D01 提供；当前仅显示外壳环境，健康检查尚未接入。")
        layout.addWidget(self.service_pill)
        layout.addSpacing(2)

        self.projection_button = QPushButton("投屏 · 1080p")
        self.projection_button.setObjectName("ProjectionPill")
        self.projection_button.setCheckable(True)
        self.projection_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self.projection_button.setIcon(QIcon(svg_pixmap("monitor", "#1D7890", 16, 1.8)))
        self.projection_button.setIconSize(QSize(16, 16))
        self.projection_button.setFont(self._font(12))
        self.projection_button.setStyleSheet(
            """
            QPushButton#ProjectionPill {
                background: #F0F7FB; color: #176078; border: 1px solid #DFEDF5;
                border-radius: 9px; padding: 6px 10px; font-weight: 500;
            }
            QPushButton#ProjectionPill:hover { background: #E2F2FA; border-color: #B9DEEA; }
            QPushButton#ProjectionPill:checked {
                background: #176078; color: #FFFFFF; border-color: #176078; font-weight: 700;
            }
            QPushButton#ProjectionPill:checked:hover { background: #12576D; }
            """
        )
        self.projection_button.setToolTip("进入投屏聚焦：收起两侧栏；再次点击或按 Esc 返回")
        self.projection_button.clicked.connect(lambda checked=False: self.projectionRequested.emit(bool(checked)))
        layout.addWidget(self.projection_button)
        layout.addSpacing(2)

        self.inspector_button = _icon_button("info", "显示或隐藏右侧上下文检查器  (Ctrl+I)")
        self.inspector_button.clicked.connect(self.toggleInspectorRequested.emit)
        layout.addWidget(self.inspector_button)

    @staticmethod
    def _font(px: int) -> QFont:
        font = QFont(FONT_FAMILY)
        font.setPixelSize(px)
        return font

    def set_page_name(self, name: str) -> None:
        self.page_label.setText(name)

    def set_project_name(self, name: str) -> None:
        self.project_label.setText(name)
        self.project_label.setToolTip(f"当前项目：{name}")

    def set_projection_active(self, active: bool) -> None:
        self.projection_button.blockSignals(True)
        self.projection_button.setChecked(active)
        self.projection_button.blockSignals(False)
        self.projection_button.setText("退出投屏 · Esc" if active else "投屏 · 1080p")
        self.projection_button.setIcon(
            QIcon(svg_pixmap("monitor", "#FFFFFF" if active else "#1D7890", 16, 1.8))
        )
        self.projection_button.setToolTip(
            "退出投屏聚焦，恢复进入前的侧栏状态（Esc）"
            if active
            else "进入投屏聚焦：收起两侧栏；再次点击或按 Esc 返回"
        )

    def set_service_state(self, connected: bool) -> None:
        self._service_text.setText("本地服务已连接" if connected else "本地服务未连接")
        if connected:
            self._service_text.setStyleSheet("color: #047857; background: transparent;")
            self.service_pill.setStyleSheet(
                "QFrame#ServicePill { background: #F0FDF9; border: 1px solid #A7F3D0; border-radius: 9px; }"
            )
        else:
            self._service_text.setStyleSheet("color: #93620A; background: transparent;")
            self.service_pill.setStyleSheet(
                "QFrame#ServicePill { background: #FFFAF0; border: 1px solid #F8E6BD; border-radius: 9px; }"
            )
