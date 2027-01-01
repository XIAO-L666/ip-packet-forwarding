import json
import unittest
from pathlib import Path


CASES = Path(__file__).resolve().parents[1] / "cases"


class InterfaceExamples(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = json.loads((CASES / "l02.json").read_text(encoding="utf-8"))

    def test_forward(self):
        hop = self.data["r1_forward"]
        original = json.loads((CASES / "ipv4/small.json").read_text(encoding="utf-8"))
        self.assertEqual(hop["input"]["packet"], original)
        event, = hop["result"]["events"]
        self.assertEqual(event["route_id"], hop["input"]["route"]["route_id"])
        self.assertEqual(event["packet_id"], original["packet_id"])
        header = original["header"]
        self.assertEqual(event["before"], {k: header[k] for k in ("ttl", "checksum")})
        header["ttl"] -= 1
        header["checksum"] += 256  # 此样例 TTL 字段减少 0x0100，无回卷进位
        self.assertEqual(hop["result"]["packets"], [original])
        self.assertEqual(event["after"], {k: header[k] for k in ("ttl", "checksum")})
        self.assertEqual(self.data["session_excerpt"]["events"],
                         [dict(event, seq=3, sim_time_ms=2)])

    def test_fragment(self):
        task = self.data["fragment_task"]
        request = task["request"]
        self.assertEqual(request["payload_length"] + request["header_length"],
                         (CASES / "ipv4/large.bin").stat().st_size)
        parts = task["response"]["fragments"]
        self.assertEqual([p["total_length"] for p in parts], [1500, 1500, 1060])
        offset = 0
        for i, part in enumerate(parts):
            self.assertEqual(part["fragment_offset"] * 8, offset)
            self.assertEqual(part["mf"], i < len(parts) - 1)
            self.assertEqual(part["total_length"], part["payload_length"] + 20)
            offset += part["payload_length"]
        self.assertEqual(offset, request["payload_length"])

    def test_errors(self):
        drop = self.data["ttl_expired"]
        self.assertEqual((drop["http_status"], drop["response"]["status"]), (200, "dropped"))
        self.assertEqual(drop["response"]["icmp"], {"type": 11, "code": 0})
        self.assertEqual({e["http_status"]: e["response"]["error"]["code"]
                          for e in self.data["api_errors"]},
                         {403: "NO_CONTROL", 404: "NOT_FOUND",
                          409: "REVISION_CONFLICT", 422: "INVALID_INPUT"})
