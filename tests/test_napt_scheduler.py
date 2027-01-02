import json
import unittest
from pathlib import Path

from adapters.desktop_feed import feed
from demo_c11 import scheduled_demo
from engine.ipv4 import Ipv4Fragmenter
from simulation import build_session, simulate


class NaptSchedulerTests(unittest.TestCase):
    def setUp(self):
        case = Path(__file__).resolve().parents[1] / "cases/napt_exchange.json"
        self.case = json.loads(case.read_text(encoding="utf8"))
        self.steps = self.case["initial_params"]["exchange"]
        self.nat = next(d["nat"] for d in self.case["topology"]["devices"] if d.get("nat"))

    def test_reverse_paths(self):
        for proto in (6, 17):
            with self.subTest(protocol=proto):
                result = scheduled_demo(proto)
                self.assertTrue(result["ok"])
                a, b, rb, ra = result["packets"]
                self.assertEqual(a["path"], ["pc1", "s1", "r1", "r2", "s2", "pc2"])
                self.assertEqual(b["path"][0], "pc3")
                self.assertEqual(rb["path"], b["path"][::-1])
                self.assertEqual(ra["path"], a["path"][::-1])
                self.assertEqual([p["delivered"]["src_port"] for p in (a,b)], [62001,62002])
                for p, address in [(rb,"192.168.1.11"),(ra,"192.168.1.10")]:
                    h = p["delivered"]
                    self.assertEqual((h["dst_ip"], h["dst_port"], h["protocol"]), (address,52341,proto))
                for p in result["packets"]:
                    self.assertEqual(p["ttl_left"], 62)
                    events = [e for e in result["events"] if e["packet_id"] == p["packet_id"]]
                    self.assertEqual(sum(e["type"] == "TTL_DECREMENT" for e in events), 2)
                    self.assertEqual(sum(e["type"] == "NAPT_TRANSLATE" for e in events), 1)

    def test_timeline_and_replay(self):
        session = build_session(self.case, Ipv4Fragmenter())
        trace = session.result()
        for mode in ("coarse","fine"):
            view = feed(trace, mode=mode)
            rows = [r for r in view["timeline"] if r["type"] == "NAPT_TRANSLATE"]
            self.assertEqual([r["packet_id"] for r in rows], ["P1","P2","P3","P4"])
            self.assertEqual(rows[-1]["after"], "192.168.1.10:52341")
            self.assertEqual(view["packets"], trace["packets"])
            json.dumps(view)
        session.start()
        while session.status != "finished":
            session.step("hop")
        self.assertEqual(session.state()["device_id"], "pc1")
        for index, event in enumerate(trace["events"], 1):
            self.assertEqual((event["seq"],event["time_ms"]), (index,index))
            self.assertEqual(session.seek(index)["packet_id"], event["packet_id"])
        self.steps[0]["src_port"] = 222
        session.reset()
        self.assertEqual(session.result(), trace)

    def test_exhaustion_keeps_previous_mapping(self):
        self.nat["last_port"] = 62001
        result = simulate(self.case)
        self.assertFalse(result["ok"])
        self.assertEqual([p["ok"] for p in result["packets"]], [True, False, False, True])
        self.assertEqual(result["packets"][-1]["path"][-1], "pc1")
        self.assertEqual([e["type"] for e in result["events"] if e["packet_id"] in ("P2","P3")][-2:],
                         ["NAPT_EXHAUSTED", "REPLY_SKIPPED"])

    def test_session_isolation_and_miss(self):
        protocol = Ipv4Fragmenter()
        self.assertTrue(build_session(self.case, protocol).result()["ok"])
        self.steps[:] = [dict(src="192.168.3.2", dst="10.0.0.1", protocol=6, src_port=443, dst_port=62001)]
        result = build_session(self.case, protocol).result()
        self.assertFalse(result["ok"])
        self.assertEqual(result["events"][-1]["type"], "NAPT_MISS")
        self.assertEqual(result["path"][-1], "r1")

    def test_ports_derived_from_delivery(self):
        self.nat.update(first_port=41000, last_port=41010)
        self.steps[1]["protocol"] = 17
        result = simulate(self.case)
        self.assertTrue(result["ok"])
        self.assertEqual([p["delivered"]["src_port"] for p in result["packets"][:2]], [41000,41000])
        self.assertEqual([p["path"][-1] for p in result["packets"][2:]], ["pc3","pc1"])

    def test_invalid_exchange(self):
        for step in [dict(reply_to="P9"),dict(self.steps[1], src_port=0),
                     dict(self.steps[1], protocol=253),dict(self.steps[1], src="192.168.1.88")]:
            self.steps[1] = step
            result = simulate(self.case)
            self.assertFalse(result["ok"])
            self.assertEqual(result["events"], [])
