"""每个目的端按模拟时间独立维护的 IPv4 重组缓存。"""

from __future__ import annotations

from dataclasses import dataclass, field

from .codec import decode_ipv4, encode_ipv4


class FragmentConflict(ValueError):
    """存在重叠或互相矛盾的片，当前组已丢弃。"""


@dataclass
class _Group:
    deadline: int
    pieces: dict = field(default_factory=dict)
    end: int | None = None
    first: dict | None = None
    received: int = 0


class Reassembler:
    """push 只在重组完成时返回完整数据报。超时从首个到达的片起算。"""

    def __init__(self, timeout_ms: int = 30000, *, on_timeout=None):
        if type(timeout_ms) is not int or timeout_ms <= 0:
            raise ValueError("超时时间必须为正整数毫秒")
        self.timeout_ms = timeout_ms
        self.on_timeout = on_timeout
        self._groups = {}
        self._closed = {}
        self._now = 0

    @property
    def next_deadline(self):
        return min((g.deadline for g in self._groups.values()), default=None)

    def expire(self, now_ms: int) -> list:
        """释放超时组，返回可用于生成超时事件的四元组列表。"""
        if type(now_ms) is not int or now_ms < self._now:
            raise ValueError("模拟时间必须为非递减整数毫秒")
        self._now = now_ms
        expired = [k for k, g in self._groups.items() if g.deadline <= now_ms]
        for key in expired:
            group = self._groups.pop(key)
            # 缺首片时无法引用原始首部和开头 8 B，不生成 ICMP 11/1。
            if self.on_timeout and group.first is not None:
                self.on_timeout(encode_ipv4(group.first, group.pieces[0][0]))
        for key, deadline in list(self._closed.items()):
            if deadline <= now_ms:
                del self._closed[key]
        return expired

    def push(self, packet: bytes, now_ms: int) -> bytes | None:
        self.expire(now_ms)
        h, data = decode_ipv4(packet)
        start = h["fragment_offset"] * 8
        more = h["mf"]
        if not start and not more:
            return packet
        key = (h["src_ip"], h["dst_ip"], h["protocol"], h["identification"])
        if key in self._closed:
            return None
        end = start + len(data)
        group = self._groups.setdefault(key, _Group(now_ms + self.timeout_ms))

        def reject(reason):
            del self._groups[key]
            self._closed[key] = group.deadline
            raise FragmentConflict(reason)

        if not data or h["df"] or end > 65515 or (more and len(data) % 8):
            reject("分片标志、范围或对齐无效")
        if group.pieces.get(start) == (data, more):
            return None
        if group.end is not None and (not more or end >= group.end):
            reject("末片范围冲突")
        for pos, (chunk, _) in group.pieces.items():
            if start < pos + len(chunk) and pos < end:
                reject("分片范围重叠")
            if not more and pos >= end:
                reject("已收数据超出末片范围")
        if not more:
            group.end = end
        if start == 0:
            group.first = h
        group.pieces[start] = (data, more)
        group.received += len(data)
        # 各区间互不重叠且都位于 [0, end)，总长相等即无缺口。
        if group.first is None or group.received != group.end:
            return None
        payload = b"".join(group.pieces[pos][0] for pos in sorted(group.pieces))
        del self._groups[key]
        self._closed[key] = group.deadline
        return encode_ipv4(dict(group.first, mf=False, fragment_offset=0), payload)
