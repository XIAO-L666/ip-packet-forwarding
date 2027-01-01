import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from simulation import build_session, simulate, title
from simulation.scheduler import Scheduler
from models import Topology

A_EXAMPLE = ROOT / "cases" / "two_router_six_nodes.json"


def load(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def case(name):
    return load(ROOT / "cases" / name)


def types(result):
    return [item["type"] for item in result["events"]]


class FakeFragmenter:
    def fragment(self, payload_length, header_length, mtu, df, packet_id):
        limit = (mtu - header_length) // 8 * 8
        pieces, offset, remaining, index = [], 0, payload_length, 0
        while remaining > 0:
            chunk = min(limit, remaining)
            index += 1
            pieces.append({"packet_id": f"{packet_id}-{index}", "payload_length": chunk,
                           "total_length": chunk + header_length, "offset": offset // 8,
                           "mf": remaining - chunk > 0})
            offset += chunk
            remaining -= chunk
        return {"blocked": False, "fragments": pieces}


class BaselineTest(unittest.TestCase):
    def test_six_nodes_reach_pc2_with_ttl_62(self):
        result = simulate(case("dual_route.json"))
        self.assertTrue(result["ok"], result["reason"])
        self.assertEqual(result["path"], ["pc1", "s1", "r1", "r2", "s2", "pc2"])
        self.assertEqual(result["ttl_left"], 62)

    def test_switches_do_not_decrement_ttl(self):
        result = simulate(case("dual_route.json"))
        decrements = [item["device_id"] for item in result["events"] if item["type"] == "TTL_DECREMENT"]
        self.assertEqual(decrements, ["r1", "r2"])
        switches = {item["device_id"] for item in result["events"] if item["type"] == "SWITCH_FORWARD"}
        self.assertEqual(switches, {"s1", "s2"})

    def test_lookup_event_carries_candidates(self):
        result = simulate(case("dual_route.json"))
        lookups = [item for item in result["events"] if item["type"] == "ROUTE_LOOKUP"]
        self.assertTrue(all(item.get("candidates") for item in lookups))
        r1_lookup = [item for item in lookups if item["device_id"] == "r1"][0]
        self.assertEqual(r1_lookup["route_id"], "route-r1-remote")

    def test_same_subnet_delivered_without_ttl_change(self):
        result = simulate(case("same_subnet.json"))
        self.assertTrue(result["ok"], result["reason"])
        self.assertEqual(result["path"], ["pc1", "s1", "pc3"])
        self.assertEqual(result["ttl_left"], 64)

    def test_no_route_drops_at_r1(self):
        result = simulate(case("no_route.json"))
        self.assertFalse(result["ok"])
        self.assertEqual(result["reason"], "目的网络不可达")
        dropped = [item for item in result["events"] if item["type"] == "UNREACHABLE"][0]
        self.assertEqual(dropped["device_id"], "r1")
        self.assertEqual(dropped["icmp"], {"type": 3, "code": 0})

    def test_ttl_one_expires_at_r1(self):
        data = case("dual_route.json")
        data["initial_params"]["ttl"] = 1
        result = simulate(data)
        self.assertFalse(result["ok"])
        expired = [item for item in result["events"] if item["type"] == "TTL_EXPIRED"][0]
        self.assertEqual(expired["device_id"], "r1")
        self.assertEqual(expired["icmp"], {"type": 11, "code": 0})


class FragmentTest(unittest.TestCase):
    def test_desktop_baseline_waits_for_protocol_module(self):
        result = simulate(load(A_EXAMPLE))
        self.assertFalse(result["ok"])
        self.assertIn("FRAGMENT_REQUIRED", types(result))
        self.assertEqual(result["reason"], "需要分片（未接入协议模块）")

    def test_df_blocks_at_source(self):
        data = load(A_EXAMPLE)
        data["initial_params"]["df"] = True
        result = simulate(data)
        self.assertFalse(result["ok"])
        blocked = [item for item in result["events"] if item["type"] == "FRAGMENT_BLOCKED"][0]
        self.assertEqual(blocked["device_id"], "pc1")
        self.assertTrue(blocked["local_failure"])
        self.assertNotIn("icmp", blocked)

    def test_protocol_splits_into_three(self):
        result = simulate(load(A_EXAMPLE), protocol=FakeFragmenter())
        self.assertTrue(result["ok"], result["reason"])
        split = [item for item in result["events"] if item["type"] == "FRAGMENT_SPLIT"][0]
        self.assertEqual(split["after"]["count"], 3)
        self.assertEqual([item["offset"] for item in split["fragments"]], [0, 185, 370])


class SessionTest(unittest.TestCase):
    def test_step_and_seek_are_consistent(self):
        first = build_session(case("dual_route.json"))
        first.start()
        for _ in range(6):
            first.step("event")
        snapshot = first.state()

        second = build_session(case("dual_route.json"))
        second.start()
        second.seek(6)
        self.assertEqual(second.state()["seq"], snapshot["seq"])
        self.assertEqual(second.state()["ttl"], snapshot["ttl"])
        self.assertEqual(second.state()["path"], snapshot["path"])

    def test_hop_mode_and_finish(self):
        session = build_session(case("dual_route.json"))
        session.start()
        first = session.step("hop")
        self.assertEqual(first["state"]["device_id"], "pc1")
        session.run_until(max_steps=200)
        self.assertIn(session.status, ("finished", "running"))
        self.assertEqual(session.state()["seq"], session.result()["total"])

    def test_config_locked_while_running(self):
        session = build_session(case("dual_route.json"))
        self.assertTrue(session.editable)
        session.start()
        self.assertFalse(session.editable)
        with self.assertRaises(RuntimeError):
            session.resume()
        session.pause()
        session.reset()
        self.assertTrue(session.editable)


class CatalogTest(unittest.TestCase):
    def test_all_emitted_types_are_documented(self):
        from simulation import EVENTS
        seen = set()
        ttl_case = case("dual_route.json")
        ttl_case["initial_params"]["ttl"] = 1
        for data in (case("dual_route.json"), case("no_route.json"), case("same_subnet.json"), ttl_case):
            seen.update(item["type"] for item in simulate(data)["events"])
        self.assertTrue(seen)
        self.assertEqual(seen - set(EVENTS), set())
        self.assertNotEqual(title("ROUTE_LOOKUP"), "ROUTE_LOOKUP")


if __name__ == "__main__":
    unittest.main()
