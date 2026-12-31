"""Application window: menus, navigation, workspace, inspector and status bar."""

from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtGui import QAction, QKeySequence
from PySide6.QtWidgets import (
    QApplication,
    QFileDialog,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QMessageBox,
    QStatusBar,
    QVBoxLayout,
    QWidget,
)

from .content import PAGE_META
from .topology import ProjectError, ProjectFileError
from .widgets.common import make_label
from .widgets.dialogs import AboutDialog, QuickStartDialog
from .widgets.header import TopHeader
from .widgets.inspector import InspectorPanel
from .widgets.pages import ContentArea
from .widgets.sidebar import NavigationSidebar


class MainWindow(QMainWindow):
    APP_TITLE = "IP 分组转发与路由过程演示组件"
    APP_VERSION = "v0.4.0"

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.setWindowTitle(f"{self.APP_TITLE}  ·  桌面交互工作台")
        self.setMinimumSize(1180, 740)
        self.resize(1440, 900)
        self.setObjectName("AppRoot")

        self._current_key = "home"
        self._mode = "演示模式"
        self._project_name = "未命名项目"
        self._sidebar_visible = True
        self._inspector_visible = True
        self._inspector_auto_hidden = False
        self._projection_mode = False
        self._projection_previous: tuple[bool, bool] | None = None
        self._build_ui()
        self._build_menus()
        self._build_statusbar()
        self._connect_signals()
        self.navigate("home")
        self._refresh_project_summary()

    # ------------------------------------------------------------------ UI
    def _build_ui(self) -> None:
        root = QWidget()
        root.setObjectName("AppRoot")
        outer = QVBoxLayout(root)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)

        self.header = TopHeader()
        outer.addWidget(self.header)
        body = QHBoxLayout()
        body.setContentsMargins(0, 0, 0, 0)
        body.setSpacing(0)
        self.sidebar = NavigationSidebar()
        self.pages = ContentArea()
        self.inspector = InspectorPanel()
        body.addWidget(self.sidebar)
        body.addWidget(self.pages, 1)
        body.addWidget(self.inspector)
        outer.addLayout(body, 1)
        self.setCentralWidget(root)

    def _action(
        self,
        text: str,
        *,
        shortcut: str | None = None,
        enabled: bool = True,
        checkable: bool = False,
        checked: bool = False,
        tip: str = "",
        object_name: str = "",
    ) -> QAction:
        action = QAction(text, self)
        if shortcut:
            action.setShortcut(QKeySequence(shortcut))
        action.setEnabled(enabled)
        action.setCheckable(checkable)
        if checkable:
            action.setChecked(checked)
        if tip:
            action.setToolTip(tip)
            action.setStatusTip(tip)
        if object_name:
            action.setObjectName(object_name)
        return action

    def _build_menus(self) -> None:
        menu_bar = self.menuBar()
        menu_bar.setNativeMenuBar(False)

        # 文件
        file_menu = menu_bar.addMenu("文件(&F)")
        self.act_new = self._action(
            "新建拓扑",
            shortcut="Ctrl+N",
            tip="创建一个新的空白拓扑（如有未保存修改将先询问）",
            object_name="actionNewTopology",
        )
        self.act_open = self._action(
            "打开拓扑…", shortcut="Ctrl+O",
            tip="从本地 JSON 文件打开拓扑",
            object_name="actionOpenTopology",
        )
        self.act_save = self._action(
            "保存", shortcut="Ctrl+S", tip="保存到当前 JSON 文件",
            object_name="actionSaveTopology",
        )
        self.act_save_as = self._action(
            "另存为…", shortcut="Ctrl+Shift+S", tip="将当前拓扑保存为新的 JSON 文件",
            object_name="actionSaveTopologyAs",
        )
        self.act_export = self._action(
            "导出配置副本…", shortcut="Ctrl+Shift+E", tip="导出当前拓扑配置副本，不改变正在编辑的文件",
            object_name="actionExportTopology",
        )
        self.act_quit = self._action("退出", shortcut="Ctrl+Q", tip="退出桌面应用", object_name="actionQuit")
        file_menu.addAction(self.act_new)
        file_menu.addSeparator()
        file_menu.addAction(self.act_open)
        file_menu.addAction(self.act_save)
        file_menu.addAction(self.act_save_as)
        file_menu.addAction(self.act_export)
        file_menu.addSeparator()
        file_menu.addAction(self.act_quit)

        # 编辑
        edit_menu = menu_bar.addMenu("编辑(&E)")
        self.act_undo = self._action("撤销", shortcut="Ctrl+Z", enabled=False, tip="拓扑编辑载入后启用")
        self.act_redo = self._action("重做", shortcut="Ctrl+Y", enabled=False, tip="拓扑编辑载入后启用")
        self.act_copy = self._action("复制", shortcut="Ctrl+C", enabled=False, tip="画布或报文内容选中后启用")
        self.act_paste = self._action("粘贴", shortcut="Ctrl+V", enabled=False, tip="画布或报文内容选中后启用")
        self.act_preferences = self._action(
            "首选项…", shortcut="Ctrl+,", tip="打开设置入口；配置项待接入",
            object_name="actionPreferences",
        )
        edit_menu.addAction(self.act_undo)
        edit_menu.addAction(self.act_redo)
        edit_menu.addSeparator()
        edit_menu.addAction(self.act_copy)
        edit_menu.addAction(self.act_paste)
        edit_menu.addSeparator()
        edit_menu.addAction(self.act_preferences)

        # 视图
        view_menu = menu_bar.addMenu("视图(&V)")
        self.act_toggle_sidebar = self._action(
            "显示导航栏", shortcut="Ctrl+B", checkable=True, checked=True,
            tip="显示或隐藏左侧导航栏", object_name="actionToggleSidebar",
        )
        self.act_toggle_inspector = self._action(
            "显示上下文检查器", shortcut="Ctrl+I", checkable=True, checked=True,
            tip="显示或隐藏右侧上下文检查器", object_name="actionToggleInspector",
        )
        self.act_restore_layout = self._action(
            "恢复默认布局", shortcut="Ctrl+Shift+L", tip="重新显示导航栏与上下文检查器",
            object_name="actionRestoreLayout",
        )
        self.act_fullscreen = self._action(
            "全屏显示", shortcut="F11", checkable=True, tip="切换全屏显示（F11）",
            object_name="actionFullscreen",
        )
        view_menu.addAction(self.act_toggle_sidebar)
        view_menu.addAction(self.act_toggle_inspector)
        view_menu.addSeparator()
        view_menu.addAction(self.act_restore_layout)
        view_menu.addAction(self.act_fullscreen)

        # 推演
        run_menu = menu_bar.addMenu("推演(&R)")
        self.act_start = self._action(
            "开始推演", shortcut="F5", enabled=False, tip="待接入 D06 推演接口与 C/B 规则模块"
        )
        self.act_step = self._action(
            "单步执行", shortcut="F10", enabled=False, tip="待接入 D06 单步接口与 B/C 事件流"
        )
        self.act_reset = self._action(
            "重置推演", shortcut="Ctrl+R", enabled=False, tip="待接入会话控制接口"
        )
        run_menu.addAction(self.act_start)
        run_menu.addAction(self.act_step)
        run_menu.addSeparator()
        run_menu.addAction(self.act_reset)

        # 帮助
        help_menu = menu_bar.addMenu("帮助(&H)")
        self.act_quick_start = self._action(
            "快速开始", shortcut="F1", tip="查看当前壳层能做什么、下一步接什么",
            object_name="actionQuickStart",
        )
        self.act_about = self._action(
            "关于", tip="查看版本、技术栈与工程约定", object_name="actionAbout"
        )
        help_menu.addAction(self.act_quick_start)
        help_menu.addSeparator()
        help_menu.addAction(self.act_about)

    def _build_statusbar(self) -> None:
        bar = QStatusBar()
        bar.setObjectName("AppStatusBar")
        bar.setSizeGripEnabled(False)
        self.setStatusBar(bar)
        self.status_label = make_label("●  界面壳层已就绪", 11.5, "#C3D7E7")
        bar.addWidget(self.status_label, 1)
        self._status_right = make_label("演示模式   ·   本地服务未连接", 11.5, "#9FB8CD")
        bar.addPermanentWidget(self._status_right)
        separator = QLabel("│")
        separator.setStyleSheet("color: #35546F; background: transparent; padding: 0 5px;")
        bar.addPermanentWidget(separator)
        bar.addPermanentWidget(make_label(self.APP_VERSION, 11.5, "#D4E2EF"))

    def _connect_signals(self) -> None:
        self.sidebar.navigateRequested.connect(self.navigate)
        self.header.toggleSidebarRequested.connect(self._toggle_sidebar)
        self.header.toggleInspectorRequested.connect(self._toggle_inspector)
        self.header.modeChanged.connect(self._on_mode_changed)
        self.header.projectionRequested.connect(self._apply_projection_mode)
        self.pages.home.newTopologyRequested.connect(self._on_new_topology)
        self.pages.home.openCaseRequested.connect(self._on_open_case)
        self.pages.home.moduleRequested.connect(self.navigate)
        self.pages.topology.documentChanged.connect(self._on_document_changed)
        self.pages.topology.dirtyChanged.connect(self._refresh_project_summary)
        self.pages.topology.statusMessage.connect(self._set_status)
        self.pages.topology.saveRequested.connect(self._on_save)
        self.pages.topology.openRequested.connect(self._on_open_case)
        self.pages.topology.sampleRequested.connect(self._on_load_sample)
        self.pages.protocol.statusMessage.connect(self._set_status)
        self.pages.timeline.statusMessage.connect(self._set_status)
        self.pages.exercise.statusMessage.connect(self._set_status)
        self.act_new.triggered.connect(self._on_new_topology)
        self.act_open.triggered.connect(self._on_open_case)
        self.act_save.triggered.connect(self._on_save)
        self.act_save_as.triggered.connect(self._on_save_as)
        self.act_export.triggered.connect(self._on_export)
        self.act_quit.triggered.connect(QApplication.instance().quit)
        self.act_preferences.triggered.connect(lambda: self.navigate("settings"))
        self.act_toggle_sidebar.toggled.connect(self._apply_sidebar_visibility)
        self.act_toggle_inspector.toggled.connect(self._apply_inspector_visibility)
        self.act_restore_layout.triggered.connect(self._restore_layout)
        self.act_fullscreen.toggled.connect(self._apply_fullscreen)
        self.act_quick_start.triggered.connect(self.show_quick_start)
        self.act_about.triggered.connect(self.show_about)

    # ------------------------------------------------------------- actions
    def navigate(self, key: str) -> None:
        if key not in PAGE_META:
            return
        previous = self._current_key
        if not self._projection_mode:
            if key == "topology" and not previous == "topology":
                # The editor has its own properties dock. Fold the shell inspector
                # automatically to keep the canvas usable; a manual toggle wins.
                if self._inspector_visible:
                    self._apply_inspector_visibility(False, automatic=True)
                    self._inspector_auto_hidden = True
                    self.act_toggle_inspector.blockSignals(True)
                    self.act_toggle_inspector.setChecked(False)
                    self.act_toggle_inspector.blockSignals(False)
            elif previous == "topology" and key != "topology" and self._inspector_auto_hidden:
                self._apply_inspector_visibility(True, automatic=True)
                self.act_toggle_inspector.blockSignals(True)
                self.act_toggle_inspector.setChecked(True)
                self.act_toggle_inspector.blockSignals(False)
                self._inspector_auto_hidden = False
        self._current_key = key
        self.pages.set_current(key)
        self.header.set_page_name(PAGE_META[key]["title"])
        self.sidebar.set_active(key)
        self.inspector.set_context(key, self._mode)
        statuses = {
            "home": "●  工作台  ·  拓扑编辑可用；A05–A07 为离线样式样例",
            "topology": "●  当前页面：拓扑编辑  ·  A02 / A03 本地编辑可用；协议推演仍待接入",
            "protocol": "●  当前页面：协议推演  ·  A05 离线报文样式可用；真实报文待 C/B/D 事件",
            "timeline": "●  当前页面：报文与回放  ·  A06 离线回放样式可用；真实事件待 D05/B/C",
            "exercise": "●  当前页面：习题模式  ·  A07 离线样式可用；真实判分待 D07",
            "settings": "●  当前页面：设置  ·  设置入口已就绪，配置项待接入",
        }
        self._set_status(statuses.get(key, f"●  当前页面：{PAGE_META[key]['title']}"))

    def _set_status(self, text: str) -> None:
        self.status_label.setText(text)

    def _refresh_right_status(self) -> None:
        self._status_right.setText(f"{self._mode}   ·   本地服务未连接")

    def _on_new_topology(self) -> None:
        if not self._confirm_discard_changes("新建拓扑"):
            return
        self.navigate("topology")
        self.pages.topology.new_project()

    def _on_open_case(self) -> None:
        start = self.pages.topology.path.parent if self.pages.topology.path else Path.cwd() / "examples"
        if not start.is_dir():
            start = Path.cwd()
        filename, _ = QFileDialog.getOpenFileName(
            self, "打开拓扑 JSON", str(start), "拓扑 JSON (*.json);;所有文件 (*.*)"
        )
        if not filename:
            return
        if not self._confirm_discard_changes("打开其他拓扑"):
            return
        self.navigate("topology")
        try:
            self.pages.topology.load_from_file(filename)
        except (ProjectError, ProjectFileError, OSError) as exc:
            QMessageBox.critical(self, "无法打开拓扑", f"文件未被载入：\n{exc}")
            self._set_status("●  打开失败  ·  当前项目未被修改，请检查 JSON 文件")

    # --------------------------------------------------------- project I/O
    def _project_default_stem(self) -> str:
        name = (self.pages.topology.project.name or "").strip()
        if not name or name == "未命名项目":
            return "未命名拓扑"
        cleaned = "".join("_" if ch in '<>:"/\\|?*' else ch for ch in name).strip(". ")
        return cleaned or "未命名拓扑"

    def _on_document_changed(self, project) -> None:
        self._project_name = project.name
        self._refresh_project_summary()

    def _refresh_project_summary(self, *_args) -> None:
        page = self.pages.topology
        name = page.project.name or "未命名拓扑"
        self._project_name = name
        marker = "  ● 未保存" if page.dirty else ""
        self.header.set_project_name(f"{name}{marker}")
        self.inspector.set_project_name(name)
        self.setWindowTitle(f"{name}{marker}  ·  {self.APP_TITLE}")

    def _on_save(self) -> bool:
        path = self.pages.topology.path
        if path is None:
            return self._on_save_as()
        try:
            self.pages.topology.save_to_file(path)
        except (ProjectError, ProjectFileError, OSError) as exc:
            QMessageBox.critical(self, "保存失败", f"无法写入拓扑文件：\n{exc}")
            self._set_status("●  保存失败  ·  请检查文件路径、权限或磁盘空间")
            return False
        return True

    def _on_save_as(self) -> bool:
        page = self.pages.topology
        if page.path is not None:
            folder = page.path.parent
        else:
            docs = Path.home() / "Documents"
            folder = docs if docs.is_dir() else Path.cwd()
        suggested = page.path.name if page.path else f"{self._project_default_stem()}.json"
        filename, _ = QFileDialog.getSaveFileName(
            self, "保存拓扑 JSON", str(folder / suggested), "拓扑 JSON (*.json)"
        )
        if not filename:
            return False
        target = Path(filename)
        if target.suffix.lower() != ".json":
            target = target.with_suffix(".json")
        try:
            page.save_to_file(target, update_name=True)
        except (ProjectError, ProjectFileError, OSError) as exc:
            QMessageBox.critical(self, "保存失败", f"无法写入拓扑文件：\n{exc}")
            self._set_status("●  保存失败  ·  请检查文件路径、权限或磁盘空间")
            return False
        return True

    def _on_export(self) -> None:
        page = self.pages.topology
        if page.path is not None:
            folder = page.path.parent
        else:
            docs = Path.home() / "Documents"
            folder = docs if docs.is_dir() else Path.cwd()
        suggested = f"{self._project_default_stem()}_config_export.json"
        filename, _ = QFileDialog.getSaveFileName(
            self, "导出拓扑配置副本", str(folder / suggested), "拓扑 JSON (*.json)"
        )
        if not filename:
            return
        target = Path(filename)
        if target.suffix.lower() != ".json":
            target = target.with_suffix(".json")
        try:
            page.export_to_file(target)
        except (ProjectError, ProjectFileError, OSError) as exc:
            QMessageBox.critical(self, "导出失败", f"无法写入导出文件：\n{exc}")
            self._set_status("●  导出失败  ·  请检查导出路径与权限")

    def _on_load_sample(self) -> None:
        if not self._confirm_discard_changes("载入六节点示例"):
            return
        self.navigate("topology")
        self.pages.topology.load_demo()

    def _confirm_discard_changes(self, action: str) -> bool:
        page = self.pages.topology
        if not page.dirty:
            return True
        box = QMessageBox(self)
        box.setIcon(QMessageBox.Icon.Warning)
        box.setWindowTitle("有未保存的拓扑修改")
        box.setText(f"“{page.project.name}”有尚未保存的本地修改。")
        box.setInformativeText(f"在“{action}”之前，要保存这些修改吗？")
        save_button = box.addButton("保存并继续", QMessageBox.ButtonRole.AcceptRole)
        discard_button = box.addButton("不保存并继续", QMessageBox.ButtonRole.DestructiveRole)
        box.addButton("取消", QMessageBox.ButtonRole.RejectRole)
        box.setDefaultButton(save_button)
        box.exec()
        clicked = box.clickedButton()
        if clicked is save_button:
            return self._on_save()
        return clicked is discard_button

    def _on_mode_changed(self, mode: str) -> None:
        self._mode = mode
        self.inspector.set_mode(mode)
        self._refresh_right_status()
        self._set_status(f"●  已切换至{mode}  ·  当前只更新界面提示，不代替后端会话")

    def _apply_projection_mode(self, active: bool) -> None:
        """Focus canvas: hide both side panels, then restore the exact state."""

        if active == self._projection_mode:
            return
        if active:
            self._projection_previous = (self._sidebar_visible, self._inspector_visible)
            self._projection_mode = True
            self._sidebar_visible = False
            self._inspector_visible = False
            self.sidebar.setVisible(False)
            self.inspector.setVisible(False)
        else:
            previous = self._projection_previous or (True, True)
            self._projection_mode = False
            self._sidebar_visible, self._inspector_visible = previous
            self.sidebar.setVisible(self._sidebar_visible)
            self.inspector.setVisible(self._inspector_visible)
            self._projection_previous = None
        for action, checked in (
            (self.act_toggle_sidebar, self._sidebar_visible),
            (self.act_toggle_inspector, self._inspector_visible),
        ):
            action.blockSignals(True)
            action.setChecked(checked)
            action.setEnabled(not active)
            action.blockSignals(False)
        self.header.set_projection_active(active)
        if active:
            self._set_status("●  已进入投屏聚焦  ·  两侧栏已收起；按 Esc 或再次点击“退出投屏”返回")
        else:
            self._set_status("●  已退出投屏聚焦  ·  已恢复进入前的侧栏状态")

    def _toggle_sidebar(self) -> None:
        if self._projection_mode:
            self._apply_projection_mode(False)
            return
        self._apply_sidebar_visibility(not self._sidebar_visible)
        self.act_toggle_sidebar.blockSignals(True)
        self.act_toggle_sidebar.setChecked(self._sidebar_visible)
        self.act_toggle_sidebar.blockSignals(False)

    def _apply_sidebar_visibility(self, visible: bool) -> None:
        self._sidebar_visible = visible
        self.sidebar.setVisible(visible)
        self._set_status(f"●  已{'显示' if visible else '隐藏'}左侧导航栏  ·  Ctrl+B 可切换")

    def _toggle_inspector(self) -> None:
        if self._projection_mode:
            self._apply_projection_mode(False)
            return
        self._inspector_auto_hidden = False
        self._apply_inspector_visibility(not self._inspector_visible)
        self.act_toggle_inspector.blockSignals(True)
        self.act_toggle_inspector.setChecked(self._inspector_visible)
        self.act_toggle_inspector.blockSignals(False)

    def _apply_inspector_visibility(self, visible: bool, *, automatic: bool = False) -> None:
        if not automatic:
            self._inspector_auto_hidden = False
        self._inspector_visible = visible
        self.inspector.setVisible(visible)
        self._set_status(f"●  已{'显示' if visible else '隐藏'}右侧上下文检查器  ·  Ctrl+I 可切换")

    def _restore_layout(self) -> None:
        if self._projection_mode:
            self._apply_projection_mode(False)
        self._inspector_auto_hidden = False
        for action, attr in (
            (self.act_toggle_sidebar, "_sidebar_visible"),
            (self.act_toggle_inspector, "_inspector_visible"),
        ):
            action.blockSignals(True)
            action.setChecked(True)
            action.blockSignals(False)
            setattr(self, attr, True)
        self.sidebar.setVisible(True)
        self.inspector.setVisible(True)
        if self.isFullScreen():
            self.act_fullscreen.blockSignals(True)
            self.act_fullscreen.setChecked(False)
            self.act_fullscreen.blockSignals(False)
            self.showNormal()
        self._set_status("●  已恢复默认布局  ·  导航栏与上下文检查器均已显示")

    def _apply_fullscreen(self, checked: bool) -> None:
        if checked:
            self.showFullScreen()
            self._set_status("●  已进入全屏显示  ·  按 F11 或 Esc 退出")
        else:
            self.showNormal()
            self._set_status("●  已退出全屏显示")

    def show_quick_start(self) -> None:
        dialog = QuickStartDialog(self)
        if dialog.exec() == QuickStartDialog.DialogCode.Accepted and dialog.open_topology:
            self.navigate("topology")

    def show_about(self) -> None:
        AboutDialog(self).exec()

    # ------------------------------------------------------------ lifecycle
    def keyPressEvent(self, event) -> None:  # noqa: N802
        if event.key() == Qt.Key.Key_Escape and self._projection_mode:
            self._apply_projection_mode(False)
            event.accept()
            return
        if event.key() == Qt.Key.Key_Escape and self.isFullScreen():
            self.act_fullscreen.setChecked(False)
            event.accept()
            return
        super().keyPressEvent(event)

    def closeEvent(self, event) -> None:  # noqa: N802
        if not self._confirm_discard_changes("退出应用"):
            event.ignore()
            return
        event.accept()
