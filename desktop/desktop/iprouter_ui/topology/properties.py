"""Property inspector for selected devices and links."""

from __future__ import annotations

from typing import Any

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QFont
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QFormLayout,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QPushButton,
    QScrollArea,
    QSizePolicy,
    QSpinBox,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

from ..icons import device_pixmap, svg_pixmap
from .canvas import DEVICE_VISUALS
from .model import DEVICE_SPECS, Device, Link, Project


EDITOR_QSS = """
QLineEdit, QSpinBox, QComboBox {
    background: #FFFFFF; color: #172D45; border: 1px solid #D6E1EC;
    border-radius: 7px; padding: 4px 7px; min-height: 21px; font-size: 12px;
    selection-background-color: #BFDBFE; selection-color: #132B43;
}
QLineEdit:hover, QSpinBox:hover, QComboBox:hover { border-color: #B5C8DB; }
QLineEdit:focus, QSpinBox:focus, QComboBox:focus { border: 1px solid #2563EB; }
QLineEdit:disabled, QSpinBox:disabled, QComboBox:disabled {
    background: #F1F5F9; color: #94A3B8;
}
QComboBox::drop-down { border: none; width: 18px; }
QCheckBox { color: #3C5269; font-size: 12px; spacing: 6px; }
QPushButton#PrimaryButton {
    background: #2563EB; color: #FFFFFF; border: none; border-radius: 7px;
    padding: 6px 11px; font-weight: 600; font-size: 12px;
}
QPushButton#PrimaryButton:hover { background: #1D4ED8; }
QPushButton#PrimaryButton:disabled { background: #A9C2F5; }
QPushButton#DangerSolidButton {
    background: #C8443D; color: #FFFFFF; border: none; border-radius: 7px;
    padding: 6px 12px; font-weight: 600; font-size: 12px;
}
QPushButton#DangerSolidButton:hover { background: #AE332D; }
QPushButton#GhostButton {
    background: #FFFFFF; color: #35526C; border: 1px solid #D6E1EC;
    border-radius: 7px; padding: 5px 9px; font-size: 11.5px; font-weight: 600;
}
QPushButton#GhostButton:hover { border-color: #8FB0CF; background: #F7FBFF; }
QPushButton#DangerButton {
    background: #FFFFFF; color: #C2413B; border: 1px solid #F3CDCA;
    border-radius: 7px; padding: 5px 10px; font-size: 11.5px; font-weight: 600;
}
QPushButton#DangerButton:hover { background: #FFF5F4; border-color: #E8928D; }
QLabel#SectionTitle { color: #17324B; font-size: 12.5px; font-weight: 700; }
QLabel#FieldCaption { color: #7B8EA2; font-size: 11px; }
QLabel#MutedHint { color: #7C90A5; font-size: 11px; }
QLabel#Feedback { font-size: 11.5px; font-weight: 600; }
QListWidget#RouteList {
    background: #F8FAFD; border: 1px solid #DFE8F1; border-radius: 7px;
    padding: 3px; color: #2B435C; font-size: 11.5px; outline: none;
}
QListWidget#RouteList::item { padding: 4px 3px; border-radius: 4px; }
QListWidget#RouteList::item:selected { background: #E3EEFF; color: #17438A; }
QFrame#EmptyIconTile { background: #EAF1FF; border-radius: 14px; }
"""


def _font(px: float, weight: QFont.Weight = QFont.Weight.Normal) -> QFont:
    font = QFont("Microsoft YaHei UI")
    font.setPixelSize(int(round(px)))
    font.setWeight(weight)
    return font


def _label(text: str, *, object_name: str = "", px: float = 12, color: str = "#3D536B", weight: QFont.Weight = QFont.Weight.Normal) -> QLabel:
    label = QLabel(text)
    if object_name:
        label.setObjectName(object_name)
    label.setFont(_font(px, weight))
    label.setStyleSheet(f"color: {color}; background: transparent; border: none;")
    label.setWordWrap(True)
    return label


def _line_edit(value: str = "", placeholder: str = "") -> QLineEdit:
    field = QLineEdit(value)
    field.setPlaceholderText(placeholder)
    field.setClearButtonEnabled(bool(placeholder and "可选" not in placeholder))
    return field


