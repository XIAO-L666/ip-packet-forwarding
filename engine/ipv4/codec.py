"""无选项 IPv4 首部。字段名沿用 C01，长度用字节，偏移用 8 字节。"""

from collections.abc import Mapping
from ipaddress import IPv4Address
from struct import Struct


_HEADER = Struct("!BBHHHBBH4s4s")
_WORDS = Struct("!10H")


class TTLExpired(ValueError):
    """路由器不能继续转发此包。调度器据此进入差错处理。"""


def header_checksum(header: bytes) -> int:
    """计算 20 B 首部的反码校验和。生成时先清零校验字段，验证时应返回 0。"""
    if len(header) != _HEADER.size:
        raise ValueError("首部长度必须为 20 B")
    total = sum(_WORDS.unpack(header))
    while total >> 16:
        total = (total & 0xFFFF) + (total >> 16)
    return total ^ 0xFFFF


def _uint(value: object, width: int, field: str) -> int:
    if type(value) is not int or not 0 <= value < (1 << width):
        raise ValueError(f"{field} 必须为 {width} 位无符号整数")
    return value


def _check_format(version: int, ihl: int) -> None:
    if version != 4:
        raise ValueError("仅支持 IPv4")
    if ihl < 5:
        raise ValueError("IHL 不能小于 5")
    if ihl > 5:
        raise ValueError("暂不支持 IPv4 选项")


def encode_ipv4(header: Mapping, payload: bytes) -> bytes:
    """按网络字节序编码。总长度与校验和从实际内容重新计算，不改动输入。"""
    if not isinstance(payload, bytes):
        raise TypeError("payload 必须是 bytes")
    _check_format(_uint(header["version"], 4, "version"), _uint(header["ihl"], 4, "ihl"))
    total = _uint(_HEADER.size + len(payload), 16, "total_length")
    tos = (_uint(header["dscp"], 6, "dscp") << 2) | _uint(header["ecn"], 2, "ecn")
    df, mf = header["df"], header["mf"]
    if type(df) is not bool or type(mf) is not bool:
        raise ValueError("df 和 mf 必须为布尔值")
    flags_offset = (df << 14) | (mf << 13) | _uint(header["fragment_offset"], 13, "fragment_offset")
    raw = _HEADER.pack(
        0x45, tos, total, _uint(header["identification"], 16, "identification"),
        flags_offset, _uint(header["ttl"], 8, "ttl"), _uint(header["protocol"], 8, "protocol"),
        0, IPv4Address(header["src_ip"]).packed, IPv4Address(header["dst_ip"]).packed,
    )
    return raw[:10] + header_checksum(raw).to_bytes(2, "big") + raw[12:] + payload


def decode_ipv4(packet: bytes) -> tuple[dict, bytes]:
    """严格解析一个完整数据报，拒绝截断、尾随字节和损坏的首部。"""
    if not isinstance(packet, bytes):
        raise TypeError("packet 必须是 bytes")
    if len(packet) < _HEADER.size:
        raise ValueError("IPv4 首部不足 20 B")
    first, tos, total, ident, flags, ttl, proto, checksum, src, dst = _HEADER.unpack_from(packet)
    _check_format(first >> 4, first & 15)
    if total != len(packet):
        raise ValueError("IPv4 总长度与数据报长度不符")
    if flags & 0x8000:
        raise ValueError("IPv4 保留标志位必须为 0")
    if header_checksum(packet[:_HEADER.size]) != 0:
        raise ValueError("IPv4 首部校验和错误")
    header = dict(
        version=4, ihl=5, dscp=tos >> 2, ecn=tos & 3, total_length=total,
        identification=ident, df=bool(flags & 0x4000), mf=bool(flags & 0x2000),
        fragment_offset=flags & 0x1FFF, ttl=ttl, protocol=proto, checksum=checksum,
        src_ip=str(IPv4Address(src)), dst_ip=str(IPv4Address(dst)),
    )
    return header, packet[_HEADER.size:]


def decrement_ttl(packet: bytes) -> bytes:
    """仅供路由器每次转发调用一次。源端、交换机及本地接收均不调用。"""
    header, payload = decode_ipv4(packet)
    if header["ttl"] <= 1:
        raise TTLExpired("TTL_EXPIRED")
    header["ttl"] -= 1
    return encode_ipv4(header, payload)
