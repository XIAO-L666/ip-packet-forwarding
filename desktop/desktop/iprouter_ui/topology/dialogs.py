"""Small dialogs for connecting interfaces, editing routes and reviewing checks."""

from __future__ import annotations

import ipaddress

from PySide6.QtCore import Qt
from PySide6.QtGui import QColor, QFont
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDialog,
    QFormLayout,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QPushButton,
    QSpinBox,
    QVBoxLayout,
    QWidget,
)

from ..icons import svg_pixmap
from .model import Project, RouteEntry, ValidationIssue
from .properties import EDITOR_QSS


def _title(text: str, size: int = 18) -> QLabel:
    label = QLabel(text)
    font = QFont("Microsoft YaHei UI")
    font.setPixelSize(size)
    font.setWeight(QFont.Weight.Bold)
    label.setFont(font)
    label.setStyleSheet("color: #132B43; background: transparent;")
    return label


def _note(text: str, size: float = 12, color: str = "#6B8095") -> QLabel:
    label = QLabel(text)
    font = QFont("Microsoft YaHei UI")
    font.setPixelSize(int(round(size)))
    label.setFont(font)
    label.setWordWrap(True)
    label.setStyleSheet(f"color: {color}; background: transparent;")
    return label


def _buttons(dialog: QDialog, accept_text: str, danger: bool = False) -> QHBoxLayout:
    row = QHBoxLayout()
    row.setSpacing(9)
    row.addStretch(1)
    cancel = QPushButton("取消")
    cancel.setObjectName("GhostButton")
    cancel.setCursor(Qt.CursorShape.PointingHandCursor)
    cancel.clicked.connect(dialog.reject)
    ok = QPushButton(accept_text)
    ok.setObjectName("PrimaryButton" if not danger else "DangerSolidButton")
    ok.setCursor(Qt.CursorShape.PointingHandCursor)
    ok.setDefault(True)
    ok.clicked.connect(dialog.accept)
    row.addWidget(cancel)
    row.addWidget(ok)
    return row


class ConnectDialog(QDialog):
    def __init__(self, project: Project, source_id: str, target_id: str, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.project = project
        self.source_id = source_id
        self.target_id = target_id
        self.setWindowTitle("连接设备")
        self.setModal(True)
        self.setMinimumWidth(440)
        self.setStyleSheet(EDITOR_QSS + "QDialog { background: #FFFFFF; }")
        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 21, 24, 20)
        layout.setSpacing(0)
        layout.addWidget(_title("选择连接接口", 19))
        layout.addSpacing(5)
        source = project.device(source_id)
        target = project.device(target_id)
        layout.addWidget(_note(f"将 {source.name} 与 {target.name} 连接。默认已选首个空闲接口，也可手动指定。"))
        layout.addSpacing(15)
        form = QFormLayout()
        form.setHorizontalSpacing(12)
        form.setVerticalSpacing(12)
        self.source_combo = QComboBox()
        self.target_combo = QComboBox()
        for device, combo in ((source, self.source_combo), (target, self.target_combo)):
            for interface in project._free_interfaces(device.device_id):
                suffix = interface.ip_text() if interface.ip else "二层端口 / 未编址"
                combo.addItem(f"{interface.name}   ·   {suffix}", interface.interface_id)
            combo.setMinimumWidth(245)
        form.addRow(_note(f"{source.name} 接口", 12.3, "#304B65"), self.source_combo)
        form.addRow(_note(f"{target.name} 接口", 12.3, "#304B65"), self.target_combo)
        layout.addLayout(form)
        layout.addSpacing(12)
        hint = QFrame()
        hint.setStyleSheet("QFrame { background: #F1F8FF; border: 1px solid #DAEBF8; border-radius: 9px; }")
        hint_layout = QHBoxLayout(hint)
        hint_layout.setContentsMargins(10, 8, 10, 8)
        hint_layout.setSpacing(7)
        icon = QLabel()
        icon.setPixmap(svg_pixmap("info", "#377DA4", 15, 1.8))
        icon.setStyleSheet("border: none; background: transparent;")
        hint_layout.addWidget(icon, 0, Qt.AlignmentFlag.AlignTop)
        hint_label = _note("每个接口至多连接一条链路；默认链路代价为 1、两端 MTU 各自保持当前值。", 11.2, "#486B84")
        hint_label.setStyleSheet("color: #486B84; background: transparent; border: none;")
        hint_layout.addWidget(hint_label, 1)
        layout.addWidget(hint)
        layout.addSpacing(18)
        layout.addLayout(_buttons(self, "创建链路"))

    @property
    def source_interface_id(self) -> str | None:
        return self.source_combo.currentData()

    @property
    def target_interface_id(self) -> str | None:
        return self.target_combo.currentData()


