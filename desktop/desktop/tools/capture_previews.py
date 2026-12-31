"""Capture real, native-rendered Qt previews into desktop/previews.

Run from the repository root on Windows:
    .venv\\Scripts\\python.exe desktop\\tools\\capture_previews.py

Offscreen Qt lacks the Windows font database in this workspace, so the preview
generator deliberately uses the native Windows platform plugin and grabs the
visible windows. It briefly opens the app and closes it before returning.
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

if sys.platform == "win32":
    os.environ["QT_QPA_PLATFORM"] = "windows"

DESKTOP = Path(__file__).resolve().parents[1]
if str(DESKTOP) not in sys.path:
    sys.path.insert(0, str(DESKTOP))

from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication

from iprouter_ui.main_window import MainWindow
from iprouter_ui.widgets.dialogs import AboutDialog, QuickStartDialog
from main import create_application


def main() -> None:
    app = create_application([])
    window = MainWindow()
    window.show()
    QTest.qWait(180)
    output = DESKTOP / "previews"
    output.mkdir(parents=True, exist_ok=True)

    def save(name: str) -> None:
        app.processEvents()
        target = output / name
        if not window.grab().save(str(target)):
            raise RuntimeError(f"Could not save {target}")
        print(f"Saved {target}")

    save("home.png")
    window.navigate("topology")
    QTest.qWait(220)
    page = window.pages.topology
    save("topology-empty.png")

    window._on_load_sample()
    QTest.qWait(260)
    save("topology.png")
    if not page.select_object("device", "r1"):
        raise RuntimeError("Could not select sample router for preview")
    QTest.qWait(120)
    save("topology-device.png")
    if not page.select_object("link", "link-03"):
        raise RuntimeError("Could not select sample link for preview")
    QTest.qWait(120)
    save("topology-link.png")

    # A temporary five-device gallery shows every standalone SVG component icon.
    page.new_project()
    for index, (device_type, name) in enumerate(
        [("pc", "PC1"), ("router", "R1"), ("switch", "S1"), ("server", "SERVER1"), ("firewall", "FW1")]
    ):
        page.add_device(device_type, pos=(104 + index * 156, 200), name=name)
    page.canvas.scene().clearSelection()
    page.canvas.fit_content()
    page._set_dirty(False)
    QTest.qWait(220)
    save("topology-all-devices.png")

    # A05: offline protocol styles.  These screenshots use the built-in
    # teaching sample only; no engine response or grading is implied.
    window.navigate("protocol")
    QTest.qWait(140)
    save("protocol.png")
    protocol = window.pages.protocol
    for _ in range(3):
        protocol.next_button.click()
    QTest.qWait(100)
    save("protocol-encap-full.png")
    protocol.set_view("fragment")
    protocol._select_fragment(1)
    QTest.qWait(100)
    save("protocol-fragment.png")
    protocol.set_view("encap")
    protocol.set_direction("decap")
    QTest.qWait(100)
    save("protocol-decap.png")
    protocol.set_view("forward")
    QTest.qWait(160)
    save("protocol-forward-r1.png")
    protocol.set_forward_hop(1)
    QTest.qWait(160)
    save("protocol-forward-r2.png")

    # A06: the playback cursor only moves a local teaching sample.
    window.navigate("timeline")
    QTest.qWait(140)
    save("timeline.png")
    timeline = window.pages.timeline
    timeline.select_event(4, by_user=True)
    QTest.qWait(185)
    save("timeline-route-matching.png")
    QTest.qWait(520)
    save("timeline-event5.png")
    timeline.select_event(5, by_user=True)
    QTest.qWait(90)
    save("timeline-event6.png")
    exported_evidence = timeline.export_evidence(output / "sample-path-decision.json")
    print(f"Saved {exported_evidence} (offline path/decision sample)")

    # A07: demonstrate both feedback branches and the explicit sample export.
    window.navigate("exercise")
    QTest.qWait(140)
    save("exercise.png")
    exercise = window.pages.exercise
    exercise._on_option(0)
    exercise.submit_answer()
    QTest.qWait(100)
    save("exercise-feedback-wrong.png")
    exercise.reset_current()
    exercise._on_option(1)
    exercise.submit_answer()
    QTest.qWait(100)
    save("exercise-feedback-right.png")
    exported = exercise.export_records(output / "sample-records.json")
    print(f"Saved {exported} (explicit offline sample record)")
    exercise.select_question(2)
    QTest.qWait(120)
    save("exercise-icmp-locked.png")
    exercise._on_option(0)  # Wrong answer: feedback and event evidence stay separate.
    exercise.submit_answer()
    QTest.qWait(220)
    save("exercise-icmp-answered.png")
    exercise.select_question(3)
    QTest.qWait(120)
    save("exercise-nat-locked.png")
    exercise._on_option(2)
    exercise.submit_answer()
    QTest.qWait(220)
    save("exercise-nat-answered.png")
    exported = exercise.export_records(output / "sample-records.json")
    print(f"Updated {exported} with ICMP/NAT sample attempts")

    # A08/A01: projection focus hides both panels without touching engine state.
    window.navigate("home")
    QTest.qWait(140)
    window.act_restore_layout.trigger()
    QTest.qWait(100)
    window.header.projection_button.click()
    QTest.qWait(180)
    save("projection.png")
    window.header.projection_button.click()
    QTest.qWait(140)

    window.navigate("settings")
    QTest.qWait(120)
    save("settings.png")

    window.navigate("home")
    QTest.qWait(100)
    for dialog, name in [(QuickStartDialog(window), "quickstart.png"), (AboutDialog(window), "about.png")]:
        dialog.show()
        QTest.qWait(100)
        app.processEvents()
        if not dialog.grab().save(str(output / name)):
            raise RuntimeError(f"Could not save {name}")
        print(f"Saved {output / name}")
        dialog.close()
        QTest.qWait(40)

    # The sample is only an in-memory preview; never prompt or persist it.
    page._set_dirty(False)
    window.close()
    QTest.qWait(50)
    print("Preview capture complete.")


if __name__ == "__main__":
    main()
