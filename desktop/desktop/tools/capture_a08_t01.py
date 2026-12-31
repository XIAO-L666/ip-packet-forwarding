"""A08 / T01 formal regression: edit a six-node copy and prove reload equality.

Run from the repository root on Windows:
    .venv\\Scripts\\python.exe desktop\\tools\\capture_a08_t01.py

The script drives the real Qt main window, keeps every artifact under
desktop/evidence/A08_T01, and never overwrites the teaching template.
It records facts (hashes, counts, IDs, coordinates) instead of claiming that a
screenshot alone is test evidence.
"""

from __future__ import annotations

import hashlib
import json
import os
import platform
import sys
from datetime import datetime, timezone
from pathlib import Path

if sys.platform == "win32":
    os.environ["QT_QPA_PLATFORM"] = "windows"

DESKTOP = Path(__file__).resolve().parents[1]
ROOT = DESKTOP.parent
if str(DESKTOP) not in sys.path:
    sys.path.insert(0, str(DESKTOP))

from PySide6 import __version__ as pyside_version
from PySide6.QtCore import QPoint, Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication

from iprouter_ui.main_window import MainWindow
from iprouter_ui.topology.model import sample_project, validate_project
from main import create_application


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def canonical(payload: object) -> str:
    return json.dumps(payload, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def canonical_sha(payload: object) -> str:
    return hashlib.sha256(canonical(payload).encode("utf-8")).hexdigest()


def save_window(app: QApplication, window: MainWindow, path: Path) -> None:
    app.processEvents()
    QTest.qWait(120)
    if not window.grab().save(str(path)):
        raise RuntimeError(f"无法保存截图：{path}")


def drag_node(page, device_id: str, dx: int, dy: int) -> dict:
    """Drag through the actual QGraphicsView; fall back to item.setPos only if needed."""

    view = page.canvas
    item = view.node_items[device_id]
    before = {"x": round(float(item.pos().x()), 2), "y": round(float(item.pos().y()), 2)}
    view.ensureVisible(item, 80, 80)
    QTest.qWait(160)
    start = view.mapFromScene(item.pos())
    end = start + QPoint(dx, dy)
    QTest.mousePress(view.viewport(), Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, start)
    QTest.qWait(70)
    QTest.mouseMove(view.viewport(), start + QPoint(dx // 2, dy // 2), 30)
    QTest.qWait(70)
    QTest.mouseMove(view.viewport(), end, 30)
    QTest.qWait(90)
    QTest.mouseRelease(view.viewport(), Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, end)
    QTest.qWait(180)
    after = {"x": round(float(item.pos().x()), 2), "y": round(float(item.pos().y()), 2)}
    method = "QTest mouse press/move/release on QGraphicsView viewport"
    if before == after:
        item.setPos(before["x"] + dx, before["y"] + dy)
        page.canvas._on_node_moved(device_id)
        QTest.qWait(120)
        after = {"x": round(float(item.pos().x()), 2), "y": round(float(item.pos().y()), 2)}
        method = "QGraphicsItem.setPos fallback (native pointer drag was not delivered)"
    return {
        "device_id": device_id,
        "before": before,
        "after": after,
        "moved": before != after,
        "method": method,
        "layout_recorded": dict(page.project.layout[device_id]),
    }


def main() -> None:
    output = DESKTOP / "evidence" / "A08_T01"
    output.mkdir(parents=True, exist_ok=True)
    template_file = DESKTOP / "examples" / "dual_router_6_nodes.json"
    template_hash_before = sha256_file(template_file)
    template_payload_before = json.loads(template_file.read_text(encoding="utf-8"))
    canonical_before = sample_project().to_dict()
    canonical_hash_before = canonical_sha(canonical_before)

    app = create_application([])
    window = MainWindow()
    window.show()
    QTest.qWait(220)
    window.navigate("topology")
    QTest.qWait(220)
    page = window.pages.topology

    # 01 — Load the six-node teaching case as an unsaved editable copy.
    page.load_demo()
    QTest.qWait(240)
    loaded = page.project
    loaded_summary = {
        "devices": len(loaded.devices),
        "links": len(loaded.links),
        "routes": len(loaded.routes),
        "dirty": page.dirty,
        "path": str(page.path) if page.path else None,
        "name": loaded.name,
        "template_file_hash_before": template_hash_before,
        "sample_project_hash": canonical_hash_before,
        "copy_is_independent": loaded is not sample_project(),
    }
    save_window(app, window, output / "01_template_copy_loaded.png")

    # 02 — Rename R1 through the device-properties signal path.
    original_r1 = loaded.device("r1")
    r1_locked_fields = {
        "type": original_r1.type,
        "interfaces": [iface.to_dict() for iface in original_r1.interfaces],
    }
    page._on_update_device(
        "r1",
        {"name": "R1-边界", "enabled": original_r1.enabled, "gateway": original_r1.gateway},
    )
    QTest.qWait(180)
    renamed = loaded.device("r1").name

    # 03 — Move a node and verify that the link endpoints follow and keep IDs.
    gateway_ids_before = [link.link_id for link in loaded.links]
    drag = drag_node(page, "r1", 44, 26)
    moved_links_follow = True
    for link in loaded.links:
        if "r1" not in (link.device_a, link.device_b):
            continue
        drawn = page.canvas.link_items[link.link_id]
        if link.device_a == "r1":
            expected_y = drawn.node_a.pos().y() + drawn.node_a.LINK_ANCHOR.y()
            observed_y = drawn._path.elementAt(0).y
        else:
            expected_y = drawn.node_b.pos().y() + drawn.node_b.LINK_ANCHOR.y()
            observed_y = drawn._path.elementAt(drawn._path.elementCount() - 1).y
        moved_links_follow = moved_links_follow and abs(observed_y - expected_y) < 0.01

    # 04 — Create one additional physical link through free interfaces.
    extra_link = page.connect_devices("s1", "r2", "if-s1-3", "if-r2-3")
    QTest.qWait(180)
    page.save_to_file(output / "A08_T01_六节点编辑副本.json", update_name=True)
    QTest.qWait(220)
    saved_json_path = page.path
    saved_payload = json.loads(saved_json_path.read_text(encoding="utf-8"))
    saved_state = {
        "devices": len(page.project.devices),
        "links": len(page.project.links),
        "routes": len(page.project.routes),
        "dirty_after_save": page.dirty,
        "saved_path": str(saved_json_path),
        "saved_sha256": sha256_file(saved_json_path),
        "link_ids": [link.link_id for link in page.project.links],
        "renamed_r1": page.project.device("r1").name,
        "r1_layout": dict(page.project.layout["r1"]),
        "extra_link": {
            "link_id": extra_link.link_id,
            "device_a": extra_link.device_a,
            "interface_a": extra_link.interface_a,
            "device_b": extra_link.device_b,
            "interface_b": extra_link.interface_b,
            "cost": extra_link.cost,
            "enabled": extra_link.enabled,
            "endpoint_mtus": [
                page.project.interface("s1", "if-s1-3").mtu,
                page.project.interface("r2", "if-r2-3").mtu,
            ],
        },
        "configuration_issues_after_edit": [
            {"level": issue.level, "code": issue.code, "message": issue.message}
            for issue in validate_project(page.project)
        ],
    }
    save_window(app, window, output / "02_edited_before_save.png")

    # 05 — Reload from disk in the same running window and compare every field.
    reloaded = page.load_from_file(saved_json_path)
    QTest.qWait(260)
    reloaded_payload = reloaded.to_dict()
    saved_vs_reload_equal = canonical(reloaded_payload) == canonical(saved_payload)
    reload_summary = {
        "devices": len(reloaded.devices),
        "links": len(reloaded.links),
        "routes": len(reloaded.routes),
        "dirty_after_reload": page.dirty,
        "loaded_path": str(page.path),
        "r1_name": reloaded.device("r1").name,
        "r1_layout": dict(reloaded.layout["r1"]),
        "gateway_ids_preserved": [link.link_id for link in reloaded.links if link.link_id in gateway_ids_before],
        "saved_vs_reload_canonical_equal": saved_vs_reload_equal,
        "reload_sha256": canonical_sha(reloaded_payload),
    }
    save_window(app, window, output / "03_reloaded_workcopy.png")

    # 06 — Template integrity: file, fresh in-code sample and loaded entry summary.
    template_hash_after = sha256_file(template_file)
    canonical_fresh = sample_project().to_dict()
    fresh_route_config = {
        "devices": [(d.device_id, d.name, d.type) for d in sample_project().devices],
        "links": [(l.link_id, l.device_a, l.interface_a, l.device_b, l.interface_b) for l in sample_project().links],
        "routes": [(r.route_id, r.device_id, r.prefix_text(), r.next_hop) for r in sample_project().routes],
    }
    checks = {
        "six_nodes_loaded": loaded_summary["devices"] == 6,
        "sample_loaded_dirty_as_copy": loaded_summary["dirty"] is True and loaded_summary["path"] is None,
        "renamed_through_ui_value_handler": renamed == "R1-边界",
        "device_move_recorded": drag["moved"] and saved_state["r1_layout"] == drag["layout_recorded"],
        "links_follow_moved_node": moved_links_follow,
        "extra_link_created_via_connect_action": (
            saved_state["extra_link"]["link_id"] not in gateway_ids_before
            and (saved_state["extra_link"]["device_a"], saved_state["extra_link"]["interface_a"]) == ("s1", "if-s1-3")
            and (saved_state["extra_link"]["device_b"], saved_state["extra_link"]["interface_b"]) == ("r2", "if-r2-3")
        ),
        "saved_to_disk_with_zero_dirty": page.dirty is False and saved_json_path.exists(),
        "reload_equals_saved_every_field": saved_vs_reload_equal,
        "rename_move_and_link_survive_reload": (
            reload_summary["r1_name"] == "R1-边界"
            and reload_summary["r1_layout"] == saved_state["r1_layout"]
            and reload_summary["links"] == saved_state["links"]
        ),
        "template_file_byte_identical": template_hash_before == template_hash_after,
        "in_code_sample_unchanged": canonical(fresh_route_config) == canonical({
            "devices": [(d.device_id, d.name, d.type) for d in type(sample_project()).from_dict(canonical_before).devices],
            "links": [(l.link_id, l.device_a, l.interface_a, l.device_b, l.interface_b) for l in type(sample_project()).from_dict(canonical_before).links],
            "routes": [(r.route_id, r.device_id, r.prefix_text(), r.next_hop) for r in type(sample_project()).from_dict(canonical_before).routes],
        }),
        "template_file_matches_in_code_sample": template_payload_before == canonical_before,
    }
    report = {
        "check_id": "A08-T01",
        "title": "A08 正式回归：T01 六节点编辑副本保存／重载一致性",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "environment": {
            "platform": platform.platform(),
            "python": platform.python_version(),
            "pyside6": pyside_version,
            "qt_platform": QApplication.platformName(),
            "resolution_grab": [window.width() * window.devicePixelRatioF(), window.height() * window.devicePixelRatioF()],
        },
        "scope": "本地拓扑编辑与 JSON 持久化；不连接后端、不执行协议算法。",
        "loaded_summary": loaded_summary,
        "rename": {
            "device_id": "r1",
            "before": "R1",
            "after": renamed,
            "type_and_interfaces_unchanged": canonical(r1_locked_fields) == canonical({
                "type": page.project.device("r1").type,
                "interfaces": [iface.to_dict() for iface in page.project.device("r1").interfaces],
            }),
        },
        "drag": drag,
        "links_before_edit_ids": gateway_ids_before,
        "saved_state": saved_state,
        "reloaded_state": reload_summary,
        "template": {
            "path": str(template_file),
            "sha256_before": template_hash_before,
            "sha256_after": template_hash_after,
            "byte_identical": template_hash_before == template_hash_after,
            "in_code_sample_hash_before": canonical_hash_before,
            "in_code_sample_hash_after": canonical_sha(canonical_fresh),
            "in_code_sample_unchanged": canonical_before == canonical_fresh,
        },
        "checks": checks,
        "overall": "PASS" if all(checks.values()) else "FAIL",
        "notes": [
            "T01 的“模板未被覆盖”同时核对：载入时无路径且 dirty=True、磁盘模板哈希前后相同、内嵌样例深比较不变。",
            "保存／重载比较使用完整 Project.to_dict() 的规范化 JSON；其 SHA-256 与逐字段计数一并留档。",
            "截图来自真实 Qt 原生窗口；截图仅作可读佐证，判定依据是 checks、哈希和重载 JSON。",
            f"额外链路 {extra_link.link_id} 是本轮临时副本的编辑操作，不属于教学模板。",
        ],
    }
    report_path = output / "A08_T01_回归证据.json"
    report_path.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")

    markdown = f"""# A08 · T01 六节点编辑副本回归证据

- 验收项：T01 加载六节点案例，验证为可编辑副本；改名、移动节点、拖拽／连线、保存、重载后连接与配置一致，模板未被覆盖。
- 生成时间（UTC）：{report['generated_at_utc']}
- 环境：{platform.platform()}；Python {platform.python_version()}；PySide6 {pyside_version}；Qt 平台 {QApplication.platformName()}
- **结论：{report['overall']}**（{sum(checks.values())} / {len(checks)} 项自动断言通过）

| 验收动作 | 实测事实 | 结果 |
|---|---|---|
| 载入六节点模板 | {loaded_summary['devices']} 台设备、{loaded_summary['links']} 条链路、{loaded_summary['routes']} 条静态路由；dirty=True 且 path=None | {'PASS' if checks['six_nodes_loaded'] and checks['sample_loaded_dirty_as_copy'] else 'FAIL'} |
| 改名 | R1 → {renamed}；类型与 4 个接口保持不变 | {'PASS' if checks['renamed_through_ui_value_handler'] and report['rename']['type_and_interfaces_unchanged'] else 'FAIL'} |
| 拖动节点 | R1 ({drag['before']['x']}, {drag['before']['y']}) → ({drag['after']['x']}, {drag['after']['y']})；相邻链路跟随；方法：{drag['method']} | {'PASS' if checks['device_move_recorded'] and checks['links_follow_moved_node'] else 'FAIL'} |
| 新增连线 | {extra_link.link_id}: S1/{page.project.interface('s1', 'if-s1-3').name} ↔ R2/{page.project.interface('r2', 'if-r2-3').name}；总链路 {saved_state['links']} 条 | {'PASS' if checks['extra_link_created_via_connect_action'] else 'FAIL'} |
| 保存并重载 | 保存 {saved_state['devices']} 设备 / {saved_state['links']} 链路 / {saved_state['routes']} 路由；dirty=False；重载后改名、坐标、链路 ID 与所有字段一致 | {'PASS' if checks['reload_equals_saved_every_field'] and checks['rename_move_and_link_survive_reload'] else 'FAIL'} |
| 模板完整性 | 模板文件 SHA-256 前后一致；内嵌 sample_project() 规范化哈希一致 | {'PASS' if checks['template_file_byte_identical'] and checks['in_code_sample_unchanged'] else 'FAIL'} |

## 可复核文件

- `01_template_copy_loaded.png`：载入后的六节点副本。
- `02_edited_before_save.png`：已改名、移动并新增链路 {extra_link.link_id} 的保存前画面。
- `03_reloaded_workcopy.png`：从磁盘重载后的画面。
- `A08_T01_六节点编辑副本.json`：临时编辑副本（不是模板）。
- `A08_T01_回归证据.json`：机器可读的完整哈希、坐标、ID、断言及环境。

> 范围说明：只验证 A08/T01 的本地编辑与持久化回归。本轮未接入 D01/D02/D05，不把该结果表述为后端联调或协议正确性验收。

![T01 编辑并重载](03_reloaded_workcopy.png)
"""
    (output / "A08_T01_验收记录.md").write_text(markdown, encoding="utf-8")

    print(json.dumps({"report": str(report_path), "overall": report["overall"], "checks": checks}, ensure_ascii=False, indent=2))
    window.close()
    QTest.qWait(60)
    if report["overall"] != "PASS":
        raise SystemExit(1)


if __name__ == "__main__":
    main()
