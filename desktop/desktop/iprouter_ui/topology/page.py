"""A02/A03 workspace: device palette, topology canvas, properties and local files."""

from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import QMimeData, QPoint, QPointF, QSize, Qt, QTimer, Signal
from PySide6.QtGui import QDrag, QFont, QIcon, QMouseEvent
from PySide6.QtWidgets import (
    QApplication,
    QFrame,
    QHBoxLayout,
    QLabel,
    QMessageBox,
    QPushButton,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)

from ..icons import device_pixmap, svg_pixmap
from .canvas import DEVICE_VISUALS, MIME_DEVICE_TYPE, TopologyCanvas
from .dialogs import ConfirmDeleteDialog, ConnectDialog, RouteDialog, ValidationDialog
from .model import (
    DEVICE_SPECS,
    SCHEMA_VERSION,
    Device,
    Link,
    Project,
    ProjectError,
    ProjectFileError,
    ValidationIssue,
    load_project_file,
    sample_project,
    save_project_file,
    validate_ipv4,
    validate_project,
)
from .properties import EDITOR_QSS, DeviceEditor, LinkEditor, PropertiesPanel


PAGE_QSS = """
QFrame#DevicePalette {
    background: #FFFFFF; border: 1px solid #DFE7F0; border-radius: 13px;
}
QFrame#CanvasCard {
    background: #F7FAFE; border: 1px solid #DFE7F0; border-radius: 13px;
}
QPushButton#ToolButton {
    background: #FFFFFF; color: #36536E; border: 1px solid #D8E3EE;
    border-radius: 8px; padding: 5px 10px; font-size: 11.7px; font-weight: 600;
}
QPushButton#ToolButton:hover { border-color: #93B4D4; background: #F8FBFF; }
QPushButton#ToolButton:pressed { background: #EAF2FB; }
QPushButton#ToolButton:disabled { color: #A8B5C4; border-color: #E6ECF3; }
QPushButton#ToolButton:checked {
    background: #DBEAFE; color: #1D4ED8; border-color: #93C5FD;
}
QPushButton#ToolbarPrimary {
    background: #2563EB; color: #FFFFFF; border: none; border-radius: 8px;
    padding: 6px 13px; font-size: 11.8px; font-weight: 700;
}
QPushButton#ToolbarPrimary:hover { background: #1D4ED8; }
QPushButton#ToolbarSoft {
    background: #ECF4FF; color: #1D4ED8; border: 1px solid #CFE2FF;
    border-radius: 8px; padding: 5px 11px; font-size: 11.7px; font-weight: 650;
}
QPushButton#ToolbarSoft:hover { background: #E0EEFF; }
"""


def _px_font(size: float, weight: QFont.Weight = QFont.Weight.Normal) -> QFont:
    font = QFont("Microsoft YaHei UI")
    font.setPixelSize(int(round(size)))
    font.setWeight(weight)
    return font


def _text_label(text: str, size: float = 12, color: str = "#40566E", weight: QFont.Weight = QFont.Weight.Normal) -> QLabel:
    label = QLabel(text)
    label.setFont(_px_font(size, weight))
    label.setStyleSheet(f"color: {color}; background: transparent; border: none;")
    return label


