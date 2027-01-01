import base64
import json
import unittest
from pathlib import Path

from engine.ipv4 import TTLExpired, decode_ipv4, decrement_ttl, encode_ipv4, header_checksum


CASES = Path(__file__).resolve().parents[1] / "cases"
SMALL = (CASES / "ipv4/small.bin").read_bytes()


class IPv4Codec(unittest.TestCase):
    def test_c01_wire_images(self):
        for name in ("small", "large"):
            with self.subTest(name=name):
                example = json.loads((CASES / f"ipv4/{name}.json").read_text(encoding="utf8"))
                raw = (CASES / f"ipv4/{name}.bin").read_bytes()
                payload = base64.b64decode(example["payload_base64"])
                self.assertEqual(decode_ipv4(raw), (example["header"], payload))
                self.assertEqual(encode_ipv4(example["header"], payload), raw)
                self.assertEqual(header_checksum(raw[:20]), 0)

    def test_two_hops(self):
        expected = json.loads((CASES / "l02.json").read_text(encoding="utf8"))
        r1 = decrement_ttl(SMALL)
        r2 = decrement_ttl(r1)
        self.assertEqual(decode_ipv4(r1)[0], expected["r1_forward"]["result"]["packets"][0]["header"])
        for packet, ttl, checksum in [(SMALL, 64, 0xF48B), (r1, 63, 0xF58B), (r2, 62, 0xF68B)]:
            header, _ = decode_ipv4(packet)
            self.assertEqual((header["ttl"], header["checksum"]), (ttl, checksum))
            self.assertEqual(packet[:8] + packet[9:10] + packet[12:],
                             SMALL[:8] + SMALL[9:10] + SMALL[12:])

    def test_ttl_boundary(self):
        h, data = decode_ipv4(SMALL)
        self.assertEqual(decrement_ttl(encode_ipv4(dict(h, ttl=2), data)),
                         encode_ipv4(dict(h, ttl=1), data))
        for ttl in (0, 1):
            with self.assertRaises(TTLExpired):
                decrement_ttl(encode_ipv4(dict(h, ttl=ttl), data))

    def test_bit_fields(self):
        h, _ = decode_ipv4(SMALL)
        for df, mf, offset, wire in [(True, False, 0, b"\x40\x00"),
                                     (False, True, 185, b"\x20\xb9")]:
            fields = dict(dscp=46, ecn=3, df=df, mf=mf, fragment_offset=offset)
            raw = encode_ipv4(dict(h, **fields), bytes(8))
            self.assertEqual(raw[1], 0xBB)
            self.assertEqual(raw[6:8], wire)
            parsed, _ = decode_ipv4(raw)
            self.assertEqual({k: parsed[k] for k in fields}, fields)

    def test_length_limits_and_recalculation(self):
        h, _ = decode_ipv4(SMALL)
        for n in (0, 1, 65515):
            raw = encode_ipv4(h, bytes(n))
            self.assertEqual(len(raw), n + 20)
            self.assertEqual(decode_ipv4(raw)[1], bytes(n))
        self.assertEqual(h["total_length"], 32)
        with self.assertRaises(ValueError):
            encode_ipv4(h, bytes(65516))

    def test_checksum_covers_header_only(self):
        with self.assertRaisesRegex(ValueError, "校验和"):
            decrement_ttl(SMALL[:8] + b"\x01" + SMALL[9:])
        self.assertEqual(decode_ipv4(SMALL[:-1] + b"?")[1], b"Hello, IPv4?")

    def test_invalid_datagrams(self):
        for raw in (SMALL[:19], SMALL[:-1], SMALL + b"x", b"\x65" + SMALL[1:],
                    b"\x44" + SMALL[1:], SMALL[:6] + b"\x80" + SMALL[7:]):
            with self.subTest(raw=raw), self.assertRaises(ValueError):
                decode_ipv4(raw)
        with self.assertRaisesRegex(ValueError, "选项"):
            decode_ipv4(b"\x46" + SMALL[1:])

    def test_invalid_fields(self):
        h, _ = decode_ipv4(SMALL)
        for field, value in [("ttl", -1), ("ttl", 256), ("protocol", 256), ("ihl", 6),
                             ("dscp", 64), ("ecn", 4), ("fragment_offset", 8192),
                             ("src_ip", "300.0.0.1"), ("df", "false")]:
            with self.subTest(field=field), self.assertRaises(ValueError):
                encode_ipv4({**h, field: value}, b"")
