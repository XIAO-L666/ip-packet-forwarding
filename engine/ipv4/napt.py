"""C11：每个实验独立的 TCP/UDP 端口映射。仅处理未分片数据报。"""

from ipaddress import IPv4Address
from struct import pack, unpack_from

from .codec import decode_ipv4, encode_ipv4
from .icmp import icmp_checksum as internet_checksum
from .nat import _address


def _checksum(h, segment):
    pseudo = (IPv4Address(h["src_ip"]).packed + IPv4Address(h["dst_ip"]).packed
              + pack("!BBH", 0, h["protocol"], len(segment)))
    return internet_checksum(pseudo + segment)


def transport_packet(src, dst, sport, dport, proto=6, payload=b"C11", *, ttl=64, identification=11):
    header = dict(version=4, ihl=5, dscp=0, ecn=0, identification=identification, df=True,
                  mf=False, fragment_offset=0, ttl=ttl, protocol=proto, src_ip=src, dst_ip=dst)
    if proto == 6:
        segment = pack("!HHIIHHHH", sport, dport, 1, 1, 0x5018, 4096, 0, 0) + payload
        pos = 16
    elif proto == 17:
        segment = pack("!HHHH", sport, dport, 8 + len(payload), 0) + payload
        pos = 6
    else:
        raise ValueError("演示支持 TCP 或 UDP")
    checksum = _checksum(header, segment)
    if proto == 17 and not checksum:
        checksum = 65535
    return encode_ipv4(header, segment[:pos] + pack("!H", checksum) + segment[pos + 2:])


def _fields(h, data):
    if h["mf"] or h["fragment_offset"]:
        raise ValueError("NAPT 暂不支持分片")
    protocol = h["protocol"]
    if protocol == 17:
        if len(data) < 8 or unpack_from("!H", data, 4)[0] != len(data):
            raise ValueError("UDP 长度无效")
        pos = 6
    elif protocol == 6:
        if len(data) < 20 or not 20 <= (data[12] >> 4) * 4 <= len(data):
            raise ValueError("TCP 首部长度无效")
        pos = 16
    else:
        raise ValueError("NAPT 需要真实 TCP 或 UDP 首部")
    checksum = unpack_from("!H", data, pos)[0]
    if (protocol == 6 or checksum) and _checksum(h, data):
        raise ValueError("传输层校验和错误")
    src, dst = unpack_from("!HH", data)
    return pos, dict(src_ip=h["src_ip"], dst_ip=h["dst_ip"], src_port=src,
                     dst_port=dst, checksum=h["checksum"], transport_checksum=checksum)


class NAPT:
    """同协议、同内网 IP 和端口复用映射，回程按协议和外部端口反查。"""

    def __init__(self, outside_ip, first_port=62001, last_port=65535):
        if not (type(first_port) is int and type(last_port) is int
                and 1 <= first_port <= last_port <= 65535):
            raise ValueError("端口范围应在 1 到 65535 之间且起点不大于终点")
        self.outside_ip = _address(outside_ip)
        self.first_port, self.last_port = first_port, last_port
        self.reset()

    def reset(self):
        self._forward = {}
        self._reverse = {}
        self._next = {6: self.first_port, 17: self.first_port}

    def translate(self, packet, direction):
        """返回 (输出数据报或 None, 事件)。未命中与耗尽均无输出包。"""
        if direction not in ("outbound", "inbound"):
            raise ValueError("方向须为 outbound 或 inbound")
        h, data = decode_ipv4(packet)
        pos, before = _fields(h, data)
        proto = h["protocol"]
        event = dict(direction=direction, protocol=proto, before=before, after={})
        outbound = direction == "outbound"
        if outbound:
            endpoint = (proto, h["src_ip"], before["src_port"])
            port = self._forward.get(endpoint)
            created = port is None
            if created:
                port = self._next[proto]
                if port > self.last_port:
                    return None, dict(event, type="NAPT_EXHAUSTED", reason="该协议的外部端口已用完")
                self._forward[endpoint] = port
                self._reverse[proto, port] = endpoint
                self._next[proto] += 1
            new_ip, new_port = self.outside_ip, port
            reason = "新建端口映射" if created else "复用端口映射"
        else:
            port = before["dst_port"]
            endpoint = self._reverse.get((proto, port))
            if h["dst_ip"] != self.outside_ip or endpoint is None:
                return None, dict(event, type="NAPT_MISS", reason="未命中外部地址、协议和端口映射")
            _, new_ip, new_port = endpoint
            reason = "按协议和外部端口反查内网主机"

        h["src_ip" if outbound else "dst_ip"] = new_ip
        segment = bytearray(data)
        offset = 0 if outbound else 2
        segment[offset:offset+2] = pack("!H", new_port)
        if proto == 6 or before["transport_checksum"]:
            segment[pos:pos+2] = bytes(2)
            value = _checksum(h, segment)
            segment[pos:pos+2] = pack("!H", (value or 65535) if proto == 17 else value)
        raw = encode_ipv4(h, bytes(segment))
        _, after = _fields(*decode_ipv4(raw))
        return raw, dict(event, type="NAPT_TRANSLATE", after=after, reason=reason,
                         mapping_id=f"{proto}/{self.outside_ip}:{port}")
