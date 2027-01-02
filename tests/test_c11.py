import unittest
from ipaddress import IPv4Address
from struct import pack, unpack_from

from demo_c11 import HOSTS, OUTSIDE, SERVER, demo, packet
from engine.ipv4 import NAPT, decode_ipv4, encode_ipv4, fragment_packet


class PortMappingTests(unittest.TestCase):
    def setUp(self):
        self.nat = NAPT(OUTSIDE, 62001, 62002)

    def send(self, host, proto=6):
        return self.nat.translate(packet(host, SERVER, 52341, 443, proto), "outbound")

    def reply(self, port, proto=6, dst=OUTSIDE):
        return self.nat.translate(packet(SERVER, dst, 443, port, proto), "inbound")

    def test_reversed_replies_and_timeline(self):
        for proto in (6, 17):
            trace = demo(proto)
            self.assertEqual([row["after"] for row in trace["timeline"]],
                             [OUTSIDE + ":62001", OUTSIDE + ":62002",
                              HOSTS[1] + ":52341", HOSTS[0] + ":52341"])
            a, b, rb, ra = trace["events"]
            self.assertEqual(a["mapping_id"], ra["mapping_id"])
            self.assertEqual(b["mapping_id"], rb["mapping_id"])

    def test_reuse_and_exhaustion(self):
        a = self.send(HOSTS[0])
        self.send(HOSTS[1])
        raw, event = self.send("192.168.1.12")
        self.assertIsNone(raw)
        self.assertEqual(event["type"], "NAPT_EXHAUSTED")
        self.assertEqual(a[0], self.send(HOSTS[0])[0])
        self.assertEqual(decode_ipv4(self.reply(62002)[0])[0]["dst_ip"], HOSTS[1])

    def test_protocol_separation(self):
        self.send(HOSTS[0], 6)
        self.send(HOSTS[1], 17)
        for proto, host in zip((6, 17), HOSTS):
            self.assertEqual(decode_ipv4(self.reply(62001, proto)[0])[0]["dst_ip"], host)

    def test_miss_and_reset(self):
        self.send(HOSTS[0])
        self.assertIsNone(self.reply(62001, dst="203.0.113.6")[0])
        self.assertIsNone(self.reply(62002)[0])
        self.nat.reset()
        self.assertEqual(self.reply(62001)[1]["type"], "NAPT_MISS")
        self.assertEqual(self.send(HOSTS[1])[1]["after"]["src_port"], 62001)

    def test_wire_checksums(self):
        for proto in (6, 17):
            for raw, event in [self.send(HOSTS[0], proto), self.reply(62001, proto)]:
                h, segment = decode_ipv4(raw)
                self.assertEqual(h["ttl"], 64)
                self.assertTrue(segment.endswith(b"C11"))
                self.assertEqual(unpack_from("!HH", segment),
                                 (event["after"]["src_port"], event["after"]["dst_port"]))
                data = (IPv4Address(h["src_ip"]).packed + IPv4Address(h["dst_ip"]).packed
                        + pack("!BBH", 0, proto, len(segment)) + segment + b"\0")
                total = sum(int.from_bytes(data[i:i+2], "big") for i in range(0, len(data), 2))
                self.assertEqual(total % 65535, 0)

    def test_udp_checksum_disabled(self):
        raw = packet(HOSTS[0], SERVER, 52341, 443, 17)
        output, _ = self.nat.translate(raw[:26] + bytes(2) + raw[28:], "outbound")
        self.assertEqual(output[26:28], bytes(2))

    def test_invalid_inputs_do_not_allocate(self):
        raw = packet(HOSTS[0], SERVER, 52341, 443, payload=bytes(120))
        h, data = decode_ipv4(raw)
        parts = fragment_packet(encode_ipv4(dict(h, df=False), data), 68)
        for bad in [*parts, raw[:-1] + b"x"]:
            with self.assertRaises(ValueError):
                self.nat.translate(bad, "outbound")
        self.assertIsNone(self.reply(62001)[0])
        with self.assertRaises(ValueError):
            NAPT(OUTSIDE, 65536, 65536)
