"""路由生成与逐条匹配：先排除无效项，再比前缀、管理距离、度量。"""

from __future__ import annotations

import ipaddress
from dataclasses import dataclass, field
from typing import List, Optional

from models import ADMIN_DISTANCE, Device, Interface, RouteEntry, as_ip


def build_table(device: Device) -> List[RouteEntry]:
    table: List[RouteEntry] = []
    for index, interface in enumerate(device.l3_interfaces(), start=1):
        network = interface.network
        table.append(RouteEntry(
            route_id=f"{device.device_id}-C{index:02d}",
            dst=str(network.network_address),
            prefix_length=network.prefixlen,
            next_hop=None,
            interface_id=interface.interface_id,
            origin="direct",
            admin_distance=ADMIN_DISTANCE["direct"],
        ))
    for entry in device.routes:
        entry.valid, entry.invalid_reason = check_route(device, entry)
        table.append(entry)
    return table


def check_route(device: Device, entry: RouteEntry) -> tuple:
    if not entry.enabled:
        return False, "路由已停用"
    if entry.origin == "direct":
        return True, ""
    if entry.next_hop is None:
        return False, "静态路由未配置下一跳"
    if device.interface_holding(entry.next_hop) is not None:
        return False, "下一跳是本机接口地址"
    if entry.interface_id:
        interface = device.interface(entry.interface_id)
        if interface is None:
            return False, f"出接口 {entry.interface_id} 不存在"
        if not interface.enabled:
            return False, f"出接口 {entry.interface_id} 已停用"
        if not interface.holds(entry.next_hop):
            return False, f"下一跳 {entry.next_hop} 不在出接口网段内"
        return True, ""
    if device.egress_for(entry.next_hop) is None:
        return False, f"下一跳 {entry.next_hop} 不在任何直连网段"
    return True, ""


@dataclass
class Candidate:
    route_id: str
    prefix: str
    and_result: str
    matched: bool
    prefix_length: int
    admin_distance: int
    metric: int
    status: str
    reason: str
    next_hop: str = ""

    def to_dict(self) -> dict:
        return dict(self.__dict__)


@dataclass
class Lookup:
    dst: str
    candidates: List[Candidate] = field(default_factory=list)
    winner: Optional[RouteEntry] = None
    egress: Optional[Interface] = None
    mtu: int = 0

    def to_dict(self) -> dict:
        return {
            "dst": self.dst,
            "candidates": [item.to_dict() for item in self.candidates],
            "winner": self.winner.to_dict() if self.winner else None,
            "next_hop": self.winner.next_hop if self.winner else None,
            "out_interface_id": self.egress.interface_id if self.egress else None,
            "mtu": self.mtu,
        }

    def summary(self) -> str:
        if self.winner is None:
            return f"目的 {self.dst} 没有可用的匹配条目"
        target = "直连交付" if self.winner.direct else f"下一跳 {self.winner.next_hop}"
        return (f"目的 {self.dst} 命中 {self.winner.network.with_prefixlen}"
                f"（{self.winner.route_id}），{target}，出接口 "
                f"{self.egress.interface_id if self.egress else '-'}，MTU {self.mtu}")


def lookup(device: Device, dst: str) -> Lookup:
    target = as_ip(dst)
    rows = []
    for entry in build_table(device):
        if not entry.valid:
            rows.append((entry, None, None))
            continue
        mask = int(ipaddress.IPv4Network(f"0.0.0.0/{entry.prefix_length}").netmask)
        anded = ipaddress.IPv4Address(int(target) & mask)
        matched = anded == entry.network.network_address
        rows.append((entry, anded, entry.prefix_length if matched else None))

    hits = [entry for entry, _, length in rows if length is not None]
    winner: Optional[RouteEntry] = None
    for entry in hits:
        if winner is None:
            winner = entry
            continue
        if entry.prefix_length > winner.prefix_length:
            winner = entry
        elif entry.prefix_length == winner.prefix_length:
            if (entry.admin_distance, entry.metric, entry.route_id) < \
                    (winner.admin_distance, winner.metric, winner.route_id):
                winner = entry

    result = Lookup(dst=dst, winner=winner)
    for entry, anded, length in rows:
        if not entry.valid:
            status, reason = "invalid", entry.invalid_reason or "条目无效，先排除"
        elif length is None:
            status, reason = "masked_out", f"按位与为 {anded}，与 {entry.network.with_prefixlen} 不一致"
        elif entry is winner:
            ties = [item for item in hits if item.prefix_length == entry.prefix_length
                    and item.admin_distance == entry.admin_distance and item.metric == entry.metric]
            if len(hits) == 1:
                status, reason = "winner", f"唯一匹配，前缀 {entry.prefix_length}"
            elif len(ties) > 1:
                status, reason = "winner", "前缀、管理距离与度量并列，按 route_id 取先者"
            elif any(item.prefix_length == entry.prefix_length for item in hits if item is not entry):
                status, reason = "winner", (f"前缀 {entry.prefix_length} 并列最长，管理距离 "
                                            f"{entry.admin_distance} 与度量 {entry.metric} 更优")
            else:
                status, reason = "winner", f"前缀 {entry.prefix_length} 最长"
        elif entry.prefix_length < winner.prefix_length:
            status, reason = "shorter_prefix", f"前缀 {entry.prefix_length} 短于 {winner.prefix_length}"
        elif entry.admin_distance > winner.admin_distance:
            status, reason = "higher_admin_distance", (f"管理距离 {entry.admin_distance} 高于 "
                                                       f"{winner.admin_distance}")
        else:
            status, reason = "higher_metric", f"度量 {entry.metric} 高于 {winner.metric}"
        result.candidates.append(Candidate(
            route_id=entry.route_id,
            prefix=str(entry.network.with_prefixlen),
            and_result=str(anded) if anded is not None else "-",
            matched=length is not None,
            prefix_length=entry.prefix_length,
            admin_distance=entry.admin_distance,
            metric=entry.metric,
            status=status,
            reason=reason,
            next_hop=entry.next_hop or "直连",
        ))

    if winner is not None:
        result.egress = choose_egress(device, winner)
        if result.egress is not None:
            result.mtu = result.egress.mtu
    return result


def choose_egress(device: Device, entry: RouteEntry) -> Optional[Interface]:
    if entry.interface_id:
        return device.interface(entry.interface_id)
    if entry.next_hop is None:
        return None
    return device.egress_for(entry.next_hop)


def compare(device: Device, dst: str) -> dict:
    return lookup(device, dst).to_dict()