class DeviceEditor(QWidget):
    updateDeviceRequested = Signal(str, object)
    updateInterfaceRequested = Signal(str, str, object)
    addRouteRequested = Signal(str)
    editRouteRequested = Signal(str, str)
    deleteRouteRequested = Signal(str)
    deleteObjectRequested = Signal(str, str)

    def __init__(self, project: Project, device_id: str, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.project = project
        self.device_id = device_id
        self.device = project.device(device_id)
        self._interface_rows: list[Any] = []
        self._build()

    def _build(self) -> None:
        device = self.device
        visual = DEVICE_VISUALS.get(device.type, DEVICE_VISUALS["pc"])
        accent, tint = visual["accent"], visual["tint"]
        layout = QVBoxLayout(self)
        layout.setContentsMargins(13, 12, 13, 13)
        layout.setSpacing(0)

        # Object heading.
        head = QHBoxLayout()
        head.setSpacing(9)
        tile = QFrame()
        tile.setFixedSize(34, 34)
        tile.setStyleSheet(f"background: {tint}; border-radius: 9px;")
        tile_layout = QVBoxLayout(tile)
        tile_layout.setContentsMargins(0, 0, 0, 0)
        icon = QLabel()
        icon.setPixmap(device_pixmap(device.type, 23))
        icon.setAlignment(Qt.AlignmentFlag.AlignCenter)
        icon.setStyleSheet("background: transparent;")
        tile_layout.addWidget(icon)
        head.addWidget(tile)
        heading_col = QVBoxLayout()
        heading_col.setSpacing(0)
        heading_col.addWidget(_label(device.name, px=15.5, color="#132B43", weight=QFont.Weight.Bold))
        heading_col.addWidget(_label(f"{DEVICE_SPECS[device.type]['label']}  ·  {device.device_id}", px=10.2, color="#7B8EA2"))
        head.addLayout(heading_col, 1)
        layout.addLayout(head)
        layout.addSpacing(12)

        # Device basics.
        layout.addWidget(_label("基本属性", object_name="SectionTitle"))
        layout.addSpacing(6)
        form = QFormLayout()
        form.setContentsMargins(0, 0, 0, 0)
        form.setHorizontalSpacing(9)
        form.setVerticalSpacing(7)
        form.setLabelAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)
        self.name_edit = _line_edit(device.name)
        self.name_edit.setMaxLength(24)
        form.addRow(_label("设备名称", px=11.3), self.name_edit)
        self.enabled_check = QCheckBox("启用该设备")
        self.enabled_check.setChecked(device.enabled)
        form.addRow("", self.enabled_check)
        self.gateway_edit: QLineEdit | None = None
        if DEVICE_SPECS[device.type]["host"]:
            self.gateway_edit = _line_edit(device.gateway, "例如 192.168.1.1（可选）")
            self.gateway_edit.setClearButtonEnabled(False)
            form.addRow(_label("默认网关", px=11.3), self.gateway_edit)
        layout.addLayout(form)
        self.device_button = QPushButton("应用设备属性")
        self.device_button.setObjectName("PrimaryButton")
        self.device_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self.device_button.clicked.connect(self._emit_device_update)
        layout.addSpacing(8)
        layout.addWidget(self.device_button)

        # Separator.
        line = QFrame()
        line.setFixedHeight(1)
        line.setStyleSheet("background: #E4ECF4; border: none;")
        layout.addSpacing(13)
        layout.addWidget(line)
        layout.addSpacing(12)

        # Interfaces.
        layout.addWidget(_label("接口属性", object_name="SectionTitle"))
        if not device.interfaces:
            layout.addSpacing(6)
            layout.addWidget(_label("该设备尚未声明接口。", object_name="MutedHint"))
        else:
            layout.addSpacing(6)
            self.interface_combo = QComboBox()
            for interface in device.interfaces:
                linked = self.project.link_for_interface(device.device_id, interface.interface_id)
                state = "已连接" if linked is not None else "空闲"
                self.interface_combo.addItem(f"{interface.name}  ·  {state}")
                self.interface_combo.setItemData(self.interface_combo.count() - 1, interface.interface_id, Qt.ItemDataRole.UserRole)
            layout.addWidget(self.interface_combo)
            layout.addSpacing(8)
            i_form = QFormLayout()
            i_form.setContentsMargins(0, 0, 0, 0)
            i_form.setHorizontalSpacing(9)
            i_form.setVerticalSpacing(6)
            self.interface_name_edit = _line_edit()
            self.interface_mac_edit = _line_edit()
            self.interface_ip_edit = _line_edit()
            self.interface_ip_edit.setPlaceholderText("留空表示未编址")
            self.interface_ip_edit.setClearButtonEnabled(False)
            self.interface_prefix_spin = QSpinBox()
            self.interface_prefix_spin.setRange(0, 32)
            self.interface_prefix_spin.setSuffix(" 位")
            self.interface_mtu_spin = QSpinBox()
            self.interface_mtu_spin.setRange(68, 65535)
            self.interface_mtu_spin.setSuffix(" B")
            self.interface_mtu_spin.setSingleStep(1)
            self.interface_enabled_check = QCheckBox("启用该接口")
            i_form.addRow(_label("接口名称", px=11.3), self.interface_name_edit)
            i_form.addRow(_label("MAC 地址", px=11.3), self.interface_mac_edit)
            i_form.addRow(_label("IPv4 地址", px=11.3), self.interface_ip_edit)
            i_form.addRow(_label("前缀长度", px=11.3), self.interface_prefix_spin)
            i_form.addRow(_label("接口 MTU", px=11.3), self.interface_mtu_spin)
            i_form.addRow("", self.interface_enabled_check)
            layout.addLayout(i_form)
            self.interface_button = QPushButton("应用接口修改")
            self.interface_button.setObjectName("PrimaryButton")
            self.interface_button.setCursor(Qt.CursorShape.PointingHandCursor)
            self.interface_button.clicked.connect(self._emit_interface_update)
            layout.addSpacing(8)
            layout.addWidget(self.interface_button)
            self.interface_combo.currentIndexChanged.connect(self._load_interface)
            self.interface_ip_edit.textChanged.connect(lambda text: self.interface_prefix_spin.setEnabled(bool(text.strip())))
            self._load_interface(0)

        # Static routes for layer-3 devices.
        self.route_list: QListWidget | None = None
        if device.type in ("router", "firewall"):
            layout.addSpacing(13)
            line2 = QFrame()
            line2.setFixedHeight(1)
            line2.setStyleSheet("background: #E4ECF4; border: none;")
            layout.addWidget(line2)
            layout.addSpacing(12)
            route_head = QHBoxLayout()
            route_head.addWidget(_label("静态路由 · 本地配置", object_name="SectionTitle"))
            route_head.addStretch(1)
            badge = QLabel(f"{len(self.project.routes_for(device.device_id))} 条")
            badge.setFont(_font(10.3, QFont.Weight.DemiBold))
            badge.setStyleSheet("color: #2563EB; background: #EAF1FF; border-radius: 7px; padding: 2px 7px;")
            route_head.addWidget(badge)
            layout.addLayout(route_head)
            layout.addSpacing(5)
            layout.addWidget(_label("只保存配置；是否有效、能否选路由后端引擎判定。", object_name="MutedHint", px=10.6))
            layout.addSpacing(6)
            self.route_list = QListWidget()
            self.route_list.setObjectName("RouteList")
            self.route_list.setFixedHeight(78)
            self.route_list.setSelectionMode(QListWidget.SelectionMode.SingleSelection)
            self.route_list.itemDoubleClicked.connect(lambda _item: self._emit_edit_route())
            routes = self.project.routes_for(device.device_id)
            for route in routes:
                text = f"{route.prefix_text()}  →  {route.next_hop}"
                if not route.enabled:
                    text += "  （停用）"
                item = QListWidgetItem(text)
                item.setData(Qt.ItemDataRole.UserRole, route.route_id)
                item.setToolTip(f"出接口：{self.project.interface(device.device_id, route.out_interface_id).name}  ·  度量 {route.metric}")
                self.route_list.addItem(item)
            if not routes:
                placeholder = QListWidgetItem("尚未配置静态路由")
                placeholder.setFlags(Qt.ItemFlag.NoItemFlags)
                placeholder.setForeground(Qt.GlobalColor.gray)
                self.route_list.addItem(placeholder)
            else:
                self.route_list.setCurrentRow(0)
            layout.addWidget(self.route_list)
            layout.addSpacing(6)
            route_buttons = QHBoxLayout()
            route_buttons.setSpacing(6)
            add_button = QPushButton("＋ 添加")
            add_button.setObjectName("GhostButton")
            add_button.setCursor(Qt.CursorShape.PointingHandCursor)
            edit_button = QPushButton("编辑")
            edit_button.setObjectName("GhostButton")
            edit_button.setCursor(Qt.CursorShape.PointingHandCursor)
            remove_button = QPushButton("删除")
            remove_button.setObjectName("DangerButton")
            remove_button.setCursor(Qt.CursorShape.PointingHandCursor)
            for button in (add_button, edit_button, remove_button):
                button.setEnabled(True)
                route_buttons.addWidget(button)
            add_button.clicked.connect(lambda: self.addRouteRequested.emit(self.device_id))
            edit_button.clicked.connect(self._emit_edit_route)
            remove_button.clicked.connect(self._emit_delete_route)
            if not routes:
                edit_button.setEnabled(False)
                remove_button.setEnabled(False)
            layout.addLayout(route_buttons)

        layout.addSpacing(14)
        footer = QHBoxLayout()
        self.feedback = _label("", object_name="Feedback")
        self.feedback.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)
        footer.addWidget(self.feedback, 1)
        delete_button = QPushButton("删除设备")
        delete_button.setObjectName("DangerButton")
        delete_button.setCursor(Qt.CursorShape.PointingHandCursor)
        delete_button.clicked.connect(lambda: self.deleteObjectRequested.emit("device", self.device_id))
        footer.addWidget(delete_button)
        layout.addLayout(footer)
        layout.addStretch(1)

    def _load_interface(self, index: int) -> None:
        if index < 0 or not self._interface_rows and not hasattr(self, "interface_mtu_spin"):
            return
        interface_id = self.interface_combo.itemData(index, Qt.ItemDataRole.UserRole)
        interface = self.project.interface(self.device_id, interface_id)
        self.interface_name_edit.setText(interface.name)
        self.interface_mac_edit.setText(interface.mac)
        self.interface_ip_edit.setText(interface.ip)
        self.interface_prefix_spin.setValue(24 if interface.prefix_length is None else interface.prefix_length)
        self.interface_prefix_spin.setEnabled(bool(interface.ip))
        self.interface_mtu_spin.setValue(interface.mtu)
        self.interface_enabled_check.setChecked(interface.enabled)
        if hasattr(self, "feedback"):
            self.feedback.setText("")

    def show_feedback(self, ok: bool, message: str) -> None:
        self.feedback.setStyleSheet(
            f"color: {'#0B8A76' if ok else '#C2413B'}; background: transparent; border: none; font-size: 11.5px; font-weight: 600;"
        )
        self.feedback.setText(message)

    def _emit_device_update(self) -> None:
        payload: dict[str, Any] = {
            "name": self.name_edit.text(),
            "enabled": self.enabled_check.isChecked(),
        }
        if self.gateway_edit is not None:
            payload["gateway"] = self.gateway_edit.text()
        self.updateDeviceRequested.emit(self.device_id, payload)

    def _emit_interface_update(self) -> None:
        interface_id = self.interface_combo.currentData(Qt.ItemDataRole.UserRole)
        raw_ip = self.interface_ip_edit.text().strip()
        payload: dict[str, Any] = {
            "name": self.interface_name_edit.text(),
            "mac": self.interface_mac_edit.text(),
            "ip": raw_ip,
            "prefix_length": self.interface_prefix_spin.value() if raw_ip else None,
            "mtu": self.interface_mtu_spin.value(),
            "enabled": self.interface_enabled_check.isChecked(),
        }
        self.updateInterfaceRequested.emit(self.device_id, interface_id, payload)

    def _current_route_id(self) -> str | None:
        if self.route_list is None:
            return None
        item = self.route_list.currentItem()
        if item is None:
            return None
        value = item.data(Qt.ItemDataRole.UserRole)
        return str(value) if value else None

    def _emit_edit_route(self) -> None:
        route_id = self._current_route_id()
        if route_id:
            self.editRouteRequested.emit(self.device_id, route_id)

    def _emit_delete_route(self) -> None:
        route_id = self._current_route_id()
        if route_id:
            self.deleteRouteRequested.emit(route_id)


