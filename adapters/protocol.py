"""上下层接口：调度器与协议模块之间的分片契约。

B 在出接口 MTU 不足且 DF=0 时回调本接口；C 在 engine/ipv4/ 中实现；
D 在装配会话时把实现传给 simulation.build_session(protocol=...)。
"""

from typing import Dict, List, Protocol, TypedDict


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

    def new_run(self, task: dict, packet_id: str) -> "Run":
        """可选钩子：为一次仿真创建二进制报文状态。

        实现本钩子后，调度器会在 TTL 递减时同步首部校验和、用真实字节流分片，
        并在目的端调用重组；不实现时退化为只按长度分片，事件字段与结论不变。
        """
        ...


class Run(Protocol):
    """new_run 返回对象的约定，字段与调度器读取处一一对应。"""

    root: str
    packets: Dict[str, bytes]

    def set_ttl(self, packet_id: str, ttl: int) -> tuple:
        """写入新 TTL 并重算校验和，返回 (旧校验和, 新校验和)。"""
        ...

    def split(self, packet_id: str, mtu: int) -> FragmentResult:
        """按 MTU 切分已编码的字节流，子片写回 packets。"""
        ...

    def receive(self, packet_id: str, now_ms: int) -> dict:
        """目的端收片；未收齐返回 None，收齐返回完整首部并校验载荷。"""
        ...
