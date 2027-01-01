"""教学仿真中的 ICMPv4 差错报文，输入输出均为 IPv4 数据报。"""

from ipaddress import IPv4Address
from struct import pack

from .codec import decode_ipv4, encode_ipv4


def icmp_checksum(message: bytes) -> int:
    """反码求和。奇数长度只在计算时补零。"""
    padded = message + (b"\x00" if len(message) % 2 else b"")
    total = sum(padded[::2]) * 256 + sum(padded[1::2])
    while total >> 16:
        total = (total & 65535) + (total >> 16)
    return total ^ 65535


def build_icmp_error(original: bytes, source: str, kind: int, code: int, *, mtu=None):
    """引用入站首部及最多 8 B 载荷。需抑制差错时返回 None。"""
    header, data = decode_ipv4(original)
    if (kind, code) not in {(11, 0), (11, 1), (3, 0), (3, 4)}:
        raise ValueError("不支持的 ICMP 差错类型或代码")
    if header["fragment_offset"] or (
        header["protocol"] == 1 and data and data[0] in {3, 4, 5, 11, 12}
    ):
        return None
    for address in (header["src_ip"], header["dst_ip"]):
        ip = IPv4Address(address)
        if ip.is_multicast or ip.is_unspecified or int(ip) == 0xFFFFFFFF:
            return None
    if (kind, code) == (3, 4):
        if type(mtu) is not int or not 68 <= mtu <= 65535:
            raise ValueError("ICMP 3/4 需要有效的下一跳 MTU")
    elif mtu is not None:
        raise ValueError("只有 ICMP 3/4 可携带下一跳 MTU")
    message = pack("!BBHI", kind, code, 0, mtu or 0) + original[:28]
    message = message[:2] + pack("!H", icmp_checksum(message)) + message[4:]
    outer = dict(version=4, ihl=5, dscp=0, ecn=0, identification=0,
                 df=False, mf=False, fragment_offset=0, ttl=64, protocol=1,
                 src_ip=source, dst_ip=header["src_ip"])
    return encode_ipv4(outer, message)
