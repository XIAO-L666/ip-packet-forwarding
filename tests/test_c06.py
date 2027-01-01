import json
import unittest
from base64 import b64decode
from pathlib import Path
from unittest.mock import patch

from engine.ipv4 import (
    Ipv4Fragmenter, Reassembler, build_icmp_error, decode_ipv4, encode_ipv4, icmp_checksum,
)
from simulation import load_case, simulate


CASES = Path(__file__).resolve().parents[1] / "cases"


class ErrorTests(unittest.TestCase):
    def setUp(self):
        _, _, self.case = load_case(CASES / "two_router_six_nodes.json")
        self.topology = self.case["topology"]

    def run_case(self, **params):
        self.case["initial_params"].update(params)
        result = simulate(self.case, Ipv4Fragmenter())
        self.assertFalse(result["ok"])
        json.dumps(result)
        return result["events"]

    def unpack(self, event, kind, code):
        self.assertEqual(event["icmp"], {"type": kind, "code": code})
        report = event["icmp_return"]
        self.assertTrue(report["returned"])
        h, msg = decode_ipv4(b64decode(report["received_base64"]))
        self.assertEqual(h["protocol"], 1)
        self.assertEqual(h["dst_ip"], "192.168.1.2")
        self.assertEqual(msg[:2], bytes([kind, code]))
        self.assertEqual(icmp_checksum(msg), 0)
        return msg

    def test_ttl_before_lookup(self):
        self.topology["routes"] = []
        events = self.run_case(ttl=1, payload_length=12)
        self.assertEqual(events[-1]["device_id"], "r1")
        self.assertEqual(events[-1]["type"], "TTL_EXPIRED")
        msg = self.unpack(events[-1], 11, 0)
        self.assertEqual(msg[16], 1)
        self.assertEqual(msg[28:], bytes(range(8)))
        self.assertEqual(msg[2:4].hex(), "e8ef")

    def test_reverse_route(self):
        event = self.run_case(ttl=2, payload_length=12)[-1]
        self.unpack(event, 11, 0)
        report = event["icmp_return"]
        self.assertEqual(report["path"], ["r2", "r1", "s1", "pc1"])
        self.assertEqual(report["ttl_left"], 63)
        self.assertEqual(decode_ipv4(b64decode(report["packet_base64"]))[0]["ttl"], 64)

    def test_missing_return_route(self):
        self.topology["routes"] = [r for r in self.topology["routes"] if r["device_id"] != "r2"]
        event = self.run_case(ttl=2, payload_length=12)[-1]
        self.assertEqual(event["type"], "TTL_EXPIRED")
        report = event["icmp_return"]
        self.assertFalse(report["returned"])
        self.assertEqual(report["status"], "unreachable")
        self.assertNotIn("received_base64", report)

    def test_unreachable(self):
        self.topology["routes"] = []
        self.unpack(self.run_case(payload_length=12)[-1], 3, 0)

    def test_df(self):
        self.assertNotIn("icmp_return", self.run_case(df=True)[-1])
        for d in self.topology["devices"]:
            for iface in d["interfaces"]:
                if iface["interface_id"] == "if-r1-2":
                    iface["mtu"] = 576
        msg = self.unpack(self.run_case(df=True, payload_length=1000)[-1], 3, 4)
        self.assertEqual(int.from_bytes(msg[4:8], "big"), 576)
        self.assertEqual(msg[16], 64)

    def test_non_initial_fragments_suppressed(self):
        events = self.run_case(ttl=1)
        errors = [e for e in events if e["type"] == "TTL_EXPIRED"]
        self.assertEqual([e["icmp_return"]["status"] for e in errors],
                         ["delivered", "suppressed", "suppressed"])
        self.assertNotIn("icmp", errors[-1])

    def test_reassembly_timeout(self):
        push = Reassembler.push
        for missing in (185, 0):
            def lose_one(cache, raw, now):
                if decode_ipv4(raw)[0]["fragment_offset"] != missing:
                    return push(cache, raw, now)

            with patch.object(Reassembler, "push", lose_one):
                events = self.run_case()
            event = events[-1]
            self.assertEqual(event["type"], "REASSEMBLY_TIMEOUT")
            self.assertEqual(event["device_id"], "pc2")
            self.assertGreaterEqual(event["time_ms"], 30000)
            if missing == 0:
                self.assertNotIn("icmp", event)
            else:
                msg = self.unpack(event, 11, 1)
                self.assertEqual(msg[16], 62)
                self.assertEqual(event["icmp_return"]["path"], ["pc2", "s2", "r2", "r1", "s1", "pc1"])

    def test_short_quote_and_no_recursive_errors(self):
        h, _ = decode_ipv4((CASES / "ipv4/small.bin").read_bytes())
        raw = encode_ipv4(h, b"abc")
        error = build_icmp_error(raw, "192.168.1.1", 11, 0)
        _, msg = decode_ipv4(error)
        self.assertEqual(msg[8:], raw)
        self.assertEqual(icmp_checksum(msg), 0)
        self.assertIsNone(build_icmp_error(error, "192.168.1.2", 3, 0))