class RouteDialog(QDialog):
    def __init__(
        self,
        project: Project,
        device_id: str,
        route: RouteEntry | None = None,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self.project = project
        self.device = project.device(device_id)
        self.route = route
        self.setWindowTitle("编辑静态路由" if route else "添加静态路由")
        self.setModal(True)
        self.setMinimumWidth(455)
        self.setStyleSheet(EDITOR_QSS + "QDialog { background: #FFFFFF; }")
        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 21, 24, 20)
        layout.setSpacing(0)
        layout.addWidget(_title("编辑静态路由" if route else "添加静态路由", 19))
        layout.addSpacing(5)
        layout.addWidget(_note(f"配置对象：{self.device.name}。这里只录入静态路由参数，不计算路由有效性或下一跳判定。"))
        layout.addSpacing(14)
        form = QFormLayout()
        form.setHorizontalSpacing(12)
        form.setVerticalSpacing(9)
        form.setLabelAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)
        self.destination_edit = QLineEdit(route.destination if route else "")
        self.destination_edit.setPlaceholderText("例如 192.168.3.0")
        self.prefix_spin = QSpinBox()
        self.prefix_spin.setRange(0, 32)
        self.prefix_spin.setSuffix(" 位")
        self.prefix_spin.setValue(route.prefix_length if route else 24)
        prefix_row = QHBoxLayout()
        prefix_row.setSpacing(8)
        prefix_row.addWidget(self.destination_edit, 1)
        prefix_row.addWidget(QLabel("/"))
        prefix_row.addWidget(self.prefix_spin)
        form.addRow(_note("目的网络", 12.3, "#304B65"), prefix_row)
        self.next_hop_edit = QLineEdit(route.next_hop if route else "")
        self.next_hop_edit.setPlaceholderText("例如 10.0.0.2")
        form.addRow(_note("下一跳", 12.3, "#304B65"), self.next_hop_edit)
        self.interface_combo = QComboBox()
        for interface in self.device.interfaces:
            suffix = interface.ip_text() if interface.ip else "未编址"
            self.interface_combo.addItem(f"{interface.name}   ·   {suffix}", interface.interface_id)
        if route is not None:
            index = self.interface_combo.findData(route.out_interface_id)
            if index >= 0:
                self.interface_combo.setCurrentIndex(index)
        form.addRow(_note("出接口", 12.3, "#304B65"), self.interface_combo)
        self.metric_spin = QSpinBox()
        self.metric_spin.setRange(1, 255)
        self.metric_spin.setValue(route.metric if route else 1)
        form.addRow(_note("路由度量", 12.3, "#304B65"), self.metric_spin)
        self.enabled_check = QCheckBox("启用这条静态路由")
        self.enabled_check.setChecked(route.enabled if route else True)
        form.addRow("", self.enabled_check)
        layout.addLayout(form)
        self.error_label = _note("", 11.4, "#C2413B")
        self.error_label.setVisible(False)
        layout.addSpacing(5)
        layout.addWidget(self.error_label)
        layout.addSpacing(12)
        layout.addLayout(_buttons(self, "保存路由"))

    def accept(self) -> None:
        try:
            ipaddress.IPv4Address(self.destination_edit.text().strip())
            hop = ipaddress.IPv4Address(self.next_hop_edit.text().strip())
            if str(hop) == "0.0.0.0":
                raise ValueError("下一跳不能是 0.0.0.0")
        except (ipaddress.AddressValueError, ValueError) as exc:
            self.error_label.setText(f"请检查路由参数：{exc}")
            self.error_label.setVisible(True)
            return
        super().accept()

    def values(self) -> dict:
        return {
            "destination": self.destination_edit.text().strip(),
            "prefix_length": self.prefix_spin.value(),
            "next_hop": self.next_hop_edit.text().strip(),
            "out_interface_id": self.interface_combo.currentData(),
            "metric": self.metric_spin.value(),
            "enabled": self.enabled_check.isChecked(),
        }


