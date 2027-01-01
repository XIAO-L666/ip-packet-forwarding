import base64
import json
import unittest
from ipaddress import IPv4Address
from pathlib import Path


CASES = Path(__file__).resolve().parents[1] / "cases" / "ipv4"


class PacketSamples(unittest.TestCase):
    def check_sample(self, name, ident, payload):
        packet = json.loads((CASES / f"{name}.json").read_text(encoding="utf-8"))
        raw = (CASES / f"{name}.bin").read_bytes()
        self.assertEqual(packet["packet_id"], name)
        self.assertEqual(base64.b64decode(packet["payload_base64"], validate=True), payload)
        self.assertEqual(raw[20:], payload)
        words = [int.from_bytes(raw[i:i+2], "big") for i in range(0, 20, 2)]
        self.assertEqual(sum(words) % 65535, 0, "IPv4 header checksum")
        self.assertEqual(words[:5], [0x4500, len(payload) + 20, ident, 0, 0x40FD])
        self.assertEqual(packet["header"], dict(
            version=4, ihl=5, dscp=0, ecn=0, total_length=len(raw),
            identification=ident, df=False, mf=False, fragment_offset=0,
            ttl=64, protocol=253, checksum=words[5],
            src_ip="192.168.1.2", dst_ip="192.168.3.2",
        ))
        self.assertEqual(str(IPv4Address(raw[12:16])), packet["header"]["src_ip"])
        self.assertEqual(str(IPv4Address(raw[16:20])), packet["header"]["dst_ip"])

    def test_small(self):
        self.check_sample("small", 1, b"Hello, IPv4!")

    def test_large(self):
        self.check_sample("large", 2, (bytes(range(256)) * 16)[:4000])
