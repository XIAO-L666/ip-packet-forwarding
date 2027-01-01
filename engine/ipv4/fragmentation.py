"""无选项 IPv4 分片。计算接口和二进制接口共用同一套分片规则。"""

from .codec import decode_ipv4, encode_ipv4


class FragmentationNeeded(Exception):
    """DF 阻止分片。源端报告本地失败，路由器交由 ICMP 模块处理。"""

    def __init__(self, total_length: int, mtu: int):
        self.total_length = total_length
        self.mtu = mtu
        super().__init__(f"DF=1，数据报长 {total_length} B，超过出口 MTU {mtu} B")


def plan_fragments(payload_length: int, mtu: int, df: bool = False, *,
                   header_length: int = 20) -> list[dict]:
    """从原始载荷长度计算分片表。长度单位为 B，fragment_offset 单位为 8 B。"""
    if type(header_length) is not int or header_length != 20:
        raise ValueError("仅支持 20 B IPv4 首部")
    if type(payload_length) is not int or not 0 <= payload_length <= 65535 - header_length:
        raise ValueError("IPv4 载荷长度须为 0 到 65515 的整数")
    if type(mtu) is not int or mtu < header_length:
        raise ValueError("MTU 必须是能容纳 IPv4 首部的整数")
    if type(df) is not bool:
        raise ValueError("df 必须为布尔值")

    capacity = mtu - header_length
    if payload_length > capacity and df:
        raise FragmentationNeeded(payload_length + header_length, mtu)
    aligned = capacity // 8 * 8
    if payload_length > capacity and aligned == 0:
        raise ValueError("MTU 无法容纳首部和 8 B 非末片载荷")

    parts = []
    start = 0
    while True:
        remaining = payload_length - start
        # 末片可以用满剩余容量，无需补齐或向下取整。
        more = remaining > capacity
        size = aligned if more else remaining
        parts.append(dict(payload_length=size, total_length=header_length + size,
                          fragment_offset=start // 8, mf=more))
        if not more:
            return parts
        start += size


def fragment_packet(packet: bytes, mtu: int) -> list[bytes]:
    """按出口 MTU 切分数据报，保留标识与 TTL。无需切分时返回含原包的列表。"""
    header, payload = decode_ipv4(packet)
    base = header["fragment_offset"]
    if header["mf"] and len(payload) % 8:
        raise ValueError("非末片载荷必须按 8 B 对齐")
    if base * 8 + len(payload) > 65515:
        raise ValueError("分片范围超出 IPv4 最大载荷")

    parts = plan_fragments(len(payload), mtu, header["df"])
    if len(parts) == 1:
        return [packet]

    packets = []
    for part in parts:
        offset = part["fragment_offset"]
        start = offset * 8
        chunk = payload[start:start + part["payload_length"]]
        # 原片后面仍有数据时，其最后一个子片也必须保留 MF。
        child = dict(header, fragment_offset=base + offset, mf=part["mf"] or header["mf"])
        packets.append(encode_ipv4(child, chunk))
    return packets
