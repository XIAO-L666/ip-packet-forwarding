"""Offscreen smoke tests for the desktop shell (no backend required)."""

from __future__ import annotations

import os
import sys
import unittest
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

DESKTOP = Path(__file__).resolve().parents[1]
if str(DESKTOP) not in sys.path:
    sys.path.insert(0, str(DESKTOP))

from PySide6.QtCore import Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QPushButton

from iprouter_ui.content import NAV_ITEMS, PAGE_META
from iprouter_ui.main_window import MainWindow
from iprouter_ui.widgets.dialogs import AboutDialog, QuickStartDialog
from iprouter_ui.widgets.pages import ModuleCard


class ShellTestCase(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self) -> None:
        self.window = MainWindow()
        self.window.show()
        QTest.qWait(30)

    def tearDown(self) -> None:
        # Tests exercise real editing code; closing a dirty editor is intentionally guarded.
        self.window.pages.topology._set_dirty(False)
        self.window.close()
        QApplication.processEvents()

    # ------------------------------------------------------------ structure
    def test_window_shell_and_initial_state(self) -> None:
        w = self.window
        self.assertEqual(w.size().width(), 1440)
        self.assertEqual(w.size().height(), 900)
        self.assertIn("IP 分组转发与路由过程演示组件", w.windowTitle())
        self.assertEqual(w.centralWidget().objectName(), "AppRoot")
        self.assertEqual(w.sidebar.width(), 236)
        self.assertEqual(w.inspector.width(), 288)
        self.assertEqual(w._current_key, "home")
        self.assertTrue(w.pages.current_page() is w.pages.home)
        self.assertEqual(w.header.page_label.text(), "工作台")
        self.assertEqual(w.sidebar.active_key(), "home")
        self.assertEqual(len(w.pages.findChildren(ModuleCard)), 4)
        self.assertEqual([act.text() for act in w.menuBar().actions()],
                         ["文件(&F)", "编辑(&E)", "视图(&V)", "推演(&R)", "帮助(&H)"])

    def test_menu_items_shortcuts_and_honest_enable_states(self) -> None:
        w = self.window
        self.assertEqual(w.act_new.shortcut().toString(), "Ctrl+N")
        self.assertEqual(w.act_quit.shortcut().toString(), "Ctrl+Q")
        self.assertEqual(w.act_toggle_sidebar.shortcut().toString(), "Ctrl+B")
        self.assertEqual(w.act_toggle_inspector.shortcut().toString(), "Ctrl+I")
        self.assertEqual(w.act_fullscreen.shortcut().toString(), "F11")
        self.assertEqual(w.act_quick_start.shortcut().toString(), "F1")
        self.assertEqual(w.act_preferences.shortcut().toString(), "Ctrl+,")
        # Wired shell and local file actions are enabled; engine actions remain disabled.
        for action in (
            w.act_new, w.act_open, w.act_save, w.act_save_as, w.act_export,
            w.act_quit, w.act_restore_layout, w.act_about,
        ):
            self.assertTrue(action.isEnabled())
        for action in (
            w.act_undo, w.act_redo, w.act_copy, w.act_paste,
            w.act_start, w.act_step, w.act_reset,
        ):
            self.assertFalse(action.isEnabled(), action.text())

    def test_service_state_is_explicitly_disconnected(self) -> None:
        w = self.window
        self.assertEqual(w.header._service_text.text(), "本地服务未连接")
        self.assertEqual(w.inspector._service_value.text(), "●  未连接")
        self.assertIn("未连接", w._status_right.text())
        sidebar_labels = [label.text() for label in w.sidebar.findChildren(type(w._status_right))]
        self.assertTrue(any("未连接" in text for text in sidebar_labels))
        self.assertFalse(any("已连接" in text for text in sidebar_labels))

    # ------------------------------------------------------------ navigation
    def test_sidebar_navigates_every_page_and_syncs_context(self) -> None:
        w = self.window
        for item in NAV_ITEMS:
            key = item["key"]
            with self.subTest(key=key):
                button = w.sidebar._buttons[key]
                QTest.mouseClick(button, Qt.MouseButton.LeftButton)
                QApplication.processEvents()
                self.assertEqual(w._current_key, key)
                self.assertEqual(w.sidebar.active_key(), key)
                self.assertTrue(w.pages.current_page() is w.pages._pages[key])
                self.assertEqual(w.header.page_label.text(), PAGE_META[key]["title"])
                self.assertEqual(w.inspector._page_title.text(), PAGE_META[key]["title"])
                self.assertIn(PAGE_META[key]["title"], w.status_label.text())

    def test_dashboard_module_card_click_opens_topology(self) -> None:
        w = self.window
        cards = w.pages.home.findChildren(ModuleCard)
        first = cards[0]
        QTest.mouseClick(first, Qt.MouseButton.LeftButton, pos=first.rect().center())
        QApplication.processEvents()
        self.assertEqual(w._current_key, "topology")
        self.assertEqual(w.header.page_label.text(), "拓扑编辑")

    def test_header_mode_switch_updates_context_but_not_protocol_data(self) -> None:
        w = self.window
        w.header.mode_switch._buttons["exercise"].click()
        QApplication.processEvents()
        self.assertEqual(w._mode, "习题模式")
        self.assertEqual(w.inspector._mode_value.text(), "习题模式")
        self.assertEqual(w.pages.current_page(), w.pages.home)
        self.assertIn("当前只更新界面提示", w.status_label.text())
        self.assertIn("习题模式", w._status_right.text())
        w.header.mode_switch._buttons["demo"].click()
        QApplication.processEvents()
        self.assertEqual(w._mode, "演示模式")
        self.assertEqual(w.inspector._mode_value.text(), "演示模式")

    # ---------------------------------------------------------- view actions
    def test_panel_toggles_and_restore_default_layout(self) -> None:
        w = self.window
        w.header.sidebar_button.click()
        QApplication.processEvents()
        self.assertFalse(w._sidebar_visible)
        self.assertTrue(w.sidebar.isHidden())
        self.assertFalse(w.act_toggle_sidebar.isChecked())
        w.header.inspector_button.click()
        QApplication.processEvents()
        self.assertFalse(w._inspector_visible)
        self.assertTrue(w.inspector.isHidden())
        self.assertFalse(w.act_toggle_inspector.isChecked())
        w.act_restore_layout.trigger()
        QApplication.processEvents()
        self.assertTrue(w._sidebar_visible)
        self.assertTrue(w._inspector_visible)
        self.assertTrue(w.act_toggle_sidebar.isChecked())
        self.assertTrue(w.act_toggle_inspector.isChecked())
        self.assertFalse(w.sidebar.isHidden())
        self.assertFalse(w.inspector.isHidden())

    def test_new_topology_creates_clean_editable_project(self) -> None:
        w = self.window
        w.act_new.trigger()
        QApplication.processEvents()
        self.assertEqual(w._current_key, "topology")
        self.assertEqual(w._project_name, "未命名项目")
        self.assertEqual(w.header.project_label.text(), "未命名项目")
        self.assertEqual(w.inspector._project_value.text(), "未命名项目")
        self.assertTrue(w.pages.current_page() is w.pages.topology)
        self.assertFalse(w.pages.topology.dirty)
        self.assertEqual(w.pages.topology.project.devices, [])
        self.assertIn("已新建空白拓扑", w.status_label.text())

    def test_preferences_opens_settings_placeholder(self) -> None:
        w = self.window
        w.act_preferences.trigger()
        QApplication.processEvents()
        self.assertEqual(w._current_key, "settings")
        labels = " ".join(label.text() for label in w.pages._pages["settings"].findChildren(type(w.status_label)))
        self.assertIn("设置中心将在这里接入", labels)
        self.assertIn("本轮只保留页面入口", labels)
        inspector_labels = " ".join(label.text() for label in w.inspector.findChildren(type(w.status_label)))
        self.assertIn("当前阶段 · 设置入口已就绪", inspector_labels)
        self.assertIn("主题、服务端点与本地持久化", inspector_labels)

    # ---------------------------------------------------------------- dialogs
    def test_quick_start_dialog_actions(self) -> None:
        dialog = QuickStartDialog(self.window)
        self.assertIn("快速开始", dialog.windowTitle())
        self.assertFalse(dialog.open_topology)
        enter = next(button for button in dialog.findChildren(QPushButton) if button.text() == "开始编辑拓扑")
        enter.click()
        self.assertEqual(dialog.result(), QuickStartDialog.DialogCode.Accepted)
        self.assertTrue(dialog.open_topology)
        dialog.deleteLater()

    def test_about_dialog_has_version_and_honest_scope(self) -> None:
        dialog = AboutDialog(self.window)
        labels = [label.text() for label in dialog.findChildren(type(self.window.status_label))]
        joined = "\n".join(labels)
        self.assertIn("v0.4.0", joined)
        self.assertIn("PySide6 6.8.3", joined)
        self.assertIn("协议与判分待后端", joined)
        dialog.deleteLater()

    def test_responsive_home_adapts_without_clipping_gameplan(self) -> None:
        w = self.window
        w.resize(1240, 760)
        QApplication.processEvents()
        QTest.qWait(30)
        self.assertFalse(w.pages.home.illustration.isVisible())
        for card in w.pages.home.findChildren(ModuleCard):
            self.assertTrue(card._compact)
            self.assertLessEqual(card._title.sizeHint().width(), card._title.width())
            self.assertTrue(card._small_arrow.isHidden())
        w.resize(1440, 900)
        QApplication.processEvents()
        QTest.qWait(30)
        self.assertTrue(w.pages.home.illustration.isVisible())
        for card in w.pages.home.findChildren(ModuleCard):
            self.assertFalse(card._compact)


if __name__ == "__main__":
    unittest.main(verbosity=2)