class DevicePaletteButton(QPushButton):
    """A paletted device source supporting both click-to-add and drag-to-canvas."""

    def __init__(self, device_type: str, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.device_type = device_type
        spec = DEVICE_SPECS[device_type]
        visual = DEVICE_VISUALS[device_type]
        self._press_position: QPoint | None = None
        self.setObjectName("PaletteItem")
        self.setCursor(Qt.CursorShape.OpenHandCursor)
        self.setFixedHeight(42)
        self.setText(f"{spec['label']}  ·  {spec['ports']} 口")
        self.setIcon(QIcon(device_pixmap(device_type, 22)))
        self.setIconSize(QSize(22, 22))
        self.setToolTip(f"拖入画布或单击添加{spec['label']}。初始提供 {spec['ports']} 个接口。")
        self.setStyleSheet(
            f"""
            QPushButton#PaletteItem {{
                text-align: left; padding: 0 8px 0 9px; color: #24445F;
                background: {visual['tint']}; border: 1px solid {visual['tint']};
                border-radius: 9px; font-size: 11.5px; font-weight: 600;
            }}
            QPushButton#PaletteItem:hover {{ border-color: {visual['accent']}; }}
            QPushButton#PaletteItem:pressed {{ background: #FFFFFF; border-color: {visual['accent']}; }}
            """
        )

    def mousePressEvent(self, event: QMouseEvent) -> None:  # noqa: N802
        if event.button() == Qt.MouseButton.LeftButton:
            self._press_position = event.position().toPoint()
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event: QMouseEvent) -> None:  # noqa: N802
        if (
            self._press_position is not None
            and event.buttons() & Qt.MouseButton.LeftButton
            and (event.position().toPoint() - self._press_position).manhattanLength() >= QApplication.startDragDistance()
        ):
            self._press_position = None
            self.setDown(False)
            drag = QDrag(self)
            mime = QMimeData()
            mime.setData(MIME_DEVICE_TYPE, self.device_type.encode("utf-8"))
            drag.setMimeData(mime)
            drag.exec(Qt.DropAction.CopyAction)
            return
        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event: QMouseEvent) -> None:  # noqa: N802
        self._press_position = None
        self.setCursor(Qt.CursorShape.OpenHandCursor)
        super().mouseReleaseEvent(event)


