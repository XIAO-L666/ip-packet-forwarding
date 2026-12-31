"""Offline workspace tests for A05 (protocol), A06 (timeline) and A07 (exercise).

The assertions cover interaction state and teaching-sample data only.  They
deliberately do not present the static samples as backend protocol results,
real grades, or captured packets.
"""

from __future__ import annotations

import json
import os
import sys
import tempfile
import unittest
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

DESKTOP = Path(__file__).resolve().parents[1]
if str(DESKTOP) not in sys.path:
    sys.path.insert(0, str(DESKTOP))

from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QLabel

from iprouter_ui.workspaces import sample_data as data
from iprouter_ui.workspaces.exercise import ExercisePage
from iprouter_ui.workspaces.protocol import ProtocolPage
from iprouter_ui.workspaces.timeline import TimelinePage


class OfflineSampleDataTests(unittest.TestCase):
    def test_encapsulation_samples_add_the_declared_headers(self) -> None:
        sizes = {"传输层首部": 8, "IP 首部 20 B": 20, "帧首部 14 B": 14, "FCS 4 B": 4}
        totals = []
        for layer in data.ENCAP_LAYERS:
            total = 0
            for _key, text, _bg, _fg in layer["segments"]:
                if text == "应用数据 4000 B":
                    total += 4000
                elif text == "数据载荷":
                    total += 4000
                else:
                    total += sizes[text]
            totals.append(total)
        self.assertEqual(totals, [4000, 4008, 4028, 4046])
        self.assertIn("L=4000", data.FRAGMENT_INFO["formula"])

    def test_fragment_teaching_numbers_are_consistent(self) -> None:
        payloads = [int(item["payload"].split()[0]) for item in data.FRAGMENTS]
        totals = [int(item["total"].split()[0]) for item in data.FRAGMENTS]
        offsets = [int(item["offset"]) for item in data.FRAGMENTS]
        mf = [int(item["mf"]) for item in data.FRAGMENTS]
        self.assertEqual(payloads, [1480, 1480, 1040])
        self.assertEqual(sum(payloads), 4000)
        self.assertEqual(totals, [1500, 1500, 1060])
        self.assertEqual(offsets, [0, 185, 370])
        self.assertEqual(mf, [1, 1, 0])
        for i in range(len(payloads)):
            self.assertEqual(payloads[i] % 8 == 0 or i == len(payloads) - 1, True)

    def test_timeline_and_route_samples_keep_their_boundaries(self) -> None:
        self.assertEqual([e["seq"] for e in data.TIMELINE_EVENTS], list(range(1, 11)))
        ttl_events = [e for e in data.TIMELINE_EVENTS if "TTL" in e["short"]]
        self.assertEqual(len(ttl_events), 2)
        self.assertEqual((ttl_events[0]["before"], ttl_events[0]["after"]), ("TTL 64", "TTL 63"))
        self.assertEqual((ttl_events[1]["before"], ttl_events[1]["after"]), ("TTL 63", "TTL 62"))
        winners = [c for c in data.ROUTE_CANDIDATES if c.get("winner")]
        self.assertEqual(len(winners), 1)
        self.assertEqual((winners[0]["network"], winners[0]["bits"], winners[0]["next"]),
                         ("192.168.3.0/24", "24", "R2"))
        self.assertEqual(len(data.QUESTION_BANK), 4)
        self.assertTrue(all(q["answer"] in range(4) for q in data.QUESTION_BANK))

    def test_user_facing_samples_are_labelled_offline(self) -> None:
        self.assertIn("离线", data.OFFLINE_LABEL)
        self.assertIn("非引擎输出", data.OFFLINE_LABEL)
        self.assertIn("D07", data.EXERCISE_DISCLAIMER)
        self.assertIn("真实", data.EXERCISE_DISCLAIMER)