class ValidationDialog(QDialog):
    def __init__(self, project: Project, issues: list[ValidationIssue], parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.issues = issues
        self.selected_issue: ValidationIssue | None = None
        self.setWindowTitle("检查配置")
        self.setModal(True)
        self.setMinimumWidth(540)
        self.setStyleSheet(EDITOR_QSS + "QDialog { background: #FFFFFF; }")
        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 21, 24, 20)
        layout.setSpacing(0)
        layout.addWidget(_title("本地配置检查", 19))
        layout.addSpacing(5)
        errors = sum(1 for item in issues if item.level == "error")
        warnings = sum(1 for item in issues if item.level == "warning")
        infos = sum(1 for item in issues if item.level == "info")
        summary = (
            f"{len(project.devices)} 个设备 · {len(project.links)} 条链路 · {len(project.routes)} 条静态路由"
        )
        layout.addWidget(_note(summary))
        layout.addSpacing(13)
        banner = QFrame()
        if errors == 0:
            banner.setStyleSheet("QFrame { background: #ECFBF8; border: 1px solid #C8F1EA; border-radius: 10px; }")
            status = "配置检查通过：没有发现阻断错误。" if warnings == 0 else f"没有阻断错误，但有 {warnings} 项提醒可继续完善。"
            status_color = "#0D655E"
            icon_name, icon_color = "check_circle", "#0D9488"
        else:
            banner.setStyleSheet("QFrame { background: #FFF2F1; border: 1px solid #F6CBC7; border-radius: 10px; }")
            status = f"发现 {errors} 个阻断错误，需要修正后才能保存或导出。"
            status_color = "#A12B26"
            icon_name, icon_color = "info", "#C2413B"
        banner_layout = QHBoxLayout(banner)
        banner_layout.setContentsMargins(11, 9, 11, 9)
        banner_layout.setSpacing(8)
        icon = QLabel()
        icon.setPixmap(svg_pixmap(icon_name, icon_color, 18, 1.8))
        icon.setStyleSheet("background: transparent; border: none;")
        banner_layout.addWidget(icon)
        message = _note(status, 12.2, status_color)
        message.setStyleSheet(f"color: {status_color}; font-weight:600; background:transparent; border:none;")
        banner_layout.addWidget(message, 1)
        layout.addWidget(banner)
        layout.addSpacing(11)
        self.list = QListWidget()
        self.list.setObjectName("ValidationList")
        self.list.setMinimumHeight(190)
        self.list.setMaximumHeight(310)
        self.list.setStyleSheet(
            "QListWidget#ValidationList { background:#F8FAFD; border:1px solid #E0E8F1; border-radius:9px;"
            " padding:5px; font-size:12px; outline:none; } "
            "QListWidget#ValidationList::item { padding:7px 5px; border-radius:5px; } "
            "QListWidget#ValidationList::item:selected { background:#E3EEFF; color:#17438A; }"
        )
        if not issues:
            item = QListWidgetItem("未发现错误、警告或提醒。")
            item.setFlags(Qt.ItemFlag.NoItemFlags)
            item.setForeground(QColor("#0D655E"))
            self.list.addItem(item)
        for issue in issues:
            prefix = {"error": "错误", "warning": "提醒", "info": "说明"}.get(issue.level, issue.level)
            item = QListWidgetItem(f"{prefix}  ·  {issue.message}")
            item.setData(Qt.ItemDataRole.UserRole, issue)
            color = {"error": "#B02A24", "warning": "#9A5B07", "info": "#245E83"}.get(issue.level, "#334E68")
            item.setForeground(QColor(color))
            self.list.addItem(item)
        if issues:
            self.list.setCurrentRow(0)
        layout.addWidget(self.list)
        layout.addSpacing(10)
        layout.addWidget(
            _note(
                "边界：这里只核对本地字段、引用与占用关系；路由是否有效、能否转发、会不会成环等运行时结论，以 B/C 引擎事件为准。",
                11.1,
                "#758A9E",
            )
        )
        layout.addSpacing(15)
        buttons = QHBoxLayout()
        buttons.setSpacing(8)
        self.locate_button = QPushButton("定位选中项")
        self.locate_button.setObjectName("GhostButton")
        self.locate_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self.locate_button.setEnabled(bool(issues) and any(item.target_id for item in issues))
        self.locate_button.clicked.connect(self._locate)
        buttons.addWidget(self.locate_button)
        buttons.addStretch(1)
        close = QPushButton("关闭")
        close.setObjectName("PrimaryButton")
        close.setCursor(Qt.CursorShape.PointingHandCursor)
        close.clicked.connect(self.accept)
        buttons.addWidget(close)
        layout.addLayout(buttons)

    def _locate(self) -> None:
        item = self.list.currentItem()
        if item is None:
            return
        issue = item.data(Qt.ItemDataRole.UserRole)
        if isinstance(issue, ValidationIssue) and issue.target_id:
            self.selected_issue = issue
            super().accept()


class ConfirmDeleteDialog(QDialog):
    """Compact destructive confirmation, kept here so it inherits editor styling."""

    def __init__(self, title_text: str, message: str, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setWindowTitle(title_text)
        self.setModal(True)
        self.setMinimumWidth(390)
        self.setStyleSheet(EDITOR_QSS + "QDialog { background: #FFFFFF; }")
        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 21, 24, 20)
        layout.setSpacing(0)
        layout.addWidget(_title(title_text, 18))
        layout.addSpacing(8)
        layout.addWidget(_note(message, 12.2, "#51677D"))
        layout.addSpacing(18)
        layout.addLayout(_buttons(self, "确认删除", danger=True))

