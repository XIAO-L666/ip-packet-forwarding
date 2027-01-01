import json
import unittest
from pathlib import Path

from engine.ipv4 import (
    FragmentationNeeded, decode_ipv4, decrement_ttl, encode_ipv4,
    fragment_packet, plan_fragments,
)


CASES = Path(__file__).resolve().parents[1] / "cases"
LARGE = (CASES / "ipv4/large.bin").read_bytes()
HEADER, DATA = decode_ipv4(LARGE)


class FragmentTests(unittest.TestCase):
    def check_parts(self, packets, mtu, original):
        header, payload = decode_ipv4(original)
        pos = 0
        for i, raw in enumerate(packets):
            h, data = decode_ipv4(raw)  # 同时验证首部校验和和实际总长
            self.assertLessEqual(len(raw), mtu)
            self.assertEqual(h["fragment_offset"] * 8, pos)
            self.assertEqual(h["mf"], i < len(packets) - 1)
            if h["mf"]:
                self.assertEqual(len(data) % 8, 0)
                self.assertGreater(len(data), 0)
            for key in ("identification", "src_ip", "dst_ip", "protocol", "ttl", "df"):
                self.assertEqual(h[key], header[key])
            self.assertEqual(data, payload[pos:pos + len(data)])
            pos += len(data)
        self.assertEqual(pos, len(payload))

    def test_l02_table_and_wire(self):
        task = json.loads((CASES / "l02.json").read_text(encoding="utf8"))["fragment_task"]
        request = task["request"].copy()
        request.pop("detail")
        self.assertEqual(plan_fragments(**request), task["response"]["fragments"])
        parts = fragment_packet(LARGE, 1500)
        self.assertEqual([len(p) for p in parts], [1500, 1500, 1060])
        self.assertEqual([decode_ipv4(p)[0]["fragment_offset"] for p in parts], [0, 185, 370])
        self.check_parts(parts, 1500, LARGE)

    def test_t03_matrix(self):
        for mtu, count in [(576, 8), (1500, 3), (9000, 1)]:
            for df in (False, True):
                with self.subTest(mtu=mtu, df=df):
                    raw = encode_ipv4(dict(HEADER, df=df), DATA)
                    if df and mtu < len(raw):
                        with self.assertRaises(FragmentationNeeded) as caught:
                            fragment_packet(raw, mtu)
                        self.assertEqual((caught.exception.total_length, caught.exception.mtu),
                                         (4020, mtu))
                    else:
                        parts = fragment_packet(raw, mtu)
                        self.assertEqual(len(parts), count)
                        self.check_parts(parts, mtu, raw)
                        if count == 1:
                            self.assertEqual(parts, [raw])

    def test_exact_fit_and_one_byte_over(self):
        for n, sizes in [(0, [20]), (1480, [1500]), (1481, [1500, 21]),
                         (2960, [1500, 1500]), (2961, [1500, 1500, 21])]:
            raw = encode_ipv4(HEADER, DATA[:n])
            parts = fragment_packet(raw, 1500)
            self.assertEqual(list(map(len, parts)), sizes)
            self.check_parts(parts, 1500, raw)

    def test_unaligned_mtu(self):
        raw = encode_ipv4(HEADER, DATA[:1108])
        parts = fragment_packet(raw, 576)
        self.assertEqual(list(map(len, parts)), [572, 576])
        self.check_parts(parts, 576, raw)

    def test_router_does_not_decrement_twice(self):
        forwarded = decrement_ttl(LARGE)
        parts = [child for p in fragment_packet(forwarded, 1500)
                 for child in fragment_packet(p, 576)]
        self.assertEqual(len(parts), 8)
        self.check_parts(parts, 576, forwarded)

    def test_df_exact_fit_and_smaller_exit(self):
        raw = encode_ipv4(dict(HEADER, df=True), DATA[:1000])
        self.assertEqual(fragment_packet(raw, 1020), [raw])
        with self.assertRaises(FragmentationNeeded):
            fragment_packet(decrement_ttl(raw), 576)

    def test_maximum_datagram(self):
        raw = encode_ipv4(HEADER, bytes(65515))
        self.check_parts(fragment_packet(raw, 576), 576, raw)

    def test_invalid_inputs(self):
        for args in [(-1, 1500), (65516, 1500), (8, 27), (1, 19), (10, 1.5), (8, 576, 1)]:
            with self.subTest(args=args), self.assertRaises(ValueError):
                plan_fragments(*args)
        with self.assertRaises(ValueError):
            plan_fragments(4000, 1500, header_length=24)
        for h in [dict(HEADER, mf=True), dict(HEADER, fragment_offset=8191)]:
            with self.assertRaises(ValueError):
                fragment_packet(encode_ipv4(h, b"x"), 1500)
