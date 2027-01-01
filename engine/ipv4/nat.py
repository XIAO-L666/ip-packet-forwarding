"""一对一静态 IPv4 NAT。方向由调用方依据内外接口确定。"""

from ipaddress import IPv4Address
from struct import unpack

from .codec import decode_ipv4, encode_ipv4


def _address(value):
    ip = IPv4Address(value)
    if ip.is_unspecified or ip.is_multicast or int(ip) == 0xFFFFFFFF:
        raise ValueError("静态 NAT 需要单播 IPv4 地址")
    return str(ip)


def _transport(h, data, old_ip, new_ip, before, after):
    """仅对承载校验字段的片增量更新伪首部，不改写端口。"""
    protocol = h["protocol"]
    if protocol not in (6, 17):
        return data
    udp = protocol == 17
    start = h["fragment_offset"] * 8
    if not start and not h["mf"]:
        if udp:
            if len(data) < 8 or int.from_bytes(data[4:6], "big") != len(data):
                raise ValueError("UDP 长度无效")
        elif len(data) < 20 or not 20 <= (data[12] >> 4) * 4 <= len(data):
            raise ValueError("TCP 首部长度无效")
    pos = (6 if udp else 16) - start
    if pos < 0 or pos + 2 > len(data):
        return data
    old = int.from_bytes(data[pos:pos + 2], "big")
    before["transport_checksum"] = old
    if udp and old == 0:
        after["transport_checksum"] = 0
        return data
    # RFC 1624，按两个 16 位字替换地址。
    total = old ^ 0xffff
    for a, b in zip(unpack("!HH", IPv4Address(old_ip).packed),
                    unpack("!HH", IPv4Address(new_ip).packed)):
        total += (a ^ 0xffff) + b
    while total >> 16:
        total = (total & 0xffff) + (total >> 16)
    new = total ^ 0xffff
    if udp and new == 0:
        new = 0xffff
    after["transport_checksum"] = new
    return data[:pos] + new.to_bytes(2, "big") + data[pos + 2:]


class StaticNAT:
    """同一组启用的规则生成正反两个索引。未命中时保留原包。"""

    def __init__(self, rules):
        self._tables = {"outbound": {}, "inbound": {}}
        ids = set()
        for rule in rules:
            if type(rule.get("enabled", True)) is not bool:
                raise ValueError("enabled 必须是布尔值")
            if not rule.get("enabled", True):
                continue
            rid = rule["rule_id"]
            inside = _address(rule["inside_ip"])
            outside = _address(rule["outside_ip"])
            if not isinstance(rid, str) or not rid.strip() or rid in ids:
                raise ValueError("静态 NAT 规则 ID 为空或重复")
            if inside == outside or inside in self._tables["outbound"] or outside in self._tables["inbound"]:
                raise ValueError("静态 NAT 需要一对一映射且内外地址不同")
            ids.add(rid)
            self._tables["outbound"][inside] = (rid, outside)
            self._tables["inbound"][outside] = (rid, inside)

    def translate(self, packet: bytes, direction: str):
        if direction not in self._tables:
            raise ValueError("方向须为 outbound 或 inbound")
        h, data = decode_ipv4(packet)
        field = "src_ip" if direction == "outbound" else "dst_ip"
        old = h[field]
        before = {k: h[k] for k in ("src_ip", "dst_ip", "checksum")}
        after = before.copy()
        match = self._tables[direction].get(old)
        if not match:
            return packet, dict(type="NAT_MISS", direction=direction, rule_id=None,
                                before=before, after=after, reason="无匹配的静态映射，保留原包")
        rid, new = match
        data = _transport(h, data, old, new, before, after)
        h[field] = after[field] = new
        raw = encode_ipv4(h, data)
        after["checksum"] = int.from_bytes(raw[10:12], "big")
        return raw, dict(type="NAT_TRANSLATE", direction=direction, rule_id=rid,
                         before=before, after=after, reason=f"静态 NAT 改写 {field}")
