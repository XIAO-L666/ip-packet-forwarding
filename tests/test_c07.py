import json
import unittest
from ipaddress import IPv4Address
from pathlib import Path
from struct import pack

from engine.ipv4 import (
    Ipv4Fragmenter, Reassembler, StaticNAT, decode_ipv4, encode_ipv4, fragment_packet,
)
from simulation import simulate


CASES = Path(__file__).resolve().parents[1] / "cases"
RULE = dict(rule_id="R1-NAT-1", inside_ip="192.168.1.2", outside_ip="10.0.0.1")
SMALL = (CASES / "ipv4/small.bin").read_bytes()


def checksum(h, data):
    # 使用完整伪首部独立复算，不依赖 NAT 的增量更新。
    pseudo = (IPv4Address(h["src_ip"]).packed + IPv4Address(h["dst_ip"]).packed
              + pack("!BBH", 0, h["protocol"], len(data)))
    raw = pseudo + data + bytes(len(data) % 2)
    total = sum(int.from_bytes(raw[i:i + 2], "big") for i in range(0, len(raw), 2))
    while total > 65535:
        total = total // 65536 + total % 65536
    return 65535 - total


def sample(protocol, inbound=False, disabled=False):
    h, _ = decode_ipv4(SMALL)
    h["protocol"] = protocol
    if inbound:
        h["src_ip"], h["dst_ip"] = h["dst_ip"], RULE["outside_ip"]
    payload = bytes(range(103))
    ports = (80, 52341) if inbound else (52341, 80)
    if protocol == 17:
        segment = pack("!HHHH", *ports, 8 + len(payload), 0) + payload
        pos = 6
    else:
        segment = pack("!HHIIHHHH", *ports, 1, 0, 0x5010, 4096, 0, 0) + payload
        pos = 16
    if not disabled:
        value = checksum(h, segment)
        segment = segment[:pos] + pack("!H", value) + segment[pos + 2:]
    return encode_ipv4(h, segment)


class StaticTranslation(unittest.TestCase):
    def setUp(self):
        self.nat = StaticNAT([RULE])

    def test_transport_checksums(self):
        for protocol in (6, 17):
            for direction in ("outbound", "inbound"):
                inbound = direction == "inbound"
                raw = sample(protocol, inbound)
                before, original = decode_ipv4(raw)
                self.assertEqual(checksum(before, original), 0)
                output, event = self.nat.translate(raw, direction)
                after, translated = decode_ipv4(output)
                self.assertEqual(checksum(after, translated), 0)
                self.assertEqual(original[:4], translated[:4])
                self.assertEqual(before["ttl"], after["ttl"])
                self.assertNotEqual(event["before"]["transport_checksum"],
                                    event["after"]["transport_checksum"])
                self.assertEqual(after["dst_ip" if inbound else "src_ip"],
                                 RULE["inside_ip" if inbound else "outside_ip"])

    def test_udp_zero_preserved(self):
        packet = sample(17, disabled=True)
        result, _ = self.nat.translate(packet, "outbound")
        self.assertEqual(result[20:], packet[20:])

    def test_fragment_translation_equivalence(self):
        for protocol in (6, 17):
            packet = sample(protocol)
            expected, _ = self.nat.translate(packet, "outbound")
            cache = Reassembler()
            for i, part in enumerate(reversed(fragment_packet(packet, 68))):
                raw, _ = self.nat.translate(part, "outbound")
                output = cache.push(raw, i)
            self.assertEqual(output, expected)

    def test_miss_and_disabled(self):
        for nat, direction in [(self.nat, "inbound"), (StaticNAT([dict(RULE, enabled=False)]), "outbound")]:
            raw, event = nat.translate(SMALL, direction)
            self.assertEqual(raw, SMALL)
            self.assertEqual(event["type"], "NAT_MISS")
            self.assertEqual(event["before"], event["after"])

    def test_invalid_rules_and_direction(self):
        for other in [dict(RULE, rule_id="other", inside_ip="192.168.1.3"),
                      dict(RULE, rule_id="other", outside_ip="10.0.0.3"),
                      dict(RULE, inside_ip="not-an-ip")]:
            with self.assertRaises(ValueError):
                StaticNAT([RULE, other])
        with self.assertRaises(ValueError):
            self.nat.translate(SMALL, "unknown")

    def test_cases_and_ui_records(self):
        saved = json.loads((CASES / "nat_events.json").read_text(encoding="utf8"))
        for direction in ("outbound", "inbound"):
            case = json.loads((CASES / f"nat_{direction}.json").read_text(encoding="utf8"))
            for length in (12, 4000):
                case["initial_params"]["payload_length"] = length
                result = simulate(case, Ipv4Fragmenter())
                self.assertTrue(result["ok"])
                self.assertEqual(result["ttl_left"], 62)
                self.assertEqual(result["path"][-1], "pc1" if direction == "inbound" else "pc2")
                events = result["events"]
                self.assertEqual(sum(e["type"] == "DELIVER" for e in events), 1)
                changes = [e for e in events if e["type"] == "NAT_TRANSLATE"]
                self.assertEqual(len(changes), 1 if length == 12 else 3)
                if length == 12:
                    self.assertEqual(changes[0], saved[direction])
                for event in changes:
                    self.assertEqual(event["direction"], direction)
                    self.assertEqual(event["rule_id"], RULE["rule_id"])
                    self.assertNotEqual(event["before"]["checksum"], event["after"]["checksum"])
                    self.assertNotIn("transport_checksum", event["after"])

    def test_wrong_inside_interface_bypasses_nat(self):
        case = json.loads((CASES / "nat_outbound.json").read_text(encoding="utf8"))
        nat = next(d["nat"] for d in case["topology"]["devices"] if d.get("nat"))
        nat["inside_interface_id"], nat["outside_interface_id"] = "if-r1-2", "if-r1-1"
        result = simulate(case, Ipv4Fragmenter())
        self.assertTrue(result["ok"])
        self.assertFalse(any(e["type"] == "NAT_TRANSLATE" for e in result["events"]))
