"""上下层接口：调度器与协议模块之间的分片契约。

B 在出接口 MTU 不足且 DF=0 时回调本接口；C 在 engine/ipv4/ 中实现；
D 在装配会话时把实现传给 simulation.build_session(protocol=...)。
"""

from typing import List, Protocol, TypedDict


class Fragment(TypedDict):
    packet_id: str
    total_length: int
    offset: int
    mf: bool


class FragmentResult(TypedDict, total=False):
    blocked: bool
    fragments: List[Fragment]
    icmp: dict


class Fragmenter(Protocol):
    def fragment(self, payload_length: int, header_length: int, mtu: int,
                 df: bool, packet_id: str) -> FragmentResult:
        """按出口 MTU 分片。

        - DF=1 且报文超过 MTU：返回 {"blocked": True, "icmp": {"type": 3, "code": 4}}；
        - 可分片：返回 {"blocked": False, "fragments": [...]}，每片给出子号、
          总长度、偏移（单位 8 B）与 MF；首部长度由调用方传入，偏移与长度由本方法计算。
        """
        ...
