"""A 岗界面的数据投影：时间线、候选路由表、分片卡。"""

import json
import unittest
from pathlib import Path

from adapters.desktop_feed import feed, fragment_cards, route_candidates, timeline
from engine.ipv4 import Ipv4Fragmenter
from simulation import simulate

ROOT = Path(__file__).resolve().parents[1]
CASE = ROOT / "cases" / "two_router_six_nodes.json"

NEED_KEYS = {"seq", "short", "node", "tone", "title", "detail", "before", "after", "evidence"}


def run():
    case = json.loads(CASE.read_text(encoding="utf-8"))
    return simulate(case, protocol=Ipv4Fragmenter())


class TimelineTest(unittest.TestCase):
    def setUp(self):
        self.result = run()

    def test_rows_are_complete_and_numbered(self):
        rows = timeline(self.result["events"])
        self.assertTrue(rows)
        for row in rows:
            self.assertTrue(NEED_KEYS <= set(row))
            self.assertIsInstance(row["title"], str)
            self.assertIsInstance(row["before"], str)
        self.assertEqual([row["seq"] for row in rows], list(range(1, len(rows) + 1)))

    def test_coarse_order_matches_teaching_narrative(self):
        rows = timeline(self.result["events"])
        types = [row["type"] for row in rows]
        self.assertEqual(types[0], "START")
        self.assertIn("FRAGMENT_SPLIT", types)
        self.assertLess(types.index("START"), types.index("FRAGMENT_SPLIT"))
        self.assertLess(types.index("FRAGMENT_SPLIT"), types.index("DELIVER"))
        self.assertLess(types.index("REASSEMBLED"), types.index("DELIVER"))
        self.assertTrue(rows[-1]["short"].endswith("交付"))

    def test_coarse_merges_lookup_and_counts_fragments(self):
        rows = timeline(self.result["events"])
        self.assertNotIn("ROUTE_LOOKUP", [row["type"] for row in rows])
        merged = [row for row in rows if row["type"] == "ROUTE_SELECT"]
        self.assertEqual(len(merged), 3)
        self.assertIn("候选", merged[0]["detail"])
        self.assertTrue(any("每片" in row["short"] for row in rows))

    def test_fine_mode_keeps_each_fragment(self):
        fine = timeline(self.result["events"], mode="fine")
        coarse = timeline(self.result["events"])
        self.assertGreater(len(fine), len(coarse))
        self.assertGreaterEqual(len([row for row in fine if row["type"] == "FORWARD"]), 9)

    def test_reassembly_reports_payload(self):
        rows = timeline(self.result["events"])
        reassembled = [row for row in rows if row["type"] == "REASSEMBLED"][0]
        self.assertEqual(reassembled["after"], "恢复 4000 B 载荷")


class RouteTableTest(unittest.TestCase):
    def test_candidate_table_fields(self):
        table = route_candidates(run()["events"], device_id="r1")
        self.assertEqual(table["device"], "r1")
        self.assertEqual(table["dst"], "192.168.3.2")
        self.assertTrue(table["candidates"])
        for row in table["candidates"]:
            self.assertEqual(set(row), {"network", "mask", "bits", "verdict", "next", "winner"})
        winners = [row for row in table["candidates"] if row["winner"]]
        self.assertEqual(len(winners), 1)
        self.assertEqual(winners[0]["network"], "192.168.3.0/24")
        self.assertEqual(winners[0]["bits"], "24")

    def test_masked_candidate_is_marked(self):
        table = route_candidates(run()["events"], device_id="r1")
        crossed = [row for row in table["candidates"] if row["mask"] == "×"]
        for row in crossed:
            self.assertEqual(row["bits"], "—")

    def test_candidate_carries_next_hop(self):
        table = route_candidates(run()["events"], device_id="r2")
        self.assertTrue(any(row["next"] == "直连" for row in table["candidates"]))


class FragmentCardTest(unittest.TestCase):
    def test_three_cards_match_mtu(self):
        cards = fragment_cards(run()["events"])
        self.assertEqual(len(cards), 3)
        self.assertEqual([card["offset"] for card in cards], ["0", "185", "370"])
        self.assertEqual([card["payload"] for card in cards], ["1480 B", "1480 B", "1040 B"])
        self.assertEqual([card["mf"] for card in cards], ["1", "1", "0"])
        self.assertEqual([card["total"] for card in cards], ["1500 B", "1500 B", "1060 B"])

    def test_card_colors_cycle(self):
        cards = fragment_cards(run()["events"])
        for card in cards:
            self.assertTrue(card["tint"].startswith("#"))
            self.assertIn(card["key"], {"frag1", "frag2", "frag3"})


class FeedTest(unittest.TestCase):
    def test_feed_bundles_all_views(self):
        data = feed(run())
        self.assertTrue(data["ok"])
        self.assertEqual(data["path"], ["pc1", "s1", "r1", "r2", "s2", "pc2"])
        self.assertEqual(data["ttl_left"], 62)
        self.assertTrue(data["timeline"])
        self.assertEqual(len(data["fragments"]), 3)
        self.assertTrue(data["candidates"]["candidates"])


if __name__ == "__main__":
    unittest.main()