class LinkEditor(QWidget):
    updateLinkRequested = Signal(str, object)
    deleteObjectRequested = Signal(str, str)

    def __init__(self, project: Project, link_id: str, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.project = project
        self.link_id = link_id
        self.link: Link = project.link(link_id)
        self._build()

    def _build(self) -> None:
        link = self.link
        device_a, device_b = self.project.device(link.device_a), self.project.device(link.device_b)
        iface_a = self.project.interface(link.device_a, link.interface_a)
        iface_b = self.project.interface(link.device_b, link.interface_b)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(13, 12, 13, 13)
        layout.setSpacing(0)

        head = QHBoxLayout()
        tile = QFrame()
        tile.setFixedSize(34, 34)
        tile.setStyleSheet("background: #EAF1FF; border-radius: 9px;")
        tile_layout = QVBoxLayout(tile)
        tile_layout.setContentsMargins(0, 0, 0, 0)
        icon = QLabel()
        icon.setPixmap(svg_pixmap("link", "#2563EB", 19, 1.8))
        icon.setAlignment(Qt.AlignmentFlag.AlignCenter)
        icon.setStyleSheet("background: transparent;")
        tile_layout.addWidget(icon)
        head.addWidget(tile)
        head_col = QVBoxLayout()
        head_col.setSpacing(0)
        head_col.addWidget(_label("物理链路", px=15.5, color="#132B43", weight=QFont.Weight.Bold))
        head_col.addWidget(_label(link.link_id, px=10.2, color="#7B8EA2"))
        head.addLayout(head_col, 1)
        layout.addLayout(head)
        layout.addSpacing(12)

        endpoints = QFrame()
        endpoints.setObjectName("EndpointCard")
        endpoints.setStyleSheet(
            "QFrame#EndpointCard { background: #F7FAFE; border: 1px solid #DFE8F1; border-radius: 9px; }"
        )
        ep_layout = QVBoxLayout(endpoints)
        ep_layout.setContentsMargins(10, 9, 10, 9)
        ep_layout.setSpacing(3)
        ep_layout.addWidget(_label("链路两端", object_name="FieldCaption", px=10.3))
        ep_layout.addWidget(_label(f"{device_a.name} · {iface_a.name}", px=12.3, color="#173D68", weight=QFont.Weight.DemiBold))
        ep_layout.addWidget(_label("⟷", px=11.5, color="#7B8EA2"))
        ep_layout.addWidget(_label(f"{device_b.name} · {iface_b.name}", px=12.3, color="#173D68", weight=QFont.Weight.DemiBold))
        layout.addWidget(endpoints)
        layout.addSpacing(12)

        layout.addWidget(_label("链路属性", object_name="SectionTitle"))
        layout.addSpacing(6)
        form = QFormLayout()
        form.setContentsMargins(0, 0, 0, 0)
        form.setHorizontalSpacing(9)
        form.setVerticalSpacing(7)
        self.enabled_check = QCheckBox("启用这条链路")
        self.enabled_check.setChecked(link.enabled)
        form.addRow("", self.enabled_check)
        self.cost_spin = QSpinBox()
        self.cost_spin.setRange(1, 65535)
        self.cost_spin.setValue(link.cost)
        form.addRow(_label("链路代价", px=11.3), self.cost_spin)
        self.mtu_spin = QSpinBox()
        self.mtu_spin.setRange(68, 65535)
        self.mtu_spin.setValue(iface_a.mtu)
        self.mtu_spin.setSuffix(" B")
        form.addRow(_label("链路 MTU", px=11.3), self.mtu_spin)
        layout.addLayout(form)
        layout.addSpacing(4)
        layout.addWidget(_label(f"当前两端：{iface_a.name} {iface_a.mtu} B / {iface_b.name} {iface_b.mtu} B。应用将同步写入两端接口。", object_name="MutedHint", px=10.7))
        layout.addSpacing(12)
        self.apply_button = QPushButton("应用链路修改")
        self.apply_button.setObjectName("PrimaryButton")
        self.apply_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self.apply_button.clicked.connect(self._emit_update)
        layout.addWidget(self.apply_button)
        layout.addSpacing(13)
        line = QFrame()
        line.setFixedHeight(1)
        line.setStyleSheet("background: #E4ECF4; border: none;")
        layout.addWidget(line)
        layout.addSpacing(10)
        self.feedback = _label("", object_name="Feedback")
        layout.addWidget(self.feedback)
        layout.addStretch(1)
        delete_button = QPushButton("删除链路")
        delete_button.setObjectName("DangerButton")
        delete_button.setCursor(Qt.CursorShape.PointingHandCursor)
        delete_button.clicked.connect(lambda: self.deleteObjectRequested.emit("link", self.link_id))
        layout.addWidget(delete_button, 0, Qt.AlignmentFlag.AlignLeft)

    def _emit_update(self) -> None:
        self.updateLinkRequested.emit(
            self.link_id,
            {
                "enabled": self.enabled_check.isChecked(),
                "cost": self.cost_spin.value(),
                "mtu": self.mtu_spin.value(),
            },
        )

    def show_feedback(self, ok: bool, message: str) -> None:
        self.feedback.setStyleSheet(
            f"color: {'#0B8A76' if ok else '#C2413B'}; background: transparent; border: none; font-size: 11.5px; font-weight: 600;"
        )
        self.feedback.setText(message)


class PropertiesPanel(QFrame):
    updateDeviceRequested = Signal(str, object)
    updateInterfaceRequested = Signal(str, str, object)
    addRouteRequested = Signal(str)
    editRouteRequested = Signal(str, str)
    deleteRouteRequested = Signal(str)
    updateLinkRequested = Signal(str, object)
    deleteObjectRequested = Signal(str, str)

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("PropertiesPanel")
        self.setFixedWidth(276)
        self.setStyleSheet(
            "QFrame#PropertiesPanel { background: #FFFFFF; border: 1px solid #DFE7F0; border-radius: 13px; }"
        )
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)
        header = QWidget()
        header_layout = QHBoxLayout(header)
        header_layout.setContentsMargins(14, 11, 13, 10)
        header_layout.setSpacing(7)
        icon = QLabel()
        icon.setPixmap(svg_pixmap("settings", "#2563EB", 15, 1.8))
        icon.setStyleSheet("background: transparent;")
        header_layout.addWidget(icon)
        header_layout.addWidget(_label("属性配置", px=14.2, color="#132B43", weight=QFont.Weight.Bold))
        header_layout.addStretch(1)
        tag = QLabel("A03")
        tag.setFont(_font(10.0, QFont.Weight.Bold))
        tag.setStyleSheet("color: #2563EB; background: #EAF1FF; border-radius: 7px; padding: 2px 7px;")
        header_layout.addWidget(tag)
        outer.addWidget(header)
        divider = QFrame()
        divider.setFixedHeight(1)
        divider.setStyleSheet("background: #E7EEF5; border: none;")
        outer.addWidget(divider)

        self.stack = QStackedWidget()
        self.stack.setStyleSheet("QStackedWidget { background: transparent; border: none; }")
        self._empty = self._build_empty()
        self.stack.addWidget(self._empty)
        outer.addWidget(self.stack, 1)
        self._device_editor: DeviceEditor | None = None
        self._link_editor: LinkEditor | None = None
        self._project: Project | None = None

    def _build_empty(self) -> QWidget:
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(18, 22, 18, 18)
        layout.setSpacing(0)
        layout.addStretch(1)
        tile = QFrame()
        tile.setObjectName("EmptyIconTile")
        tile.setFixedSize(54, 54)
        tile_layout = QVBoxLayout(tile)
        tile_layout.setContentsMargins(0, 0, 0, 0)
        icon = QLabel()
        icon.setPixmap(svg_pixmap("cursor", "#2563EB", 25, 1.7))
        icon.setAlignment(Qt.AlignmentFlag.AlignCenter)
        icon.setStyleSheet("background: transparent;")
        tile_layout.addWidget(icon)
        layout.addWidget(tile, 0, Qt.AlignmentFlag.AlignHCenter)
        layout.addSpacing(13)
        title = _label("选择一个对象", px=15, color="#18334D", weight=QFont.Weight.Bold)
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(title)
        layout.addSpacing(7)
        desc = _label("在画布中单击设备或链路，在这里编辑名称、地址、接口、MTU 与静态路由。", px=11.8, color="#73879B")
        desc.setAlignment(Qt.AlignmentFlag.AlignCenter)
        desc.setMinimumWidth(215)
        layout.addWidget(desc, 0, Qt.AlignmentFlag.AlignHCenter)
        layout.addSpacing(15)
        tips = [
            ("01", "拖入设备，或点击左侧设备库快速添加"),
            ("02", "点击“连接端口”，再依次点选两台设备"),
            ("03", "选中节点后可用 Delete 键删除"),
        ]
        for number, text in tips:
            row = QHBoxLayout()
            row.setSpacing(7)
            badge = QLabel(number)
            badge.setFont(_font(9.6, QFont.Weight.Bold))
            badge.setAlignment(Qt.AlignmentFlag.AlignCenter)
            badge.setFixedSize(24, 20)
            badge.setStyleSheet("color: #2563EB; background: #EAF1FF; border-radius: 6px;")
            row.addWidget(badge, 0, Qt.AlignmentFlag.AlignTop)
            note = _label(text, px=11.4, color="#63788D")
            row.addWidget(note, 1)
            layout.addLayout(row)
            layout.addSpacing(7)
        layout.addStretch(2)
        return page

    def _clear_editor(self) -> None:
        while self.stack.count() > 1:
            widget = self.stack.widget(1)
            self.stack.removeWidget(widget)
            widget.deleteLater()
        self._device_editor = None
        self._link_editor = None

    def show_empty(self) -> None:
        self._clear_editor()
        self.stack.setCurrentWidget(self._empty)

    def _wrap_scroll(self, editor: QWidget) -> QScrollArea:
        area = QScrollArea()
        area.setObjectName("PropsScroll")
        area.setWidgetResizable(True)
        area.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        area.setFrameShape(QFrame.Shape.NoFrame)
        area.setStyleSheet("QScrollArea#PropsScroll { background:#FFFFFF; border:none; } QWidget#PropsContent { background:#FFFFFF; }")
        editor.setObjectName("PropsContent")
        area.setWidget(editor)
        return area

    def show_device(self, project: Project, device_id: str) -> DeviceEditor:
        self._clear_editor()
        self._project = project
        editor = DeviceEditor(project, device_id)
        editor.updateDeviceRequested.connect(self.updateDeviceRequested.emit)
        editor.updateInterfaceRequested.connect(self.updateInterfaceRequested.emit)
        editor.addRouteRequested.connect(self.addRouteRequested.emit)
        editor.editRouteRequested.connect(self.editRouteRequested.emit)
        editor.deleteRouteRequested.connect(self.deleteRouteRequested.emit)
        editor.deleteObjectRequested.connect(self.deleteObjectRequested.emit)
        scroll = self._wrap_scroll(editor)
        self.stack.addWidget(scroll)
        self.stack.setCurrentWidget(scroll)
        self._device_editor = editor
        self._link_editor = None
        return editor

    def show_link(self, project: Project, link_id: str) -> LinkEditor:
        self._clear_editor()
        self._project = project
        editor = LinkEditor(project, link_id)
        editor.updateLinkRequested.connect(self.updateLinkRequested.emit)
        editor.deleteObjectRequested.connect(self.deleteObjectRequested.emit)
        scroll = self._wrap_scroll(editor)
        self.stack.addWidget(scroll)
        self.stack.setCurrentWidget(scroll)
        self._link_editor = editor
        self._device_editor = None
        return editor

    @property
    def device_editor(self) -> DeviceEditor | None:
        return self._device_editor

    @property
    def link_editor(self) -> LinkEditor | None:
        return self._link_editor