class TopologyPage(QWidget):
    documentChanged = Signal(object)
    dirtyChanged = Signal(bool)
    statusMessage = Signal(str)
    saveRequested = Signal()
    openRequested = Signal()
    sampleRequested = Signal()

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("TopologyPage")
        self.setStyleSheet(EDITOR_QSS + PAGE_QSS)
        self.project: Project = Project()
        self.path: Path | None = None
        self.dirty: bool = False
        self._selected: tuple[str, str] | None = None
        self._selected_interface_id: str | None = None
        self._build_ui()
        self._connect_signals()
        self.canvas.rebuild(self.project)
        self._on_selection(None)

    # ------------------------------------------------------------------ UI
    def _build_ui(self) -> None:
        root = QVBoxLayout(self)
        root.setContentsMargins(22, 18, 22, 18)
        root.setSpacing(0)

        # Header.
        header = QHBoxLayout()
        header.setSpacing(0)
        title_col = QVBoxLayout()
        title_col.setSpacing(0)
        eyebrow = QHBoxLayout()
        eyebrow.setSpacing(7)
        bar = QFrame()
        bar.setFixedSize(4, 13)
        bar.setStyleSheet("background: #2563EB; border-radius: 2px;")
        eyebrow.addWidget(bar)
        eyebrow.addWidget(_text_label("MODULE 02 / TOPOLOGY  ·  A02 + A03", 10.2, "#2563EB", QFont.Weight.Bold))
        eyebrow.addStretch(1)
        title_col.addLayout(eyebrow)
        title_col.addSpacing(5)
        title_col.addWidget(_text_label("拓扑编辑", 26, "#11283E", QFont.Weight.Bold))
        title_col.addSpacing(3)
        title_col.addWidget(_text_label("搭建拓扑、配置设备与接口；本地修改以 UTF-8 JSON 保存，不连接后端、不产生协议判定。", 12.2, "#6A8096"))
        header.addLayout(title_col)
        header.addStretch(1)
        badge = QLabel("●  本地配置  ·  JSON v1.0")
        badge.setFont(_px_font(11.3, QFont.Weight.DemiBold))
        badge.setStyleSheet(
            "color: #1D5E92; background: #EAF4FC; border: 1px solid #D5E7F5;"
            " border-radius: 10px; padding: 6px 11px;"
        )
        self.header_badge = badge
        header.addWidget(badge, 0, Qt.AlignmentFlag.AlignTop)
        root.addLayout(header)
        root.addSpacing(12)

        # Toolbar.
        toolbar = QFrame()
        toolbar.setObjectName("EditorToolbar")
        toolbar.setStyleSheet(
            "QFrame#EditorToolbar { background: #FFFFFF; border: 1px solid #DFE7F0; border-radius: 11px; }"
        )
        tb = QHBoxLayout(toolbar)
        tb.setContentsMargins(8, 6, 8, 6)
        tb.setSpacing(6)
        self.connect_button = QPushButton("连接端口")
        self.connect_button.setObjectName("ToolButton")
        self.connect_button.setCheckable(True)
        self.connect_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self.connect_button.setToolTip("开启后依次点选两台设备；默认使用首个空闲接口，也可在弹窗中手动指定。Esc 取消。")
        tb.addWidget(self.connect_button)
        self.fit_button = QPushButton("适应画布")
        self.fit_button.setObjectName("ToolButton")
        self.fit_button.setCursor(Qt.CursorShape.PointingHandCursor)
        tb.addWidget(self.fit_button)
        self.zoom_out_button = QPushButton("−")
        self.zoom_out_button.setObjectName("ToolButton")
        self.zoom_out_button.setFixedWidth(29)
        self.zoom_out_button.setToolTip("缩小画布（Ctrl+滚轮）")
        tb.addWidget(self.zoom_out_button)
        self.zoom_in_button = QPushButton("＋")
        self.zoom_in_button.setObjectName("ToolButton")
        self.zoom_in_button.setFixedWidth(29)
        self.zoom_in_button.setToolTip("放大画布（Ctrl+滚轮）")
        tb.addWidget(self.zoom_in_button)
        self.zoom_label = _text_label("100%", 10.8, "#73899E", QFont.Weight.DemiBold)
        self.zoom_label.setFixedWidth(43)
        self.zoom_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        tb.addWidget(self.zoom_label)
        tb.addStretch(1)
        self.check_button = QPushButton("检查配置")
        self.check_button.setObjectName("ToolButton")
        self.check_button.setCursor(Qt.CursorShape.PointingHandCursor)
        tb.addWidget(self.check_button)
        self.sample_button = QPushButton("六节点示例")
        self.sample_button.setObjectName("ToolbarSoft")
        self.sample_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self.sample_button.setToolTip("载入可编辑的六节点示例副本；不会覆盖示例文件。")
        tb.addWidget(self.sample_button)
        self.open_button = QPushButton("打开 JSON")
        self.open_button.setObjectName("ToolbarSoft")
        self.open_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self.open_button.setToolTip("打开本地拓扑 JSON 文件；当前未保存的修改会先询问。")
        tb.addWidget(self.open_button)
        self.save_button = QPushButton("保存 JSON")
        self.save_button.setObjectName("ToolbarPrimary")
        self.save_button.setCursor(Qt.CursorShape.PointingHandCursor)
        tb.addWidget(self.save_button)
        root.addWidget(toolbar)
        root.addSpacing(10)

        # Three working panes: device library / canvas / property editor.
        body = QHBoxLayout()
        body.setSpacing(10)
        palette = QFrame()
        palette.setObjectName("DevicePalette")
        palette.setFixedWidth(140)
        p_layout = QVBoxLayout(palette)
        p_layout.setContentsMargins(9, 11, 9, 10)
        p_layout.setSpacing(0)
        p_head = QHBoxLayout()
        p_head.setSpacing(6)
        icon = QLabel()
        icon.setPixmap(svg_pixmap("topology", "#2563EB", 16, 1.85))
        icon.setStyleSheet("background: transparent; border: none;")
        p_head.addWidget(icon)
        p_head.addWidget(_text_label("设备库", 14.2, "#132B43", QFont.Weight.Bold))
        p_head.addStretch(1)
        p_layout.addLayout(p_head)
        p_layout.addSpacing(3)
        p_layout.addWidget(_text_label("拖入画布，或单击添加", 10.3, "#7C92A8"))
        p_layout.addSpacing(10)
        self.palette_buttons: dict[str, DevicePaletteButton] = {}
        for device_type in ("pc", "router", "switch", "server", "firewall"):
            button = DevicePaletteButton(device_type)
            button.clicked.connect(lambda checked=False, kind=device_type: self._on_palette_click(kind))
            p_layout.addWidget(button)
            p_layout.addSpacing(6)
            self.palette_buttons[device_type] = button
        p_layout.addStretch(1)
        tip = QLabel("布局可自由拖动\n设备 ID 保持稳定\nDelete 删除选中对象")
        tip.setFont(_px_font(10.0))
        tip.setStyleSheet("color: #8B9EB2; background: transparent; border: none; line-height: 150%;")
        p_layout.addWidget(tip)
        body.addWidget(palette)

        self.canvas_card = QFrame()
        self.canvas_card.setObjectName("CanvasCard")
        self.canvas_card.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        canvas_layout = QVBoxLayout(self.canvas_card)
        canvas_layout.setContentsMargins(1, 1, 1, 1)
        canvas_layout.setSpacing(0)
        self.canvas = TopologyCanvas()
        canvas_layout.addWidget(self.canvas, 1)
        footer = QFrame()
        footer.setObjectName("CanvasFooter")
        footer.setStyleSheet(
            "QFrame#CanvasFooter { background: #FFFFFF; border: none; border-top: 1px solid #E3EBF3;"
            " border-bottom-left-radius: 12px; border-bottom-right-radius: 12px; }"
        )
        f_layout = QHBoxLayout(footer)
        f_layout.setContentsMargins(11, 7, 11, 7)
        f_layout.setSpacing(7)
        dot = QLabel("●")
        dot.setFont(_px_font(9.5, QFont.Weight.Bold))
        dot.setStyleSheet("color: #22A06B; background: transparent; border: none;")
        f_layout.addWidget(dot)
        self.canvas_status = _text_label("空白画布 · 从左侧拖入设备开始", 10.8, "#5D748C")
        self.canvas_status.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)
        f_layout.addWidget(self.canvas_status, 1)
        f_layout.addWidget(_text_label("Ctrl + 滚轮缩放", 10.2, "#93A5B6"))
        canvas_layout.addWidget(footer)
        body.addWidget(self.canvas_card, 1)

        self.properties = PropertiesPanel()
        body.addWidget(self.properties)
        root.addLayout(body, 1)

    def _connect_signals(self) -> None:
        self.canvas.selectionChanged.connect(self._on_selection)
        self.canvas.deviceDropRequested.connect(self._on_device_drop)
        self.canvas.deviceMoved.connect(self._on_device_moved)
        self.canvas.deleteRequested.connect(self.delete_selected)
        self.canvas.connectionRequested.connect(self._on_connection_requested)
        self.canvas.connectModeCancelled.connect(lambda: self.connect_button.setChecked(False))
        self.canvas.zoomChanged.connect(lambda value: self.zoom_label.setText(f"{round(value * 100)}%"))
        self.connect_button.toggled.connect(self._on_connect_toggled)
        self.fit_button.clicked.connect(self.canvas.fit_content)
        self.zoom_in_button.clicked.connect(lambda: self.canvas.zoom_by(1.14))
        self.zoom_out_button.clicked.connect(lambda: self.canvas.zoom_by(1 / 1.14))
        self.check_button.clicked.connect(self.show_configuration_check)
        self.sample_button.clicked.connect(self.sampleRequested.emit)
        self.open_button.clicked.connect(self.openRequested.emit)
        self.save_button.clicked.connect(self.saveRequested.emit)
        self.properties.updateDeviceRequested.connect(self._on_update_device)
        self.properties.updateInterfaceRequested.connect(self._on_update_interface)
        self.properties.addRouteRequested.connect(self._on_add_route)
        self.properties.editRouteRequested.connect(self._on_edit_route)
        self.properties.deleteRouteRequested.connect(self._on_delete_route)
        self.properties.updateLinkRequested.connect(self._on_update_link)
        self.properties.deleteObjectRequested.connect(self.delete_object)

    # ------------------------------------------------------- document state
    @property
    def selected(self) -> tuple[str, str] | None:
        return self._selected

    def _emit_document(self) -> None:
        self.documentChanged.emit(self.project)

    def _set_dirty(self, value: bool) -> None:
        value = bool(value)
        if self.dirty != value:
            self.dirty = value
            self.dirtyChanged.emit(self.dirty)

    def _commit(self, message: str, *, select: tuple[str, str] | None | str = "keep") -> None:
        if select != "keep":
            self._selected = select  # type: ignore[assignment]
        self.canvas.rebuild(self.project, self._selected)
        self._set_dirty(True)
        self._emit_document()
        self.statusMessage.emit(message)

    def new_project(self) -> None:
        self.connect_button.setChecked(False)
        self.project = Project()
        self.path = None
        self._selected = None
        self._selected_interface_id = None
        self.canvas.rebuild(self.project)
        self.canvas.fit_content()
        QTimer.singleShot(0, self.canvas.fit_content)
        self._set_dirty(False)
        self._emit_document()
        self.statusMessage.emit("已新建空白拓扑 · 从左侧拖入设备开始配置")

    def load_demo(self) -> None:
        """Load the six-node teaching case as an unsaved, editable copy."""
        self.connect_button.setChecked(False)
        self.project = sample_project()
        self.path = None
        self._selected = None
        self._selected_interface_id = None
        self.canvas.rebuild(self.project)
        self.canvas.fit_content()
        QTimer.singleShot(0, self.canvas.fit_content)
        self._set_dirty(True)
        self._emit_document()
        self.statusMessage.emit("已载入六节点示例副本 · 可自由编辑，保存时由你选择 JSON 文件位置")

    def load_from_file(self, path: str | Path) -> Project:
        project = load_project_file(path)
        self.connect_button.setChecked(False)
        self.project = project
        self.path = Path(path).resolve()
        self._selected = None
        self._selected_interface_id = None
        self.canvas.rebuild(project)
        self.canvas.fit_content()
        QTimer.singleShot(0, self.canvas.fit_content)
        self._set_dirty(False)
        self._emit_document()
        self.statusMessage.emit(f"已打开 {project.name} · {len(project.devices)} 台设备 / {len(project.links)} 条链路")
        return project

    def save_to_file(self, path: str | Path, *, mark_saved: bool = True, update_name: bool = False) -> Path:
        target = Path(path)
        old_name = self.project.name
        if update_name:
            self.project.name = target.stem or old_name
        try:
            saved = save_project_file(self.project, target)
        except Exception:
            self.project.name = old_name
            raise
        if mark_saved:
            self.path = saved.resolve()
            self._set_dirty(False)
            self._emit_document()
            self.statusMessage.emit(f"已保存到 {saved.name} · {len(self.project.devices)} 台设备 / {len(self.project.links)} 条链路")
        return saved

    def export_to_file(self, path: str | Path) -> Path:
        saved = save_project_file(self.project, path)
        self.statusMessage.emit(f"已导出配置副本 {saved.name}")
        return saved

    def configuration_issues(self) -> list[ValidationIssue]:
        return validate_project(self.project)

    def show_configuration_check(self) -> None:
        issues = self.configuration_issues()
        dialog = ValidationDialog(self.project, issues, self)
        dialog.exec()
        if dialog.selected_issue is not None:
            self.locate_issue(dialog.selected_issue)

    def locate_issue(self, issue: ValidationIssue) -> None:
        if not issue.target_id:
            return
        if issue.target_type in ("device", "interface"):
            targets = [("device", issue.target_id)]
        elif issue.target_type == "link":
            targets = [("link", issue.target_id)]
        elif issue.target_type == "route":
            route = next((item for item in self.project.routes if item.route_id == issue.target_id), None)
            targets = [("device", route.device_id)] if route is not None else []
        else:
            targets = []
        if targets:
            self.select_object(*targets[0])

    def select_object(self, kind: str, object_id: str) -> bool:
        if kind == "device":
            item = self.canvas.node_items.get(object_id)
        elif kind == "link":
            item = self.canvas.link_items.get(object_id)
        else:
            return False
        if item is None:
            return False
        self.canvas.scene().clearSelection()
        item.setSelected(True)
        self.canvas.ensureVisible(item, 50, 50)
        self.canvas.setFocus()
        return True

    # ----------------------------------------------------------- selection
    def _on_selection(self, key: tuple[str, str] | None) -> None:
        previous = self._selected
        self._selected = key
        if key != previous:
            self._selected_interface_id = None
        if key is None:
            self.properties.show_empty()
            self._set_canvas_status("画布就绪 · 拖动设备调整布局，单击对象编辑属性")
            return
        kind, object_id = key
        try:
            if kind == "device":
                device = self.project.device(object_id)
                editor = self.properties.show_device(self.project, object_id)
                if self._selected_interface_id:
                    index = editor.interface_combo.findData(self._selected_interface_id) if hasattr(editor, "interface_combo") else -1
                    if index >= 0:
                        editor.interface_combo.setCurrentIndex(index)
                ip_count = sum(1 for iface in device.interfaces if iface.ip)
                self._set_canvas_status(f"已选择设备 {device.name} · {len(device.interfaces)} 个接口，其中 {ip_count} 个已编址")
            elif kind == "link":
                link = self.project.link(object_id)
                a, b = self.project.device(link.device_a), self.project.device(link.device_b)
                self.properties.show_link(self.project, object_id)
                self._set_canvas_status(f"已选择链路 {a.name} ⟷ {b.name} · 代价 {link.cost}")
        except ProjectError:
            self.properties.show_empty()

    def _set_canvas_status(self, text: str) -> None:
        self.canvas_status.setText(text)

    # -------------------------------------------------------- add / delete
    def _auto_position(self) -> tuple[float, float]:
        center = self.canvas.mapToScene(self.canvas.viewport().rect().center())
        index = len(self.project.devices)
        return (center.x() + (index % 4) * 18 - 18, center.y() + (index % 3) * 14 - 12)

    def add_device(
        self,
        device_type: str,
        *,
        pos: tuple[float, float] | None = None,
        name: str | None = None,
    ) -> Device:
        if pos is None:
            pos = self._auto_position()
        device = self.project.add_device(device_type, pos=(float(pos[0]), float(pos[1])), name=name)
        self._selected = ("device", device.device_id)
        self._commit(f"已添加 {device.name} · {DEVICE_SPECS[device_type]['label']} · {len(device.interfaces)} 个接口")
        return device

    def _on_palette_click(self, device_type: str) -> None:
        try:
            self.add_device(device_type)
        except ProjectError as exc:
            self._warn("无法添加设备", str(exc))

    def _on_device_drop(self, device_type: str, point: QPointF) -> None:
        if device_type not in DEVICE_SPECS:
            return
        pos = (max(68.0, point.x()), max(56.0, point.y()))
        try:
            self.add_device(device_type, pos=pos)
        except ProjectError as exc:
            self._warn("无法添加设备", str(exc))

    def _on_device_moved(self, device_id: str) -> None:
        if self.project.device(device_id).device_id not in self.project.layout:
            return
        self._set_dirty(True)
        self._emit_document()
        name = self.project.device(device_id).name
        self.statusMessage.emit(f"已移动 {name} · 仅更新布局坐标，设备与接口 ID 保持不变")

    def delete_selected(self) -> None:
        if self._selected is not None:
            self.delete_object(*self._selected)

    def delete_object(self, kind: str, object_id: str, *, confirm: bool = True) -> bool:
        try:
            if kind == "device":
                device = self.project.device(object_id)
                linked = sum(1 for link in self.project.links if object_id in (link.device_a, link.device_b))
                routes = len(self.project.routes_for(object_id))
                msg = f"将删除 {device.name}，并同步移除与它相连的 {linked} 条链路"
                if routes:
                    msg += f"及 {routes} 条关联静态路由"
                msg += "。此编辑尚未保存，可重新创建。"
                label = device.name
            elif kind == "link":
                link = self.project.link(object_id)
                label = f"{self.project.device(link.device_a).name} ⟷ {self.project.device(link.device_b).name}"
                msg = f"将删除 {label} 之间的物理链路，两端接口会立即释放为空闲。"
            else:
                return False
        except ProjectError as exc:
            self.statusMessage.emit(str(exc))
            return False
        if confirm:
            dialog = ConfirmDeleteDialog(f"删除{'设备' if kind == 'device' else '链路'}", msg, self)
            if dialog.exec() != ConfirmDeleteDialog.DialogCode.Accepted:
                return False
        if kind == "device":
            self.project.remove_device(object_id)
        else:
            self.project.remove_link(object_id)
        self._selected = None
        self._selected_interface_id = None
        self._commit(f"已删除{('设备 ' + label) if kind == 'device' else '链路 ' + label}", select=None)
        return True

    # --------------------------------------------------------- connections
    def _on_connect_toggled(self, checked: bool) -> None:
        self.canvas.set_connect_mode(checked)
        if checked:
            self.connect_button.setText("取消连接")
            self._set_canvas_status("连接模式 · 依次点击两台设备；系统会自动选择空闲接口，也可在弹窗中指定")
            self.statusMessage.emit("连接模式已开启 · 依次点击两台设备，Esc 可取消")
        else:
            self.connect_button.setText("连接端口")
            if self._selected is None:
                self._set_canvas_status("画布就绪 · 拖动设备调整布局，单击对象编辑属性")

    def connect_devices(
        self,
        device_a: str,
        device_b: str,
        interface_a: str | None = None,
        interface_b: str | None = None,
    ) -> Link:
        link = self.project.add_link(device_a, device_b, interface_a, interface_b)
        a, b = self.project.device(device_a), self.project.device(device_b)

        def endpoint(device: Device, interface_id: str) -> str:
            return f"{device.name} · {self.project.interface(device.device_id, interface_id).name}"

        endpoint_a = endpoint(a, link.interface_a)
        endpoint_b = endpoint(b, link.interface_b)
        self._selected = ("link", link.link_id)
        self._commit(f"已创建链路：{endpoint_a} ⟷ {endpoint_b}")
        return link

    def _on_connection_requested(self, source_id: str, target_id: str) -> None:
        try:
            free_a = self.project._free_interfaces(source_id)
            free_b = self.project._free_interfaces(target_id)
            if not free_a or not free_b:
                lacking = self.project.device(source_id if not free_a else target_id)
                self._warn("无法创建链路", f"{lacking.name} 没有空闲接口。请先删除一条旧链路，或重新添加设备。")
                self.connect_button.setChecked(False)
                return
            dialog = ConnectDialog(self.project, source_id, target_id, self)
            if dialog.exec() != ConnectDialog.DialogCode.Accepted:
                return
            self.connect_devices(source_id, target_id, dialog.source_interface_id, dialog.target_interface_id)
            self.connect_button.setChecked(False)
        except ProjectError as exc:
            self._warn("无法创建链路", str(exc))

    # ------------------------------------------------------------ mutations
    def _editor_feedback(self, ok: bool, message: str) -> None:
        editor: DeviceEditor | LinkEditor | None = self.properties.device_editor or self.properties.link_editor
        if editor is not None:
            editor.show_feedback(ok, message)

    def _on_update_device(self, device_id: str, payload: dict) -> None:
        try:
            try:
                gateway = payload.get("gateway")
                if gateway is not None and str(gateway).strip():
                    validate_ipv4(str(gateway), "默认网关")
                self.project.set_device_name(device_id, str(payload["name"]))
                self.project.set_device_enabled(device_id, bool(payload["enabled"]))
                if gateway is not None:
                    self.project.set_gateway(device_id, str(gateway))
            except ProjectError as exc:
                self._editor_feedback(False, str(exc))
                self.statusMessage.emit(f"未应用：{exc}")
                return
            self._commit(f"已应用 {payload['name']} 的设备属性")
            self._editor_feedback(True, "✓ 已写入本地项目")
        except Exception as exc:  # defensive: keep UI responsive on unexpected input
            self._editor_feedback(False, str(exc))

    def _on_update_interface(self, device_id: str, interface_id: str, payload: dict) -> None:
        try:
            self.project.update_interface(
                device_id,
                interface_id,
                name=payload["name"],
                mac=payload["mac"],
                ip=payload["ip"],
                prefix_length=payload["prefix_length"],
                mtu=payload["mtu"],
                enabled=payload["enabled"],
            )
        except ProjectError as exc:
            self._editor_feedback(False, str(exc))
            self.statusMessage.emit(f"接口属性未应用：{exc}")
            return
        self._selected_interface_id = interface_id
        name = self.project.device(device_id).name
        port = self.project.interface(device_id, interface_id).name
        self._commit(f"已更新 {name} · {port} 的接口属性")
        self._editor_feedback(True, "✓ 接口参数已写入本地项目")

    def _on_update_link(self, link_id: str, payload: dict) -> None:
        try:
            self.project.update_link(
                link_id,
                enabled=payload["enabled"],
                cost=payload["cost"],
                mtu=payload["mtu"],
            )
        except ProjectError as exc:
            self._editor_feedback(False, str(exc))
            self.statusMessage.emit(f"链路属性未应用：{exc}")
            return
        self._commit(f"已更新链路 {link_id} · 启停、代价与两端 MTU")
        self._editor_feedback(True, "✓ 已同步写入两端接口")

    def _on_add_route(self, device_id: str) -> None:
        dialog = RouteDialog(self.project, device_id, parent=self)
        if dialog.exec() != RouteDialog.DialogCode.Accepted:
            return
        try:
            self.project.add_route(device_id, **dialog.values())
        except ProjectError as exc:
            self._warn("无法添加静态路由", str(exc))
            return
        self._selected_interface_id = None
        self._commit(f"已添加静态路由到 {self.project.device(device_id).name} · 仅保存本地配置")
        self._editor_feedback(True, "✓ 已添加静态路由配置")

    def _on_edit_route(self, device_id: str, route_id: str) -> None:
        try:
            route = self.project.route(route_id)
        except ProjectError as exc:
            self._warn("无法编辑静态路由", str(exc))
            return
        dialog = RouteDialog(self.project, device_id, route=route, parent=self)
        if dialog.exec() != RouteDialog.DialogCode.Accepted:
            return
        try:
            self.project.update_route(route_id, **dialog.values())
        except ProjectError as exc:
            self._warn("无法更新静态路由", str(exc))
            return
        self._selected_interface_id = None
        self._commit(f"已更新 {self.project.device(device_id).name} 的静态路由配置")
        self._editor_feedback(True, "✓ 路由配置已更新")

    def _on_delete_route(self, route_id: str) -> None:
        try:
            route = self.project.route(route_id)
            device_id = route.device_id
            label = route.prefix_text()
            self.project.remove_route(route_id)
        except ProjectError as exc:
            self._editor_feedback(False, str(exc))
            return
        self._selected_interface_id = None
        self._commit(f"已删除静态路由 {label}")
        self._editor_feedback(True, "✓ 已删除该静态路由配置")

    def _warn(self, title: str, text: str) -> None:
        self.statusMessage.emit(text)
        QMessageBox.warning(self, title, text)
