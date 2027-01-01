import unittest
from pathlib import Path

from engine.ipv4 import (
    FragmentConflict, Ipv4Fragmenter, Reassembler, decode_ipv4, encode_ipv4, fragment_packet,
)
from simulation import build_session, load_case, simulate


CASES = Path(__file__).resolve().parents[1] / "cases"
RAW = (CASES / "ipv4/large.bin").read_bytes()
FIRST, MIDDLE, LAST = fragment_packet(RAW, 1500)


def changed(raw, **fields):
    header, payload = decode_ipv4(raw)
    return encode_ipv4({**header, **fields}, payload)


class ReassemblyTests(unittest.TestCase):
    def test_reverse_duplicates_and_late_replay(self):
        cache = Reassembler()
        stream = [LAST, LAST, MIDDLE, FIRST, FIRST, MIDDLE, LAST]
        results = [cache.push(raw, i) for i, raw in enumerate(stream)]
        self.assertEqual([x for x in results if x], [RAW])
        self.assertEqual(cache.expire(30000), [])

    def test_timeout_not_extended_by_duplicates(self):
        cache = Reassembler(timeout_ms=10)
        cache.push(FIRST, 2)
        cache.push(LAST, 7)
        cache.push(FIRST, 11)
        self.assertEqual(cache.expire(12), [("192.168.1.2", "192.168.3.2", 253, 2)])
        self.assertIsNone(cache.push(MIDDLE, 13))
        self.assertEqual(cache.expire(23), [("192.168.1.2", "192.168.3.2", 253, 2)])

    def test_conflicting_group_discarded(self):
        for bad in [FIRST[:-1] + b"x", changed(MIDDLE, fragment_offset=184)]:
            cache = Reassembler()
            cache.push(FIRST, 0)
            with self.assertRaises(FragmentConflict):
                cache.push(bad, 1)
            for part in (MIDDLE, LAST, FIRST):
                self.assertIsNone(cache.push(part, 2))
            self.assertEqual(cache.expire(30000), [])

    def test_four_tuple_isolation(self):
        for update in (dict(identification=9), dict(src_ip="192.168.1.3"),
                       dict(dst_ip="192.168.3.3"), dict(protocol=254)):
            cache = Reassembler()
            cache.push(FIRST, 0)
            cache.push(LAST, 1)
            self.assertIsNone(cache.push(changed(MIDDLE, **update), 2))
            self.assertEqual(cache.push(MIDDLE, 3), RAW)

    def test_second_split_reverse(self):
        cache = Reassembler()
        pieces = [p for part in (FIRST, MIDDLE, LAST) for p in fragment_packet(part, 576)]
        self.assertEqual(len(pieces), 8)
        results = [cache.push(p, i) for i, p in enumerate(reversed(pieces))]
        self.assertEqual(results, [None] * 7 + [RAW])


class RoutingIntegration(unittest.TestCase):
    def setUp(self):
        _, _, self.case = load_case(CASES / "two_router_six_nodes.json")
        self.r1_exit = next(i for d in self.case["topology"]["devices"]
                            for i in d["interfaces"] if i["interface_id"] == "if-r1-2")
        self.protocol = Ipv4Fragmenter()

    def test_contract(self):
        parts = self.protocol.fragment(4000, 20, 1500, False, "P1")["fragments"]
        self.assertEqual([p["offset"] for p in parts], [0, 185, 370])
        self.assertEqual(parts[2]["packet_id"], "P1-3")
        self.assertTrue(self.protocol.fragment(4000, 20, 1500, True, "P1")["blocked"])

    def test_sessions_and_reset(self):
        for mtu, count in [(1500, 3), (576, 8)]:
            self.r1_exit["mtu"] = mtu
            session = build_session(self.case, protocol=self.protocol)
            result = session.result()
            self.assertTrue(result["ok"])
            self.assertEqual(result["ttl_left"], 62)
            events = result["events"]
            kinds = [e["type"] for e in events]
            self.assertEqual(kinds.count("FRAGMENT_RECEIVED"), count)
            self.assertEqual(kinds.count("REASSEMBLED"), 1)
            self.assertEqual(kinds.count("DELIVER"), 1)
            self.assertEqual(kinds[-2:], ["REASSEMBLED", "DELIVER"])
            self.assertEqual(events[-2]["after"], decode_ipv4(changed(RAW, ttl=62))[0])
            for e in events:
                if e["type"] == "TTL_DECREMENT":
                    self.assertEqual(e["before"]["ttl"], e["after"]["ttl"] + 1)
                    self.assertNotEqual(e["before"]["checksum"], e["after"]["checksum"])
            session.reset()
            self.assertEqual(session.result(), result)

    def test_source_and_router_df(self):
        self.r1_exit["mtu"] = 576
        for size, device in [(4000, "pc1"), (1000, "r1")]:
            self.case["initial_params"].update(df=True, payload_length=size)
            result = simulate(self.case, self.protocol)
            self.assertFalse(result["ok"])
            event = result["events"][-1]
            self.assertEqual(event["device_id"], device)
            self.assertEqual(event["type"], "FRAGMENT_BLOCKED")
            if device == "pc1":
                self.assertNotIn("icmp", event)
            else:
                self.assertEqual(event["icmp"], {"type": 3, "code": 4})
