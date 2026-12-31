"""配置校验：录入检查与全局检测。"""

from __future__ import annotations

import ipaddress
from dataclasses import dataclass
from typing import List, Optional

from models import Topology, as_ip
from .routing import build_table


@dataclass
class Issue:
    level: str
    code: str
    message: str
    where: str = ""
    field: str = ""
    suggestion: str = ""

    def to_dict(self) -> dict:
        data = {"level": self.level, "code": self.code, "message": self.message}
        for key in ("where", "field", "suggestion"):
            value = getattr(self, key)
            if value:
                data[key] = value
        return data

    def __str__(self) -> str:
        tag = "错误" if self.level == "error" else "提示"
        location = f"[{self.where}] " if self.where else ""
        hint = f"（建议：{self.suggestion}）" if self.suggestion else ""
        return f"{tag} {self.code}: {location}{self.message}{hint}"


def validate(topology: Topology, task: Optional[dict] = None) -> List[Issue]:
    issues = _check_interfaces(topology)
    issues += _check_routes(topology)
    if task:
        issues += _check_task(topology, task)
    return issues


def _check_interfaces(topology: Topology) -> List[Issue]:
    issues: List[Issue] = []
    used = set()
    for device in topology.devices.values():
        seen_ids = set()
        for interface in device.interfaces:
            where = f"{device.device_id}/{interface.name}"
            if interface.interface_id in seen_ids:
                issues.append(Issue("error", "IFACE_DUP", "接口 ID 重复",
                                    where, "interface_id", "分配唯一 ID"))
            seen_ids.add(interface.interface_id)
            if not 1 <= interface.mtu <= 65535:
                issues.append(Issue("error", "IFACE_MTU", f"MTU 应在 1~65535，当前 {interface.mtu}",
                                    where, "mtu", "按链路能力填写"))
            if interface.l3:
                try:
                    address, network = interface.address, interface.network
                except ValueError as exc:
                    issues.append(Issue("error", "IFACE_IP", f"地址不合法：{exc}",
                                        where, "ip", "填写点分十进制 IPv4"))
                    continue
                if network.prefixlen <= 30 and address in (network.network_address,
                                                           network.broadcast_address):
                    issues.append(Issue("warning", "IFACE_BOUNDARY",
                                        f"使用了 {network.with_prefixlen} 的网络地址或广播地址",
                                        where, "ip", "改为主机地址"))
                if interface.mtu < 68:
                    issues.append(Issue("error", "IFACE_MTU_MIN", "IPv4 链路 MTU 不应小于 68",
                                        where, "mtu", "改回 68 以上"))

    for link in topology.links:
        if not link.enabled:
            continue
        for device_id, interface_id in link.ends():
            if device_id not in topology.devices:
                issues.append(Issue("error", "LINK_DANGLING", f"链路引用了不存在的设备 {device_id}",
                                    link.link_id, "", "检查 device_id"))
                continue
            if topology.device(device_id).interface(interface_id) is None:
                issues.append(Issue("error", "LINK_DANGLING", f"链路引用了不存在的接口 {interface_id}",
                                    link.link_id, "", "检查 interface_id"))
                continue
            if interface_id in used:
                issues.append(Issue("error", "LINK_DUP", f"接口 {interface_id} 连接了多条链路",
                                    link.link_id, "", "每个接口只接一条链路"))
            used.add(interface_id)
        if link.cost < 1:
            issues.append(Issue("error", "LINK_COST", f"链路 cost 应为正整数，当前 {link.cost}",
                                link.link_id, "cost", "改为 1 或更大"))
    return issues


def _check_routes(topology: Topology) -> List[Issue]:
    issues: List[Issue] = []
    for device in topology.devices.values():
        if device.is_switch and any(item.l3 for item in device.interfaces):
            issues.append(Issue("warning", "SWITCH_L3", "交换机端口配置了三层地址",
                                device.device_id, "", "清空该端口 IP"))
        attached = any(link.enabled and device.device_id in (link.a_device, link.b_device)
                       for link in topology.links)
        if not attached:
            issues.append(Issue("warning", "DEVICE_ISOLATED", "设备没有连接任何链路",
                                device.device_id, "", "连到交换机或路由器端口"))
        for entry in build_table(device):
            if entry.origin == "static" and not entry.valid:
                issues.append(Issue("error", "ROUTE_INVALID",
                                    f"路由 {entry.network.with_prefixlen} 不可用：{entry.invalid_reason}",
                                    device.device_id, entry.route_id, "修正下一跳或出接口"))
    issues += _check_conflicts(topology)
    return issues


def _check_conflicts(topology: Topology) -> List[Issue]:
    issues: List[Issue] = []
    domains = _domains(topology)
    for members in domains.values():
        owners = {}
        for device_id in members:
            device = topology.device(device_id)
            if device.is_switch:
                continue
            for interface in device.l3_interfaces():
                key = str(interface.address)
                if key in owners:
                    other_device, other_name = owners[key]
                    issues.append(Issue(
                        "error", "ADDR_CONFLICT",
                        f"{device_id}/{interface.name} 与 {other_device}/{other_name} 地址冲突",
                        f"{device_id},{other_device}", "ip",
                        "同一广播域内地址必须唯一，否则下一跳无法定位"))
                owners[key] = (device_id, interface.name)
    return issues


def _domains(topology: Topology) -> dict:
    parent = {device_id: device_id for device_id in topology.devices}

    def find(item):
        while parent[item] != item:
            parent[item] = parent[parent[item]]
            item = parent[item]
        return item

    for link in topology.links:
        if not link.enabled:
            continue
        if topology.device(link.a_device).is_switch or topology.device(link.b_device).is_switch:
            parent[find(link.a_device)] = find(link.b_device)
    groups = {}
    for device_id in topology.devices:
        groups.setdefault(find(device_id), []).append(device_id)
    return groups


def _check_task(topology: Topology, task: dict) -> List[Issue]:
    issues: List[Issue] = []
    for key in ("src", "dst"):
        if not task.get(key):
            issues.append(Issue("error", "TASK_FIELD", f"任务缺少字段 {key}", "", key, "补齐任务参数"))
    if task.get("src"):
        try:
            topology.locate(str(task["src"]))
        except (LookupError, ValueError):
            issues.append(Issue("error", "TASK_SRC", f"源地址 {task['src']} 不属于任何启用接口",
                                "", "src", "改为主体设备接口地址"))
    if task.get("dst"):
        try:
            as_ip(str(task["dst"]))
        except ValueError:
            issues.append(Issue("error", "TASK_DST", f"目的地址 {task['dst']} 不合法", "", "dst", "填写合法 IPv4"))
    ttl = task.get("ttl", 64)
    if not isinstance(ttl, int) or not 1 <= ttl <= 255:
        issues.append(Issue("error", "TASK_TTL", f"TTL 应为 1~255，当前 {ttl}", "", "ttl", "改为 64 等合法值"))
    payload = task.get("payload_length", 0)
    if not isinstance(payload, int) or payload < 0:
        issues.append(Issue("error", "TASK_PAYLOAD", f"载荷长度不合法：{payload}",
                            "", "payload_length", "改为非负整数"))
    return issues


def subnet_of(address: str, prefix_length: int) -> dict:
    network = ipaddress.IPv4Network(f"{address}/{prefix_length}", strict=False)
    return {
        "network": str(network.network_address),
        "prefix_length": network.prefixlen,
        "broadcast": str(network.broadcast_address),
        "netmask": str(network.netmask),
        "usable": max(network.num_addresses - 2, 0),
    }
