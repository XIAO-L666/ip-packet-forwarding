"""Context inspector: tells the user where they are and what comes next."""

from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtGui import QFont
from PySide6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)

from ..content import NAV_ITEMS, PAGE_META
from ..icons import svg_pixmap
from .common import HLine, make_label


class InspectorPanel(QFrame):
    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.setObjectName("Inspector")
        self.setFixedWidth(288)
        self.setStyleSheet(
            "QFrame#Inspector { background: #FFFFFF; border-left: 1px solid #E0E8F1; }"
        )
        self._build()
        self.set_context("home", "演示模式")

    def _build(self) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 21, 19, 16)
        layout.setSpacing(0)

        # Heading
        heading = QHBoxLayout()
        heading.setContentsMargins(0, 0, 0, 0)
        heading.setSpacing(8)
        accent = QFrame()
        accent.setFixedSize(4, 16)
        accent.setStyleSheet("background: #0D9488; border-radius: 2px;")
        heading.addWidget(accent)
        heading.addWidget(make_label("上下文检查器", 15, "#132B43", QFont.Weight.Bold))
        heading.addStretch(1)
        info = QLabel()
        info.setPixmap(svg_pixmap("info", "#8A9EB3", 17, 1.8))
        info.setToolTip("右侧栏展示当前页面、运行环境、阶段说明与后续接入建议。")
        heading.addWidget(info)
        layout.addLayout(heading)
        layout.addSpacing(16)
        layout.addWidget(HLine("#E6ECF3"))
        layout.addSpacing(16)

        # Current page card
        layout.addWidget(make_label("当前页面", 11.5, "#7B8EA3", QFont.Weight.DemiBold))
        layout.addSpacing(10)
        page_row = QHBoxLayout()
        page_row.setContentsMargins(0, 0, 0, 0)
        page_row.setSpacing(11)
        self._icon_tile = QFrame()
        self._icon_tile.setFixedSize(40, 40)
        icon_layout = QVBoxLayout(self._icon_tile)
        icon_layout.setContentsMargins(0, 0, 0, 0)
        self._icon_label = QLabel()
        self._icon_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._icon_label.setStyleSheet("background: transparent;")
        icon_layout.addWidget(self._icon_label)
        page_row.addWidget(self._icon_tile, 0, Qt.AlignmentFlag.AlignTop)
        text_col = QVBoxLayout()
        text_col.setContentsMargins(0, 1, 0, 0)
        text_col.setSpacing(3)
        self._page_title = make_label("工作台", 17, "#132B43", QFont.Weight.Bold)
        self._page_desc = make_label("", 12, "#6A7F95", wrap=True)
        self._page_desc.setMinimumWidth(155)
        self._page_desc.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)
        text_col.addWidget(self._page_title)
        text_col.addWidget(self._page_desc)
        page_row.addLayout(text_col, 1)
        layout.addLayout(page_row)
        layout.addSpacing(17)
        layout.addWidget(HLine("#E6ECF3"))
        layout.addSpacing(16)

        # Environment
        layout.addWidget(make_label("运行环境", 11.5, "#7B8EA3", QFont.Weight.DemiBold))
        layout.addSpacing(6)
        self._mode_value = self._status_row(layout, "当前模式", "演示模式", "#2563EB")
        self._service_value = self._status_row(layout, "服务状态", "●  未连接", "#B7790A")
        self._project_value = self._status_row(layout, "当前项目", "未命名项目", "#314960")
        layout.addSpacing(11)

        # Phase callout
        phase = QFrame()
        phase.setObjectName("PhaseCard")
        phase.setStyleSheet(
            "QFrame#PhaseCard { background: #ECFBF8; border: 1px solid #C8F1EA; border-radius: 12px; }"
        )
        phase_layout = QVBoxLayout(phase)
        phase_layout.setContentsMargins(13, 11, 13, 12)
        phase_layout.setSpacing(4)
        phase_title = QHBoxLayout()
        phase_title.setSpacing(6)
        phase_title.addWidget(make_label("●", 10, "#0D9488", QFont.Weight.Bold))
        self._phase_title = make_label("当前阶段 · 壳层基线", 12.5, "#0D655E", QFont.Weight.Bold)
        phase_title.addWidget(self._phase_title)
        phase_title.addStretch(1)
        phase_layout.addLayout(phase_title)
        self._phase_body = make_label("先让界面可看、可点、可导航；业务组件按接口契约逐步接入。", 11.5, "#2B6F72", wrap=True)
        phase_layout.addWidget(self._phase_body)
        layout.addWidget(phase)
        layout.addSpacing(18)

        # Next steps
        self._steps_title = make_label("本页下一步", 11.5, "#7B8EA3", QFont.Weight.DemiBold)
        layout.addWidget(self._steps_title)
        layout.addSpacing(8)
        self._steps_host = QWidget()
        self._steps_layout = QVBoxLayout(self._steps_host)
        self._steps_layout.setContentsMargins(0, 0, 0, 0)
        self._steps_layout.setSpacing(8)
        layout.addWidget(self._steps_host)
        layout.addStretch(1)

        # Guardrail
        footer = QFrame()
        footer.setObjectName("Guardrail")
        footer.setStyleSheet(
            "QFrame#Guardrail { background: #F7F9FC; border: 1px solid #E7EEF5; border-radius: 11px; }"
        )
        footer_layout = QHBoxLayout(footer)
        footer_layout.setContentsMargins(11, 10, 11, 10)
        footer_layout.setSpacing(8)
        spark = QLabel()
        spark.setPixmap(svg_pixmap("spark", "#D97706", 15, 1.8))
        spark.setStyleSheet("background: transparent;")
        footer_layout.addWidget(spark, 0, Qt.AlignmentFlag.AlignTop)
        note = make_label("协议判定与习题答案由后端引擎给出，本界面只做展示与交互。", 11, "#708499", wrap=True)
        footer_layout.addWidget(note, 1)
        layout.addWidget(footer)

    def _status_row(self, parent_layout: QVBoxLayout, label: str, value: str, color: str) -> QLabel:
        row = QHBoxLayout()
        row.setContentsMargins(0, 8, 0, 0)
        row.setSpacing(8)
        row.addWidget(make_label(label, 12.5, "#6D8298"))
        row.addStretch(1)
        value_label = make_label(value, 12.5, color, QFont.Weight.DemiBold)
        row.addWidget(value_label)
        parent_layout.addLayout(row)
        return value_label

    def set_context(self, key: str, mode: str) -> None:
        meta = PAGE_META.get(key, PAGE_META["home"])
        nav = next((item for item in NAV_ITEMS if item["key"] == key), NAV_ITEMS[0])
        accent, tint = nav["accent"], nav["tint"]
        self._icon_label.setPixmap(svg_pixmap(nav["icon"], accent, 20, 1.8))
        self._icon_tile.setStyleSheet(f"background: {tint}; border-radius: 11px;")
        self._page_title.setText(meta["title"])
        self._page_desc.setText(meta["subtitle"])
        self._mode_value.setText(mode)
        if key == "topology":
            self._phase_title.setText("当前阶段 · 拓扑编辑可用")
            self._phase_body.setText("A02 / A03 已接入：可本地编辑、检查、保存与导出；协议运行仍待网关和引擎。")
        else:
            self._phase_title.setText(meta.get("phase_title", "当前阶段 · 壳层基线"))
            self._phase_body.setText(
                meta.get("phase_body", "先让界面可看、可点、可导航；业务组件按接口契约逐步接入。")
            )

        while self._steps_layout.count():
            item = self._steps_layout.takeAt(0)
            widget = item.widget()
            if widget is not None:
                widget.setParent(None)
                widget.deleteLater()

        steps = list(meta.get("next_steps", []))
        for index, text in enumerate(steps, start=1):
            row_widget = QWidget()
            row_layout = QHBoxLayout(row_widget)
            row_layout.setContentsMargins(0, 0, 0, 0)
            row_layout.setSpacing(8)
            dot = make_label(f"{index:02d}", 10, accent, QFont.Weight.Bold)
            dot.setFixedWidth(18)
            dot.setStyleSheet(f"color: {accent}; background: transparent;")
            row_layout.addWidget(dot, 0, Qt.AlignmentFlag.AlignTop)
            label = make_label(text, 11.8, "#445C74", wrap=True)
            label.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)
            row_layout.addWidget(label, 1)
            self._steps_layout.addWidget(row_widget)

    def set_mode(self, mode: str) -> None:
        self._mode_value.setText(mode)

    def set_project_name(self, name: str) -> None:
        self._project_value.setText(name)