class WorkspaceWidgetTestCase(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.app = QApplication.instance() or QApplication([])

    def test_protocol_encapsulation_and_decapsulation_move_in_order(self) -> None:
        page = ProtocolPage()
        self.assertEqual(page.current_view(), "encap")
        self.assertIn("1 / 4", page.step_label.text())
        self.assertEqual(page.encap_caption.text(), data.ENCAP_STEPS[0])
        self.assertFalse(page.prev_button.isEnabled())
        self.assertTrue(page.next_button.isEnabled())
        for expected in ("2 / 4", "3 / 4", "4 / 4"):
            page.next_button.click()
            self.assertIn(expected, page.step_label.text())
        self.assertEqual(page.encap_caption.text(), data.ENCAP_STEPS[3])
        self.assertFalse(page.next_button.isEnabled())

        page.set_direction("decap")
        self.assertEqual(page._stack_step, 3)
        self.assertIn("1 / 4", page.step_label.text())
        self.assertEqual(page.encap_caption.text(), data.DECAP_STEPS[0])
        self.assertFalse(page.prev_button.isEnabled())
        self.assertTrue(page.next_button.isEnabled())
        for step, expected in enumerate(("2 / 4", "3 / 4", "4 / 4"), start=1):
            page.next_button.click()
            self.assertIn(expected, page.step_label.text())
            self.assertEqual(page.encap_caption.text(), data.DECAP_STEPS[step])
        self.assertEqual(page._stack_step, 0)
        self.assertFalse(page.next_button.isEnabled())
        page.deleteLater()
        QApplication.processEvents()

    def test_protocol_field_and_fragment_selection_refresh_inspector(self) -> None:
        page = ProtocolPage()
        self.assertEqual(page.inspector.title_label.text(), data.FIELD_INFO["ip_header"]["title"])
        page._select_field("fcs")
        self.assertEqual(page.inspector.title_label.text(), data.FIELD_INFO["fcs"]["title"])
        self.assertEqual(page.inspector.glyph.text(), "FCS")
        page.set_view("fragment")
        self.assertEqual(page.current_view(), "fragment")
        page._select_fragment(1)
        self.assertTrue(page.fragment_cards[1]._selected)
        self.assertFalse(page.fragment_cards[0]._selected)
        self.assertEqual(page.inspector.title_label.text(), "第 2 片 · 1480 B 载荷")
        self.assertEqual(page.inspector.glyph.text(), "F2")
        values = [label.text() for label in page.inspector.findChildren(QLabel)]
        self.assertIn("185", values)
        self.assertIn("总长 1500 B · 片偏移 185 · MF=1", values)
        page.set_view("encap")
        self.assertEqual(page.inspector.title_label.text(), data.FIELD_INFO["fcs"]["title"])
        page.deleteLater()
        QApplication.processEvents()

    def test_protocol_forwarding_diff_is_a_fixed_two_hop_sample(self) -> None:
        page = ProtocolPage()
        page.set_view("forward")
        self.assertEqual(page.current_view(), "forward")
        self.assertEqual(page.stack_widget.currentIndex(), 2)
        self.assertIn("转发前后对照", page.header.title_label.text())
        self.assertEqual(page.forwarding_view.hop_index, 0)
        self.assertEqual(page.forwarding_view.current_hop["ttl_before"], "64")
        self.assertEqual(page.forwarding_view.current_hop["ttl_after"], "63")
        self.assertIn("R1", page.inspector.title_label.text())
        page.set_forward_hop(1)
        self.assertEqual(page.forwarding_view.hop_index, 1)
        self.assertEqual(page.forwarding_view.current_hop["device"], "R2")
        self.assertEqual(page.forwarding_view.current_hop["ttl_after"], "62")
        self.assertIn("R2", page.inspector.title_label.text())
        # It is explicitly a static teaching diff, not a hidden calculation.
        self.assertIn("不执行", page.inspector.description_label.text())
        self.assertEqual(len(data.FORWARD_HOPS), 2)
        self.assertEqual([hop["device"] for hop in data.FORWARD_HOPS], ["R1", "R2"])
        page.set_view("encap")
        self.assertIn("封装、分片与重组", page.header.title_label.text())
        page.deleteLater()
        QApplication.processEvents()

    def test_timeline_cursor_speed_and_local_playback(self) -> None:
        page = TimelinePage()
        page.show()
        self.assertEqual(page.current_seq, 0)
        self.assertEqual(page.current_event["seq"], 1)
        self.assertEqual(page.speed_multiplier, 1.0)
        page.speed_button.click()
        self.assertEqual((page.speed_multiplier, page.speed_button.text()), (2.0, "2×"))
        self.assertEqual(page._interval_ms(), 450)
        page.speed_button.click()
        self.assertEqual((page.speed_multiplier, page.speed_button.text()), (0.5, "0.5×"))
        page.speed_button.click()
        self.assertEqual((page.speed_multiplier, page.speed_button.text()), (1.0, "1×"))
        page.select_event(4, by_user=True)
        self.assertEqual(page.current_seq, 4)
        self.assertTrue(page.next_button.isEnabled())
        page.select_event(9, by_user=True)
        self.assertEqual(page.current_seq, 9)
        self.assertFalse(page.next_button.isEnabled())
        page.reset_playback()
        self.assertEqual(page.current_seq, 0)

        page.speed_button.click()  # 2× for a shorter timer test; still local only.
        page.toggle_playback()
        self.assertTrue(page.is_playing)
        self.assertEqual(page.play_button.text(), "Ⅱ")
        QTest.qWait(560)
        self.assertEqual(page.current_seq, 1)
        self.assertEqual(page.current_event["seq"], 2)
        page.toggle_playback()
        self.assertFalse(page.is_playing)
        self.assertEqual(page.play_button.text(), "▶")
        page.close()
        page.deleteLater()
        QApplication.processEvents()

    def test_exercise_requires_selection_then_gives_offline_feedback(self) -> None:
        page = ExercisePage()
        self.assertEqual(page.current_question["id"], "Q01")
        self.assertEqual(page.records, [])
        self.assertFalse(page.submit_button.isEnabled())
        self.assertFalse(page.export_button.isEnabled())
        page._on_option(0)  # A is a distractor for Q01.
        self.assertTrue(page.submit_button.isEnabled())
        page.submit_answer()
        self.assertEqual(len(page.records), 1)
        self.assertFalse(page.records[0]["correct"])
        self.assertEqual(page.records[0]["points_awarded_sample"], 0)
        self.assertIn("再想一想", page.feedback_title.text())
        self.assertTrue(page.export_button.isEnabled())
        self.assertEqual(page.submit_button.text(), "已提交 · 查看反馈")
        page.submit_answer()  # Repeated clicks must not duplicate a record.
        self.assertEqual(len(page.records), 1)

        page.reset_current()  # Reset the current question only; history stays.
        self.assertEqual(len(page.records), 1)
        self.assertFalse(page.submit_button.isEnabled())
        page._on_option(1)  # B is correct for Q01.
        page.submit_answer()
        self.assertEqual(len(page.records), 2)
        self.assertTrue(page.records[1]["correct"])
        self.assertEqual(page.records[1]["points_awarded_sample"], 10)
        self.assertIn("回答正确", page.feedback_title.text())
        self.assertIn("样例记录 2 条", page.progress_label.text())

        page.select_question(2)
        self.assertEqual(page.current_question["id"], "Q03")
        self.assertFalse(page.submit_button.isEnabled())
        page._on_option(0)
        page.submit_answer()
        self.assertEqual(len(page.records), 3)
        self.assertEqual(page.records[-1]["question_id"], "Q03")
        page.deleteLater()
        QApplication.processEvents()

    def test_exercise_export_is_explicitly_sample_data(self) -> None:
        page = ExercisePage()
        page._on_option(1)
        page.submit_answer()
        with tempfile.TemporaryDirectory() as tmp:
            output = page.export_records(Path(tmp) / "sample-records.json")
            payload = json.loads(output.read_text(encoding="utf-8"))
        self.assertEqual(payload["export_type"], "a07_offline_exercise_sample")
        self.assertIs(payload["is_real_grade"], False)
        self.assertIn("D07", payload["backend"])
        self.assertEqual(len(payload["records"]), 1)
        record = payload["records"][0]
        self.assertEqual(record["question_id"], "Q01")
        self.assertEqual(record["selected"], "B")
        self.assertEqual(record["correct_answer"], "B")
        self.assertIs(record["correct"], True)
        self.assertIs(record["real_grade"], False)
        page.deleteLater()
        QApplication.processEvents()

    def test_timeline_route_reveal_progress_and_evidence_export(self) -> None:
        page = TimelinePage()
        page.show()
        self.assertEqual(page.route_progress, 0)
        self.assertIn("等待", page.route_progress_badge.text())
        page.select_event(4, by_user=True)  # seq 05: R1 route lookup.
        self.assertEqual(page.route_progress, 1)
        self.assertTrue(page._route_timer.isActive())
        self.assertIn("逐条比较中", page.route_progress_badge.text())
        QTest.qWait(420)
        self.assertGreaterEqual(page.route_progress, 3)
        self.assertLessEqual(page.route_progress, 5)
        QTest.qWait(350)
        self.assertEqual(page.route_progress, 5)
        self.assertFalse(page._route_timer.isActive())
        self.assertIn("5 / 5 完成", page.route_progress_badge.text())

        page.select_event(0, by_user=True)
        self.assertEqual(page.route_progress, 0)
        page.select_event(4, by_user=True)
        QTest.qWait(650)
        self.assertEqual(page.route_progress, 5)
        with tempfile.TemporaryDirectory() as tmp:
            output = page.export_evidence(Path(tmp) / "path-decision")
            self.assertEqual(output.suffix, ".json")
            payload = json.loads(output.read_text(encoding="utf-8"))
        self.assertEqual(payload["export_type"], "a06_offline_path_decision_sample")
        self.assertIs(payload["is_real_engine_output"], False)
        self.assertIs(payload["is_capture"], False)
        self.assertIn("尚未接入", payload["backend"])
        self.assertEqual(payload["path"], list(data.PATH_NODES))
        self.assertEqual(payload["selected_event_seq"], 5)
        self.assertEqual(len(payload["events"]), 10)
        self.assertEqual(len(payload["route_decision"]["candidates"]), 5)
        self.assertEqual(payload["route_decision"]["winner"], "192.168.3.0/24")
        self.assertEqual(
            [event["seq"] for event in payload["events"] if event["key_evidence"]],
            [4, 5, 7, 8],
        )
        page.close()
        page.deleteLater()
        QApplication.processEvents()

    def test_exercise_icmp_nat_event_evidence_unlocks_on_submit_only(self) -> None:
        page = ExercisePage()
        page.show()
        self.assertEqual(set(data.ANOMALY_EVENTS), {"Q03", "Q04"})
        page.select_question(2)
        self.assertEqual(page.current_question["id"], "Q03")
        self.assertFalse(page.anomaly_card.isHidden())
        self.assertIsNone(page.anomaly_event_id)
        self.assertIn("ICMP", page.current_question["topic"])
        page._on_option(page.current_question["answer"])
        page.submit_answer()
        self.assertEqual(page.anomaly_event_id, "Q03")
        self.assertIn("Type 3 / Code 4", " ".join(label.text() for label in page.anomaly_card.findChildren(QLabel)))

        page.select_question(3)
        self.assertEqual(page.current_question["id"], "Q04")
        self.assertFalse(page.anomaly_card.isHidden())
        self.assertIsNone(page.anomaly_event_id)
        self.assertIn("NAT", page.current_question["topic"])
        page._on_option(page.current_question["answer"])
        page.submit_answer()
        self.assertEqual(page.anomaly_event_id, "Q04")
        self.assertIn("192.168.1.10:52341", " ".join(label.text() for label in page.anomaly_card.findChildren(QLabel)))

        page.reset_current()
        self.assertIsNone(page.anomaly_event_id)
        self.assertFalse(page.anomaly_card.isHidden())
        page.close()
        page.deleteLater()
        QApplication.processEvents()


if __name__ == "__main__":
    unittest.main(verbosity=2)
