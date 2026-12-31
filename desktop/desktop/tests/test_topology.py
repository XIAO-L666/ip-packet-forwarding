"""A02/A03 model and workspace tests: local editing only, never protocol simulation."""

from __future__ import annotations

import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

DESKTOP = Path(__file__).resolve().parents[1]
if str(DESKTOP) not in sys.path:
    sys.path.insert(0, str(DESKTOP))

from PySide6.QtCore import Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication

from iprouter_ui.main_window import MainWindow
from iprouter_ui.topology import (
    Project,
    ProjectError,
    ProjectFileError,
    load_project_file,
    sample_project,
    save_project_file,
    validate_project,
)
from iprouter_ui.topology.page import TopologyPage


class TopologyModelTests(unittest.TestCase):
    def test_sample_is_valid_editable_copy_with_six_node_path(self) -> None:
        project = sample_project()
        self.assertEqual(len(project.devices), 6)
        self.assertEqual(len(project.links), 5)
        self.assertEqual(len(project.routes), 2)
        self.assertEqual(set(project.layout), {d.device_id for d in project.devices})
        self.assertEqual(validate_project(project), [])
        self.assertIsNot(project, sample_project())

    def test_json_roundtrip_preserves_configuration_and_layout(self) -> None:
        project = sample_project()
        with tempfile.TemporaryDirectory() as tmp:
            target = save_project_file(project, Path(tmp) / "六节点用例")
            self.assertEqual(target.suffix, ".json")
            raw = target.read_text(encoding="utf-8")
            self.assertIn("双路由器通信", raw)
            self.assertEqual(json.loads(raw)["schema_version"], "1.0")
            loaded = load_project_file(target)
            self.assertEqual(loaded.to_dict(), project.to_dict())

    def test_invalid_files_and_blocking_errors_fail_closed(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            broken = Path(tmp) / "broken.json"
            broken.write_text("{ not json", encoding="utf-8")
            with self.assertRaises(ProjectFileError):
                load_project_file(broken)

            invalid = sample_project()
            invalid.device("r1").interfaces[0].mtu = 10
            with self.assertRaises(ProjectError):
                save_project_file(invalid, Path(tmp) / "must-not-write.json")
            self.assertFalse((Path(tmp) / "must-not-write.json").exists())

            raw = json.loads(json.dumps(sample_project().to_dict()))
            raw["topology"]["devices"][0]["interfaces"][0]["mtu"] = 10
            invalid_file = Path(tmp) / "invalid.json"
            invalid_file.write_text(json.dumps(raw, ensure_ascii=False), encoding="utf-8")
            with self.assertRaises(ProjectFileError):
                load_project_file(invalid_file)

    def test_add_device_port_occupancy_and_cascade_delete(self) -> None:
        project = Project()
        pc = project.add_device("pc", device_id="pc1", name="PC1", pos=(10, 20))
        router = project.add_device("router", device_id="r1", name="R1", pos=(200, 20))
        self.assertEqual(len(pc.interfaces), 1)
        self.assertEqual(len(router.interfaces), 4)
        self.assertEqual(project.layout["pc1"], {"x": 10.0, "y": 20.0})
        with self.assertRaises(ProjectError):
            project.add_device("switch", name="pc1")

        link = project.add_link("pc1", "r1")
        self.assertEqual(link.interface_a, "if-pc1-1")
        self.assertEqual(link.interface_b, "if-r1-1")
        with self.assertRaises(ProjectError):
            project.add_link("r1", "r1")

        project.add_route("r1", "192.168.3.0", 24, "192.168.1.1", "if-r1-1")
        project.remove_device("r1")
        self.assertEqual(project.links, [])
        self.assertEqual(project.routes, [])
        self.assertNotIn("r1", project.layout)
        self.assertEqual([item.device_id for item in project.devices], ["pc1"])

    def test_interface_and_link_updates_are_validated_before_write(self) -> None:
        project = Project()
        pc = project.add_device("pc", device_id="pc1", name="PC1")
        router = project.add_device("router", device_id="r1", name="R1")
        iface = pc.interfaces[0]
        with self.assertRaises(ProjectError):
            project.update_interface(pc.device_id, iface.interface_id, ip="not-an-ip")
        with self.assertRaises(ProjectError):
            project.update_interface(pc.device_id, iface.interface_id, name="  ")
        project.update_interface(
            pc.device_id, iface.interface_id, ip="192.168.1.2", prefix_length=24, mtu=1500
        )
        self.assertEqual((iface.ip, iface.prefix_length), ("192.168.1.2", 24))

        link = project.add_link(pc.device_id, router.device_id, cost=1, )
        project.update_link(link.link_id, cost=5, mtu=576)
        self.assertEqual(link.cost, 5)
        self.assertEqual(project.interface(pc.device_id, link.interface_a).mtu, 576)
        self.assertEqual(project.interface(router.device_id, link.interface_b).mtu, 576)
        with self.assertRaises(ProjectError):
            project.update_link(link.link_id, cost=0)
        with self.assertRaises(ProjectError):
            project.update_link(link.link_id, mtu=67)
        self.assertEqual(link.cost, 5)
        self.assertEqual(project.interface(pc.device_id, link.interface_a).mtu, 576)
        self.assertEqual(project.interface(router.device_id, link.interface_b).mtu, 576)

        project.remove_link(link.link_id)
        replacement = project.add_link(pc.device_id, router.device_id)
        self.assertEqual(replacement.interface_a, "if-pc1-1")
        self.assertEqual(replacement.interface_b, "if-r1-1")

    def test_validation_reports_duplicate_ip_and_bad_link_cost(self) -> None:
        project = sample_project()
        project.device("pc1").interfaces[0].ip = "192.168.1.1"
        project.links[0].cost = 0
        issues = validate_project(project)
        codes = {issue.code for issue in issues if issue.level == "error"}
        self.assertIn("ERR_DUPLICATE_IP", codes)
        self.assertIn("ERR_LINK_COST", codes)
        self.assertEqual(issues[0].level, "error")


class TopologyWorkspaceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self) -> None:
        self.window = MainWindow()
        self.window.show()
        QTest.qWait(40)

    def tearDown(self) -> None:
        self.window.pages.topology._set_dirty(False)
        self.window.close()
        self.window.deleteLater()
        QApplication.processEvents()

    def _open_editor(self) -> TopologyPage:
        self.window.navigate("topology")
        QTest.qWait(30)
        return self.window.pages.topology

    def test_real_editor_opens_and_inspector_auto_folds_then_restores(self) -> None:
        w = self.window
        page = self._open_editor()
        self.assertIsInstance(page, TopologyPage)
        self.assertIs(w.pages.current_page(), page)
        self.assertTrue(w._inspector_auto_hidden)
        self.assertFalse(w._inspector_visible)
        self.assertTrue(w.inspector.isHidden())
        self.assertFalse(w.act_toggle_inspector.isChecked())
        self.assertFalse(w.pages.verticalScrollBar().isVisible())
        # The shell inspector folds for editing, but its context remains current.
        self.assertEqual(w.inspector._page_title.text(), "拓扑编辑")
        self.assertIn("拓扑编辑可用", w.inspector._phase_title.text())

        w.navigate("home")
        QTest.qWait(20)
        self.assertFalse(w._inspector_auto_hidden)
        self.assertTrue(w._inspector_visible)
        self.assertTrue(w.act_toggle_inspector.isChecked())
        self.assertFalse(w.inspector.isHidden())

    def test_manual_inspector_override_is_respected(self) -> None:
        w = self.window
        self._open_editor()
        w.act_toggle_inspector.trigger()
        QTest.qWait(20)
        self.assertTrue(w._inspector_visible)
        self.assertFalse(w._inspector_auto_hidden)
        w.navigate("home")
        QTest.qWait(20)
        self.assertTrue(w._inspector_visible)

    def test_sample_loads_into_canvas_as_dirty_editable_copy(self) -> None:
        w = self.window
        page = self._open_editor()
        w._on_load_sample()
        QTest.qWait(40)
        self.assertEqual(len(page.project.devices), 6)
        self.assertEqual(len(page.canvas.node_items), 6)
        self.assertEqual(len(page.canvas.link_items), 5)
        self.assertTrue(page.dirty)
        self.assertIsNone(page.path)
        self.assertIn("● 未保存", w.header.project_label.text())
        self.assertIn("● 未保存", w.windowTitle())
        self.assertEqual(w.inspector._project_value.text(), "双路由器通信 · 六节点示例")
        self.assertIn("已载入六节点示例副本", w.status_label.text())
        # Still no backend, even when a topology is present.
        self.assertIn("未连接", w._status_right.text())
        self.assertFalse(w.act_start.isEnabled())
        self.assertGreaterEqual(page.canvas.zoom, 1.0)

    def test_add_connect_configure_and_cascade_delete(self) -> None:
        page = self._open_editor()
        messages: list[str] = []
        page.statusMessage.connect(messages.append)
        pc = page.add_device("pc", pos=(100, 100))
        self.assertEqual(len(page.canvas.node_items), 1)
        self.assertTrue(page.dirty)
        self.assertEqual(page.selected, ("device", pc.device_id))
        self.assertIsNotNone(page.properties.device_editor)

        router = page.add_device("router", pos=(300, 100))
        link = page.connect_devices(pc.device_id, router.device_id)
        self.assertEqual(len(page.canvas.link_items), 1)
        self.assertEqual(page.selected, ("link", link.link_id))
        self.assertTrue(any("已创建链路" in message for message in messages))
        self.assertEqual(page.canvas_status.text().count("已选择链路"), 1)

        pc_iface = pc.interfaces[0]
        page.select_object("device", pc.device_id)
        page._on_update_interface(
            pc.device_id,
            pc_iface.interface_id,
            {
                "name": pc_iface.name,
                "mac": pc_iface.mac,
                "ip": "192.168.10.2",
                "prefix_length": 24,
                "mtu": 1500,
                "enabled": True,
            },
        )
        self.assertEqual(pc_iface.ip, "192.168.10.2")
        self.assertTrue(page.dirty)

        page._on_update_interface(
            pc.device_id,
            pc_iface.interface_id,
            {
                "name": pc_iface.name,
                "mac": pc_iface.mac,
                "ip": "999.1.1.1",
                "prefix_length": 24,
                "mtu": 1500,
                "enabled": True,
            },
        )
        self.assertEqual(pc_iface.ip, "192.168.10.2")
        self.assertTrue(any("接口属性未应用" in message for message in messages))

        self.assertTrue(page.delete_object("device", pc.device_id, confirm=False))
        self.assertEqual([d.device_id for d in page.project.devices], [router.device_id])
        self.assertEqual(page.project.links, [])
        self.assertEqual(list(page.canvas.node_items), [router.device_id])
        self.assertIsNone(page.selected)

    def test_update_link_syncs_both_interfaces(self) -> None:
        page = self._open_editor()
        page.load_demo()
        link = page.project.link("link-03")
        page._on_update_link("link-03", {"enabled": True, "cost": 7, "mtu": 576})
        self.assertEqual(link.cost, 7)
        self.assertEqual(page.project.interface("r1", link.interface_a).mtu, 576)
        self.assertEqual(page.project.interface("r2", link.interface_b).mtu, 576)
        self.assertEqual(page.configuration_issues(), [])

    def test_save_reload_export_roundtrip(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            page = self._open_editor()
            page.load_demo()
            page._on_update_link("link-03", {"enabled": True, "cost": 3, "mtu": 576})
            saved = page.save_to_file(Path(tmp) / "已配置用例.json", update_name=True)
            self.assertTrue(saved.exists())
            self.assertFalse(page.dirty)
            self.assertEqual(page.project.name, "已配置用例")
            self.assertNotIn("● 未保存", self.window.header.project_label.text())

            payload = json.loads(saved.read_text(encoding="utf-8"))
            self.assertEqual(payload["schema_version"], "1.0")
            self.assertEqual(payload["name"], "已配置用例")
            self.assertEqual(payload["topology"]["devices"][2]["interfaces"][1]["mtu"], 576)
            self.assertNotIn("protocol_result", payload)

            page.new_project()
            self.assertEqual(page.project.devices, [])
            self.assertFalse(page.dirty)
            page.load_from_file(saved)
            self.assertEqual(len(page.project.devices), 6)
            self.assertEqual(len(page.project.links), 5)
            link = page.project.link("link-03")
            self.assertEqual(page.project.interface("r1", link.interface_a).mtu, 576)
            self.assertEqual(page.project.interface("r2", link.interface_b).mtu, 576)
            self.assertFalse(page.dirty)
            self.assertEqual(page.path, saved.resolve())

            exported = page.export_to_file(Path(tmp) / "副本.json")
            self.assertEqual(exported.read_bytes(), saved.read_bytes())
            self.assertEqual(page.path, saved.resolve())
            self.assertFalse(page.dirty)

    def test_dialog_file_actions_handle_success_and_bad_input(self) -> None:
        w = self.window
        page = self._open_editor()
        w._on_load_sample()
        QTest.qWait(20)
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "window-saved.json"
            with patch("iprouter_ui.main_window.QFileDialog.getSaveFileName", return_value=(str(target), "")):
                self.assertTrue(w._on_save_as())
            self.assertTrue(target.exists())
            self.assertFalse(page.dirty)
            self.assertEqual(page.path, target.resolve())
            self.assertEqual(w.windowTitle(), f"{target.stem}  ·  {w.APP_TITLE}")
            page._set_dirty(True)
            self.assertTrue(w._on_save())
            self.assertFalse(page.dirty)

            bad = Path(tmp) / "bad.json"
            bad.write_text("{ bad", encoding="utf-8")
            with patch("iprouter_ui.main_window.QFileDialog.getOpenFileName", return_value=(str(bad), "")), patch(
                "iprouter_ui.main_window.QMessageBox.critical"
            ) as critical:
                w._on_open_case()
            critical.assert_called_once()
            self.assertEqual(len(page.project.devices), 6)
            self.assertIn("打开失败", w.status_label.text())

    def test_edit_modes_and_workspace_close_guard_do_not_fake_results(self) -> None:
        w = self.window
        page = self._open_editor()
        page.load_demo()
        w.header.mode_switch._buttons["exercise"].click()
        QApplication.processEvents()
        self.assertEqual(w._mode, "习题模式")
        # Mode remains a shell-level hint; no grading result is fabricated.
        self.assertEqual(page.selected, None)
        self.assertFalse(any("得分" in label.text() for label in page.findChildren(type(w.status_label))))
        self.assertTrue(page.dirty)


if __name__ == "__main__":
    unittest.main(verbosity=2)
