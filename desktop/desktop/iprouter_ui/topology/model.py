"""Versioned JSON project model, mutation rules and local configuration checks.

Only user-authored topology/configuration lives here. Routing results, NAT
bindings, fragment caches and simulation events are runtime state owned by the
engine and are intentionally absent from this file format.
"""

from __future__ import annotations

import ipaddress
import json
import os
import re
import uuid
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any


SCHEMA_VERSION = "1.0"

# Presentation order is also the palette order.
DEVICE_SPECS: dict[str, dict[str, Any]] = {
    "pc": {
        "label": "终端主机",
        "short": "PC",
        "prefix": "PC",
        "ports": 1,
        "host": True,
        "routed": True,
    },
    "router": {
        "label": "路由器",
        "short": "Router",
        "prefix": "R",
        "ports": 4,
        "host": False,
        "routed": True,
    },
    "switch": {
        "label": "二层交换机",
        "short": "Switch",
        "prefix": "S",
        "ports": 8,
        "host": False,
        "routed": False,
    },
    "server": {
        "label": "服务器",
        "short": "Server",
        "prefix": "SRV",
        "ports": 1,
        "host": True,
        "routed": True,
    },
    "firewall": {
        "label": "路由型防火墙",
        "short": "Firewall",
        "prefix": "FW",
        "ports": 2,
        "host": False,
        "routed": True,
    },
}

DEFAULT_INITIAL_PARAMS: dict[str, Any] = {
    "source_device_id": "",
    "destination_ip": "",
    "ttl": 64,
    "df": False,
    "payload_length": 4000,
    "ip_header_length": 20,
}

_MAC_RE = re.compile(r"^[0-9A-Fa-f]{2}(?::[0-9A-Fa-f]{2}){5}$")
_UNSET = object()


class ProjectError(ValueError):
    """A user-correctable model operation error."""


class ProjectFileError(ValueError):
    """A file could not be parsed or validated as a project."""


@dataclass(frozen=True)
class ValidationIssue:
    level: str  # error | warning | info
    code: str
    message: str
    target_type: str = ""
    target_id: str = ""


def _is_int(value: Any) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def _require_dict(value: Any, where: str) -> dict[str, Any]:
    if not isinstance(value, dict):
        raise ProjectFileError(f"{where} 必须是 JSON 对象")
    return value


def _require_list(value: Any, where: str) -> list[Any]:
    if not isinstance(value, list):
        raise ProjectFileError(f"{where} 必须是数组")
    return value


def _require_str(mapping: dict[str, Any], key: str, where: str, *, allow_empty: bool = False) -> str:
    value = mapping.get(key)
    if not isinstance(value, str) or (not allow_empty and not value.strip()):
        raise ProjectFileError(f"{where}.{key} 必须是非空字符串")
    return value


def _optional_str(mapping: dict[str, Any], key: str, where: str, default: str = "") -> str:
    value = mapping.get(key, default)
    if value is None:
        return ""
    if not isinstance(value, str):
        raise ProjectFileError(f"{where}.{key} 必须是字符串")
    return value


def _optional_bool(mapping: dict[str, Any], key: str, where: str, default: bool) -> bool:
    value = mapping.get(key, default)
    if not isinstance(value, bool):
        raise ProjectFileError(f"{where}.{key} 必须是布尔值")
    return value


def _optional_int(mapping: dict[str, Any], key: str, where: str, default: int) -> int:
    value = mapping.get(key, default)
    if not _is_int(value):
        raise ProjectFileError(f"{where}.{key} 必须是整数")
    return value


def normalize_mac(value: str) -> str:
    raw = value.strip().replace("-", ":").upper()
    if raw and not _MAC_RE.fullmatch(raw):
        raise ProjectError("MAC 地址应形如 02:00:00:00:00:01")
    return raw


def validate_ipv4(value: str, field_name: str = "IP 地址") -> str:
    try:
        return str(ipaddress.IPv4Address(value.strip()))
    except ipaddress.AddressValueError as exc:
        raise ProjectError(f"{field_name}“{value}”不是合法的 IPv4 地址") from exc


def validate_prefix(value: Any, field_name: str = "前缀长度") -> int:
    if not _is_int(value) or not 0 <= value <= 32:
        raise ProjectError(f"{field_name}必须是 0–32 的整数")
    return int(value)


def validate_mtu(value: Any) -> int:
    if not _is_int(value) or not 68 <= value <= 65535:
        raise ProjectError("MTU 必须是 68–65535 字节的整数")
    return int(value)


def _network_for(interface: "Interface") -> ipaddress.IPv4Interface | None:
    if not interface.ip or interface.prefix_length is None:
        return None
    try:
        return ipaddress.IPv4Interface(f"{interface.ip}/{interface.prefix_length}")
    except ValueError:
        return None


@dataclass
class Interface:
    interface_id: str
    name: str
    mac: str = ""
    ip: str = ""
    prefix_length: int | None = None
    mtu: int = 1500
    enabled: bool = True

    def to_dict(self) -> dict[str, Any]:
        return {
            "interface_id": self.interface_id,
            "name": self.name,
            "mac": self.mac,
            "ip": self.ip,
            "prefix_length": self.prefix_length,
            "mtu": self.mtu,
            "enabled": self.enabled,
        }

    @classmethod
    def from_dict(cls, data: Any, where: str) -> "Interface":
        obj = _require_dict(data, where)
        prefix = obj.get("prefix_length")
        if prefix is not None and not _is_int(prefix):
            raise ProjectFileError(f"{where}.prefix_length 必须是整数或 null")
        return cls(
            interface_id=_require_str(obj, "interface_id", where),
            name=_require_str(obj, "name", where),
            mac=_optional_str(obj, "mac", where),
            ip=_optional_str(obj, "ip", where),
            prefix_length=prefix,
            mtu=_optional_int(obj, "mtu", where, 1500),
            enabled=_optional_bool(obj, "enabled", where, True),
        )

    def ip_text(self) -> str:
        if not self.ip:
            return "未配置地址"
        if self.prefix_length is None:
            return self.ip
        return f"{self.ip}/{self.prefix_length}"


@dataclass
class Device:
    device_id: str
    name: str
    type: str
    enabled: bool = True
    gateway: str = ""
    interfaces: list[Interface] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        payload: dict[str, Any] = {
            "device_id": self.device_id,
            "name": self.name,
            "type": self.type,
            "enabled": self.enabled,
        }
        if DEVICE_SPECS.get(self.type, {}).get("host") and self.gateway:
            payload["gateway"] = self.gateway
        payload["interfaces"] = [interface.to_dict() for interface in self.interfaces]
        return payload

    @classmethod
    def from_dict(cls, data: Any, where: str) -> "Device":
        obj = _require_dict(data, where)
        device_type = _require_str(obj, "type", where)
        if device_type not in DEVICE_SPECS:
            raise ProjectFileError(f"{where}.type 不支持“{device_type}”")
        interfaces = [
            Interface.from_dict(item, f"{where}.interfaces[{index}]")
            for index, item in enumerate(_require_list(obj.get("interfaces", []), f"{where}.interfaces"))
        ]
        return cls(
            device_id=_require_str(obj, "device_id", where),
            name=_require_str(obj, "name", where),
            type=device_type,
            enabled=_optional_bool(obj, "enabled", where, True),
            gateway=_optional_str(obj, "gateway", where),
            interfaces=interfaces,
        )

    def find_interface(self, interface_id: str) -> Interface | None:
        return next((item for item in self.interfaces if item.interface_id == interface_id), None)

    def interface_by_name(self, name: str) -> Interface | None:
        return next((item for item in self.interfaces if item.name == name), None)


@dataclass
class Link:
    link_id: str
    device_a: str
    interface_a: str
    device_b: str
    interface_b: str
    enabled: bool = True
    cost: int = 1

    def to_dict(self) -> dict[str, Any]:
        return {
            "link_id": self.link_id,
            "enabled": self.enabled,
            "cost": self.cost,
            "endpoints": [
                {"device_id": self.device_a, "interface_id": self.interface_a},
                {"device_id": self.device_b, "interface_id": self.interface_b},
            ],
        }

    @classmethod
    def from_dict(cls, data: Any, where: str) -> "Link":
        obj = _require_dict(data, where)
        endpoints = _require_list(obj.get("endpoints"), f"{where}.endpoints")
        if len(endpoints) != 2:
            raise ProjectFileError(f"{where}.endpoints 必须恰好包含两个端点")
        first = _require_dict(endpoints[0], f"{where}.endpoints[0]")
        second = _require_dict(endpoints[1], f"{where}.endpoints[1]")
        return cls(
            link_id=_require_str(obj, "link_id", where),
            device_a=_require_str(first, "device_id", f"{where}.endpoints[0]"),
            interface_a=_require_str(first, "interface_id", f"{where}.endpoints[0]"),
            device_b=_require_str(second, "device_id", f"{where}.endpoints[1]"),
            interface_b=_require_str(second, "interface_id", f"{where}.endpoints[1]"),
            enabled=_optional_bool(obj, "enabled", where, True),
            cost=_optional_int(obj, "cost", where, 1),
        )

    def other_device(self, device_id: str) -> str:
        return self.device_b if device_id == self.device_a else self.device_a

    def other_interface(self, device_id: str) -> str:
        return self.interface_b if device_id == self.device_a else self.device_a


@dataclass
class RouteEntry:
    route_id: str
    device_id: str
    destination: str
    prefix_length: int
    next_hop: str
    out_interface_id: str
    source: str = "static"
    administrative_distance: int = 1
    metric: int = 1
    enabled: bool = True

    def to_dict(self) -> dict[str, Any]:
        return {
            "route_id": self.route_id,
            "device_id": self.device_id,
            "destination": self.destination,
            "prefix_length": self.prefix_length,
            "next_hop": self.next_hop,
            "out_interface_id": self.out_interface_id,
            "source": "static",
            "administrative_distance": self.administrative_distance,
            "metric": self.metric,
            "enabled": self.enabled,
        }

    @classmethod
    def from_dict(cls, data: Any, where: str) -> "RouteEntry":
        obj = _require_dict(data, where)
        source = _optional_str(obj, "source", where, "static")
        if source != "static":
            raise ProjectFileError(f"{where}.source 仅允许保存配置项 static")
        return cls(
            route_id=_require_str(obj, "route_id", where),
            device_id=_require_str(obj, "device_id", where),
            destination=_require_str(obj, "destination", where),
            prefix_length=_optional_int(obj, "prefix_length", where, 24),
            next_hop=_require_str(obj, "next_hop", where),
            out_interface_id=_optional_str(obj, "out_interface_id", where),
            administrative_distance=_optional_int(obj, "administrative_distance", where, 1),
            metric=_optional_int(obj, "metric", where, 1),
            enabled=_optional_bool(obj, "enabled", where, True),
        )

    def prefix_text(self) -> str:
        return f"{self.destination}/{self.prefix_length}"


class Project:
    """Editable topology project. Mutation methods validate before committing."""

    def __init__(
        self,
        *,
        name: str = "未命名项目",
        devices: list[Device] | None = None,
        links: list[Link] | None = None,
        routes: list[RouteEntry] | None = None,
        layout: dict[str, dict[str, float]] | None = None,
        initial_params: dict[str, Any] | None = None,
        routing_algorithm: str = "none",
        schema_version: str = SCHEMA_VERSION,
    ) -> None:
        self.schema_version = schema_version
        self.name = name.strip() or "未命名项目"
        self.devices = devices or []
        self.links = links or []
        self.routes = routes or []
        self.layout = layout or {}
        self.initial_params = {**DEFAULT_INITIAL_PARAMS, **(initial_params or {})}
        self.routing_algorithm = routing_algorithm

    # ------------------------------------------------------------ lookup
    def device(self, device_id: str) -> Device:
        found = next((item for item in self.devices if item.device_id == device_id), None)
        if found is None:
            raise ProjectError("找不到指定设备，可能已被删除")
        return found

    def link(self, link_id: str) -> Link:
        found = next((item for item in self.links if item.link_id == link_id), None)
        if found is None:
            raise ProjectError("找不到指定链路，可能已被删除")
        return found

    def route(self, route_id: str) -> RouteEntry:
        found = next((item for item in self.routes if item.route_id == route_id), None)
        if found is None:
            raise ProjectError("找不到指定静态路由，可能已被删除")
        return found

    def interface(self, device_id: str, interface_id: str) -> Interface:
        found = self.device(device_id).find_interface(interface_id)
        if found is None:
            raise ProjectError("找不到所属接口，可能已被删除")
        return found

    def linked_interface_ids(self) -> set[str]:
        ids: set[str] = set()
        for link in self.links:
            ids.add(link.interface_a)
            ids.add(link.interface_b)
        return ids

    def link_for_interface(self, device_id: str, interface_id: str) -> Link | None:
        return next(
            (
                link
                for link in self.links
                if (link.device_a == device_id and link.interface_a == interface_id)
                or (link.device_b == device_id and link.interface_b == interface_id)
            ),
            None,
        )

    def routes_for(self, device_id: str) -> list[RouteEntry]:
        return [route for route in self.routes if route.device_id == device_id]

    # ------------------------------------------------------------ devices
    def _new_id(self, prefix: str, existing: set[str]) -> str:
        while True:
            candidate = f"{prefix}-{uuid.uuid4().hex[:8]}"
            if candidate not in existing:
                return candidate

    def _next_name(self, device_type: str) -> str:
        prefix = DEVICE_SPECS[device_type]["prefix"]
        used = {device.name.casefold() for device in self.devices}
        index = 1
        while f"{prefix}{index}".casefold() in used:
            index += 1
        return f"{prefix}{index}"

    def _interface_name(self, device_type: str, index: int) -> str:
        if device_type == "router":
            return f"G0/{index}"
        if device_type == "switch":
            return f"Eth0/{index + 1}"
        return f"eth{index}"

    def _next_macs(self, count: int) -> list[str]:
        used = {i.mac.upper() for d in self.devices for i in d.interfaces if i.mac}
        result: list[str] = []
        counter = 1
        while len(result) < count:
            candidate = f"02:00:00:00:{(counter >> 8) & 0xFF:02X}:{counter & 0xFF:02X}"
            counter += 1
            if candidate not in used:
                used.add(candidate)
                result.append(candidate)
        return result

    def add_device(
        self,
        device_type: str,
        *,
        pos: tuple[float, float] | None = None,
        name: str | None = None,
        device_id: str | None = None,
    ) -> Device:
        if device_type not in DEVICE_SPECS:
            raise ProjectError(f"不支持的设备类型：{device_type}")
        spec = DEVICE_SPECS[device_type]
        device_id = device_id or self._new_id("dev", {d.device_id for d in self.devices})
        if any(d.device_id == device_id for d in self.devices):
            raise ProjectError("设备 ID 已存在")
        final_name = (name or "").strip() or self._next_name(device_type)
        if len(final_name) > 24:
            raise ProjectError("设备名称不能超过 24 个字符")
        if any(d.name.casefold() == final_name.casefold() for d in self.devices):
            raise ProjectError(f"设备名称“{final_name}”已被占用")
        macs = self._next_macs(int(spec["ports"]))
        interfaces: list[Interface] = []
        for index in range(int(spec["ports"])):
            port_name = self._interface_name(device_type, index)
            interface_id = f"if-{device_id}-{index + 1}"
            while any(i.interface_id == interface_id for d in self.devices for i in d.interfaces):
                interface_id += "x"
            interfaces.append(
                Interface(interface_id=interface_id, name=port_name, mac=macs[index])
            )
        device = Device(
            device_id=device_id,
            name=final_name,
            type=device_type,
            interfaces=interfaces,
        )
        self.devices.append(device)
        if pos is None:
            pos = (110.0 + (len(self.devices) - 1) % 4 * 162.0, 120.0 + ((len(self.devices) - 1) // 4) * 136.0)
        self.layout[device_id] = {"x": float(pos[0]), "y": float(pos[1])}
        return device

    def set_device_name(self, device_id: str, name: str) -> None:
        device = self.device(device_id)
        clean = name.strip()
        if not clean:
            raise ProjectError("设备名称不能为空")
        if len(clean) > 24:
            raise ProjectError("设备名称不能超过 24 个字符")
        if any(other.device_id != device_id and other.name.casefold() == clean.casefold() for other in self.devices):
            raise ProjectError(f"设备名称“{clean}”已被占用")
        device.name = clean

    def set_device_enabled(self, device_id: str, enabled: bool) -> None:
        self.device(device_id).enabled = bool(enabled)

    def set_gateway(self, device_id: str, gateway: str) -> None:
        device = self.device(device_id)
        if not DEVICE_SPECS[device.type]["host"]:
            raise ProjectError("只有终端主机可以设置默认网关")
        device.gateway = validate_ipv4(gateway, "默认网关") if gateway.strip() else ""

    def remove_device(self, device_id: str) -> None:
        device = self.device(device_id)
        # Removing a device removes every incident link and its own routes.
        incident = {
            link.link_id
            for link in self.links
            if device_id in (link.device_a, link.device_b)
        }
        self.links = [link for link in self.links if link.link_id not in incident]
        self.routes = [route for route in self.routes if route.device_id != device_id]
        self.devices = [item for item in self.devices if item.device_id != device_id]
        self.layout.pop(device_id, None)

    # ---------------------------------------------------------- interfaces
    def update_interface(
        self,
        device_id: str,
        interface_id: str,
        *,
        name: Any = _UNSET,
        mac: Any = _UNSET,
        ip: Any = _UNSET,
        prefix_length: Any = _UNSET,
        mtu: Any = _UNSET,
        enabled: Any = _UNSET,
    ) -> None:
        device = self.device(device_id)
        interface = self.interface(device_id, interface_id)
        new_name = interface.name if name is _UNSET else str(name).strip()
        if not new_name:
            raise ProjectError("接口名称不能为空")
        if any(item.interface_id != interface_id and item.name.casefold() == new_name.casefold() for item in device.interfaces):
            raise ProjectError(f"接口名称“{new_name}”已被占用")
        new_mac = interface.mac if mac is _UNSET else normalize_mac(str(mac))
        if new_mac and any(
            other.interface_id != interface_id and other.mac.upper() == new_mac
            for item in self.devices
            for other in item.interfaces
        ):
            raise ProjectError(f"MAC 地址 {new_mac} 已被其他接口占用")

        raw_ip = interface.ip if ip is _UNSET else str(ip).strip()
        new_ip = validate_ipv4(raw_ip, "接口 IP") if raw_ip else ""
        if not new_ip:
            new_prefix = None
            if prefix_length is not _UNSET and prefix_length is not None:
                raise ProjectError("未填写 IP 地址时不能设置前缀长度")
        else:
            raw_prefix = interface.prefix_length if prefix_length is _UNSET else prefix_length
            if raw_prefix is None:
                raise ProjectError("填写 IP 地址后必须设置前缀长度")
            new_prefix = validate_prefix(raw_prefix)
        new_mtu = interface.mtu if mtu is _UNSET else validate_mtu(mtu)
        new_enabled = interface.enabled if enabled is _UNSET else bool(enabled)

        if raw_ip and new_enabled and device.enabled:
            for other_device in self.devices:
                if not other_device.enabled:
                    continue
                for other in other_device.interfaces:
                    if other.interface_id == interface_id or not other.enabled:
                        continue
                    if other.ip == new_ip:
                        raise ProjectError(
                            f"IP {new_ip} 已被 {other_device.name} · {other.name} 占用"
                        )

        interface.name = new_name
        interface.mac = new_mac
        interface.ip = new_ip
        interface.prefix_length = new_prefix
        interface.mtu = new_mtu
        interface.enabled = new_enabled

    # -------------------------------------------------------------- links
    def _free_interfaces(self, device_id: str) -> list[Interface]:
        device = self.device(device_id)
        linked = self.linked_interface_ids()
        return [
            interface
            for interface in device.interfaces
            if interface.interface_id not in linked
        ]

    def add_link(
        self,
        device_a: str,
        device_b: str,
        interface_a: str | None = None,
        interface_b: str | None = None,
        *,
        link_id: str | None = None,
        cost: int = 1,
    ) -> Link:
        if device_a == device_b:
            raise ProjectError("不能将设备连接到自身")
        first, second = self.device(device_a), self.device(device_b)
        if not _is_int(cost) or cost < 1:
            raise ProjectError("链路代价必须是正整数")

        def resolve(device: Device, interface_id: str | None, preferred_enabled: bool) -> Interface:
            if interface_id is None:
                free = self._free_interfaces(device.device_id)
                if preferred_enabled:
                    enabled = [item for item in free if item.enabled]
                    if enabled:
                        free = enabled
                if not free:
                    raise ProjectError(f"{device.name} 没有空闲接口，无法新建链路")
                return free[0]
            found = device.find_interface(interface_id)
            if found is None:
                raise ProjectError("所选接口不属于该设备")
            if self.link_for_interface(device.device_id, interface_id):
                raise ProjectError(f"{device.name} · {found.name} 已被其他链路占用")
            return found

        iface_a = resolve(first, interface_a, True)
        iface_b = resolve(second, interface_b, True)
        if iface_a.interface_id == iface_b.interface_id:
            raise ProjectError("链路两端不能使用同一个接口")
        if link_id is None:
            link_id = self._new_id("link", {item.link_id for item in self.links})
        elif any(item.link_id == link_id for item in self.links):
            raise ProjectError("链路 ID 已存在")
        link = Link(
            link_id=link_id,
            device_a=first.device_id,
            interface_a=iface_a.interface_id,
            device_b=second.device_id,
            interface_b=iface_b.interface_id,
            cost=int(cost),
        )
        self.links.append(link)
        return link

    def remove_link(self, link_id: str) -> None:
        self.link(link_id)
        self.links = [item for item in self.links if item.link_id != link_id]

    def update_link(
        self,
        link_id: str,
        *,
        enabled: Any = _UNSET,
        cost: Any = _UNSET,
        mtu: Any = _UNSET,
    ) -> None:
        link = self.link(link_id)
        new_enabled = link.enabled if enabled is _UNSET else bool(enabled)
        new_cost = link.cost if cost is _UNSET else cost
        if not _is_int(new_cost) or new_cost < 1:
            raise ProjectError("链路代价必须是正整数")
        new_mtu = None if mtu is _UNSET else validate_mtu(mtu)
        link.enabled = new_enabled
        link.cost = int(new_cost)
        if new_mtu is not None:
            self.interface(link.device_a, link.interface_a).mtu = new_mtu
            self.interface(link.device_b, link.interface_b).mtu = new_mtu

    # ------------------------------------------------------------- routes
    def add_route(
        self,
        device_id: str,
        destination: str,
        prefix_length: int,
        next_hop: str,
        out_interface_id: str,
        *,
        metric: int = 1,
        enabled: bool = True,
        route_id: str | None = None,
    ) -> RouteEntry:
        device = self.device(device_id)
        if device.type not in ("router", "firewall"):
            raise ProjectError("仅路由器或路由型防火墙可配置静态路由")
        dest = validate_ipv4(destination, "目的网络")
        prefix = validate_prefix(prefix_length)
        hop = validate_ipv4(next_hop, "下一跳")
        if hop == "0.0.0.0":
            raise ProjectError("下一跳不能是 0.0.0.0")
        if device.find_interface(out_interface_id) is None:
            raise ProjectError("出接口必须属于当前路由器")
        if not _is_int(metric) or metric < 1:
            raise ProjectError("路由度量必须是正整数")
        route_id = route_id or self._new_id("route", {item.route_id for item in self.routes})
        if any(item.route_id == route_id for item in self.routes):
            raise ProjectError("路由 ID 已存在")
        route = RouteEntry(
            route_id=route_id,
            device_id=device_id,
            destination=dest,
            prefix_length=prefix,
            next_hop=hop,
            out_interface_id=out_interface_id,
            metric=int(metric),
            enabled=bool(enabled),
        )
        self.routes.append(route)
        return route

    def update_route(
        self,
        route_id: str,
        *,
        destination: str,
        prefix_length: int,
        next_hop: str,
        out_interface_id: str,
        metric: int,
        enabled: bool,
    ) -> None:
        route = self.route(route_id)
        device = self.device(route.device_id)
        dest = validate_ipv4(destination, "目的网络")
        prefix = validate_prefix(prefix_length)
        hop = validate_ipv4(next_hop, "下一跳")
        if hop == "0.0.0.0":
            raise ProjectError("下一跳不能是 0.0.0.0")
        if device.find_interface(out_interface_id) is None:
            raise ProjectError("出接口必须属于当前路由器")
        if not _is_int(metric) or metric < 1:
            raise ProjectError("路由度量必须是正整数")
        route.destination = dest
        route.prefix_length = prefix
        route.next_hop = hop
        route.out_interface_id = out_interface_id
        route.metric = int(metric)
        route.enabled = bool(enabled)

    def remove_route(self, route_id: str) -> None:
        self.route(route_id)
        self.routes = [item for item in self.routes if item.route_id != route_id]

    # ------------------------------------------------------ serialization
    def to_dict(self) -> dict[str, Any]:
        return {
            "schema_version": self.schema_version,
            "name": self.name,
            "topology": {
                "devices": [device.to_dict() for device in self.devices],
                "links": [link.to_dict() for link in self.links],
                "routes": [route.to_dict() for route in self.routes],
                "routing_algorithm": self.routing_algorithm,
            },
            "layout": {
                "nodes": {
                    device.device_id: {
                        "x": round(float(self.layout.get(device.device_id, {}).get("x", 0.0)), 2),
                        "y": round(float(self.layout.get(device.device_id, {}).get("y", 0.0)), 2),
                    }
                    for device in self.devices
                }
            },
            "initial_params": dict(self.initial_params),
        }

    def to_json(self) -> str:
        return json.dumps(self.to_dict(), ensure_ascii=False, indent=2) + "\n"

    @classmethod
    def from_dict(cls, data: Any) -> "Project":
        obj = _require_dict(data, "root")
        version = obj.get("schema_version")
        if version != SCHEMA_VERSION:
            raise ProjectFileError(
                f"不支持的 schema_version：{version!r}；当前仅支持 {SCHEMA_VERSION}"
            )
        name = _optional_str(obj, "name", "root", "未命名项目").strip() or "未命名项目"
        topology = _require_dict(obj.get("topology"), "topology")
        devices = [
            Device.from_dict(item, f"topology.devices[{index}]")
            for index, item in enumerate(_require_list(topology.get("devices"), "topology.devices"))
        ]
        links = [
            Link.from_dict(item, f"topology.links[{index}]")
            for index, item in enumerate(_require_list(topology.get("links", []), "topology.links"))
        ]
        routes = [
            RouteEntry.from_dict(item, f"topology.routes[{index}]")
            for index, item in enumerate(_require_list(topology.get("routes", []), "topology.routes"))
        ]
        layout_obj = _require_dict(obj.get("layout", {"nodes": {}}), "layout")
        nodes_obj = _require_dict(layout_obj.get("nodes", {}), "layout.nodes")
        layout: dict[str, dict[str, float]] = {}
        for device_id, value in nodes_obj.items():
            point = _require_dict(value, f"layout.nodes.{device_id}")
            x, y = point.get("x"), point.get("y")
            if not isinstance(x, (int, float)) or isinstance(x, bool) or not isinstance(y, (int, float)) or isinstance(y, bool):
                raise ProjectFileError(f"layout.nodes.{device_id} 的 x/y 必须是数字")
            layout[device_id] = {"x": float(x), "y": float(y)}
        for index, device in enumerate(devices):
            layout.setdefault(device.device_id, {"x": 110.0 + index * 162.0, "y": 140.0})
        params_obj = _require_dict(obj.get("initial_params", {}), "initial_params")
        params = dict(DEFAULT_INITIAL_PARAMS)
        params.update(params_obj)
        routing_algorithm = _optional_str(topology, "routing_algorithm", "topology", "none")
        return cls(
            schema_version=version,
            name=name,
            devices=devices,
            links=links,
            routes=routes,
            layout=layout,
            initial_params=params,
            routing_algorithm=routing_algorithm,
        )

    @classmethod
    def from_json(cls, text: str) -> "Project":
        try:
            data = json.loads(text)
        except json.JSONDecodeError as exc:
            raise ProjectFileError(f"JSON 解析失败：第 {exc.lineno} 行第 {exc.colno} 列") from exc
        return cls.from_dict(data)

    @classmethod
    def from_file(cls, path: str | Path) -> "Project":
        file_path = Path(path)
        try:
            text = file_path.read_text(encoding="utf-8-sig")
        except OSError as exc:
            raise ProjectFileError(f"无法读取文件：{exc}") from exc
        return cls.from_json(text)


def validate_project(project: Project) -> list[ValidationIssue]:
    """Return local configuration findings. This is not a routing simulation."""

    issues: list[ValidationIssue] = []

    def add(level: str, code: str, message: str, target_type: str = "", target_id: str = "") -> None:
        issues.append(ValidationIssue(level, code, message, target_type, target_id))

    if project.schema_version != SCHEMA_VERSION:
        add("error", "ERR_SCHEMA", f"schema_version 必须为 {SCHEMA_VERSION}", "project", "")
    if project.routing_algorithm not in ("none", "rip", "ospf"):
        add("error", "ERR_ALGORITHM", "路由算法仅支持 none / rip / ospf", "project", "")

    # Unique stable identifiers and display names.
    seen: set[str] = set()
    names: set[str] = set()
    for device in project.devices:
        if device.device_id in seen:
            add("error", "ERR_DUPLICATE_DEVICE_ID", f"设备 ID {device.device_id} 重复", "device", device.device_id)
        seen.add(device.device_id)
        folded = device.name.strip().casefold()
        if not folded:
            add("error", "ERR_DEVICE_NAME", f"{device.device_id} 缺少设备名称", "device", device.device_id)
        elif folded in names:
            add("error", "ERR_DUPLICATE_DEVICE_NAME", f"设备名称“{device.name}”重复", "device", device.device_id)
        names.add(folded)
        if device.type not in DEVICE_SPECS:
            add("error", "ERR_DEVICE_TYPE", f"{device.name} 的设备类型“{device.type}”不受支持", "device", device.device_id)

    all_ip_owners: dict[str, list[tuple[str, str, str]]] = {}
    seen_interface_ids: set[str] = set()
    seen_macs: dict[str, tuple[str, str]] = {}
    for device in project.devices:
        if DEVICE_SPECS.get(device.type, {}).get("host") and device.gateway:
            try:
                validate_ipv4(device.gateway, "默认网关")
            except ProjectError as exc:
                add("error", "ERR_GATEWAY_FORMAT", f"{device.name}：{exc}", "device", device.device_id)
        for interface in device.interfaces:
            label = f"{device.name} · {interface.name}"
            if interface.interface_id in seen_interface_ids:
                add("error", "ERR_DUPLICATE_INTERFACE_ID", f"接口 ID {interface.interface_id} 重复", "interface", interface.interface_id)
            seen_interface_ids.add(interface.interface_id)
            if interface.name.strip() == "":
                add("error", "ERR_INTERFACE_NAME", f"{device.name} 存在未命名接口", "interface", interface.interface_id)
            if interface.mac:
                try:
                    mac = normalize_mac(interface.mac)
                except ProjectError as exc:
                    add("error", "ERR_MAC_FORMAT", f"{label}：{exc}", "interface", interface.interface_id)
                else:
                    if mac in seen_macs:
                        other = seen_macs[mac]
                        add("error", "ERR_DUPLICATE_MAC", f"MAC {mac} 被 {other[0]} · {other[1]} 与 {label} 重复占用", "interface", interface.interface_id)
                    else:
                        seen_macs[mac] = (device.name, interface.name)
            ip_valid = False
            ip_obj: ipaddress.IPv4Address | None = None
            if interface.ip:
                try:
                    ip_obj = ipaddress.IPv4Address(interface.ip)
                    ip_valid = True
                except ipaddress.AddressValueError:
                    add("error", "ERR_IP_FORMAT", f"{label}：IP“{interface.ip}”格式非法", "interface", interface.interface_id)
            if interface.prefix_length is not None and (not _is_int(interface.prefix_length) or not 0 <= interface.prefix_length <= 32):
                add("error", "ERR_PREFIX_RANGE", f"{label}：前缀长度必须在 0–32", "interface", interface.interface_id)
            elif ip_valid and interface.prefix_length is None:
                add("error", "ERR_PREFIX_MISSING", f"{label}：已填写 IP 但缺少前缀长度", "interface", interface.interface_id)
            elif not interface.ip and interface.prefix_length is not None:
                add("warning", "WARN_PREFIX_WITHOUT_IP", f"{label}：未填写 IP 但保留了前缀长度", "interface", interface.interface_id)
            if ip_valid and ip_obj is not None and device.enabled and interface.enabled:
                key = str(ip_obj)
                all_ip_owners.setdefault(key, []).append((device.device_id, device.name, interface.name))
            if not _is_int(interface.mtu) or not 68 <= interface.mtu <= 65535:
                add("error", "ERR_MTU_RANGE", f"{label}：MTU 必须在 68–65535 字节", "interface", interface.interface_id)

    for ip, owners in all_ip_owners.items():
        if len(owners) > 1:
            who = "、".join(f"{name}·{port}" for _, name, port in owners)
            add("error", "ERR_DUPLICATE_IP", f"IP {ip} 被重复配置：{who}", "interface", owners[0][0])

    # Links and interface occupancy.
    interfaces_by_key = {
        (device.device_id, interface.interface_id): interface
        for device in project.devices
        for interface in device.interfaces
    }
    used_ports: dict[tuple[str, str], str] = {}
    seen_links: set[str] = set()
    for link in project.links:
        if link.link_id in seen_links:
            add("error", "ERR_DUPLICATE_LINK_ID", f"链路 ID {link.link_id} 重复", "link", link.link_id)
        seen_links.add(link.link_id)
        ends = ((link.device_a, link.interface_a), (link.device_b, link.interface_b))
        for index, (device_id, interface_id) in enumerate(ends):
            if (device_id, interface_id) not in interfaces_by_key:
                add("error", "ERR_DANGLING_LINK", f"链路 {link.link_id} 的第 {index + 1} 个端点悬空", "link", link.link_id)
            elif (device_id, interface_id) in used_ports:
                add("error", "ERR_PORT_OCCUPIED", f"接口被多条链路占用：{link.link_id} 与 {used_ports[(device_id, interface_id)]}", "link", link.link_id)
            else:
                used_ports[(device_id, interface_id)] = link.link_id
        if link.device_a == link.device_b:
            add("error", "ERR_SELF_LINK", f"链路 {link.link_id} 不能连接同一设备", "link", link.link_id)
        if not _is_int(link.cost) or link.cost < 1:
            add("error", "ERR_LINK_COST", f"链路 {link.link_id} 的代价必须是正整数", "link", link.link_id)

    # Host gateway checks (local configuration warnings, not forwarding verdicts).
    for device in project.devices:
        if not DEVICE_SPECS.get(device.type, {}).get("host") or not device.enabled:
            continue
        if not device.gateway or not device.interfaces:
            active_with_ip = [i for i in device.interfaces if i.enabled and i.ip]
            if active_with_ip and not device.gateway:
                add("warning", "WARN_GATEWAY_MISSING", f"{device.name} 已配置 IP，但尚未填写默认网关", "device", device.device_id)
            continue
        iface = next((item for item in device.interfaces if item.enabled and item.ip), None)
        net = _network_for(iface) if iface is not None else None
        if net is not None and iface is not None:
            try:
                gw = ipaddress.IPv4Address(device.gateway)
            except ipaddress.AddressValueError:
                continue
            if gw not in net.network:
                add("warning", "WARN_GATEWAY_SUBNET", f"{device.name} 的网关 {device.gateway} 不在接口网段 {net.network}", "device", device.device_id)
            elif str(gw) == iface.ip:
                add("warning", "WARN_GATEWAY_SELF", f"{device.name} 的网关不能是自身接口地址", "device", device.device_id)

    # Routes: all references must resolve for a route to be committed.
    devices_by_id = {device.device_id: device for device in project.devices}
    seen_routes: set[str] = set()
    for route in project.routes:
        label = f"{route.destination}/{route.prefix_length}"
        if route.route_id in seen_routes:
            add("error", "ERR_DUPLICATE_ROUTE_ID", f"路由 ID {route.route_id} 重复", "route", route.route_id)
        seen_routes.add(route.route_id)
        device = devices_by_id.get(route.device_id)
        if device is None:
            add("error", "ERR_ROUTE_DEVICE", f"路由 {label} 引用了不存在的设备", "route", route.route_id)
            continue
        if device.type not in ("router", "firewall"):
            add("error", "ERR_ROUTE_DEVICE_TYPE", f"{device.name} 不是路由器，不能持有静态路由 {label}", "route", route.route_id)
        try:
            validate_ipv4(route.destination, "目的网络")
        except ProjectError as exc:
            add("error", "ERR_ROUTE_DESTINATION", f"{device.name}：{exc}", "route", route.route_id)
        if not _is_int(route.prefix_length) or not 0 <= route.prefix_length <= 32:
            add("error", "ERR_ROUTE_PREFIX", f"{device.name}：路由 {label} 的前缀非法", "route", route.route_id)
        try:
            hop = validate_ipv4(route.next_hop, "下一跳")
        except ProjectError as exc:
            add("error", "ERR_ROUTE_NEXT_HOP", f"{device.name}：{exc}", "route", route.route_id)
            hop = ""
        if hop == "0.0.0.0":
            add("error", "ERR_ROUTE_NEXT_HOP", f"{device.name}：下一跳不能是 0.0.0.0", "route", route.route_id)
        out = device.find_interface(route.out_interface_id)
        if out is None:
            add("error", "ERR_ROUTE_INTERFACE", f"{device.name}：路由 {label} 的出接口悬空", "route", route.route_id)
        elif not out.enabled or not device.enabled:
            add("warning", "WARN_ROUTE_INTERFACE_DISABLED", f"{device.name}：路由 {label} 的出接口或设备已停用", "route", route.route_id)
        if route.source != "static" or not _is_int(route.metric) or route.metric < 1:
            add("error", "ERR_ROUTE_FIELDS", f"{device.name}：静态路由 {label} 的来源或度量非法", "route", route.route_id)
        if hop and device.enabled:
            hop_obj = ipaddress.IPv4Address(hop)
            attached = []
            for iface in device.interfaces:
                net = _network_for(iface)
                if net is not None and iface.enabled:
                    attached.append(net.network)
            if attached and not any(hop_obj in net for net in attached):
                add("warning", "WARN_NEXT_HOP_UNREACHABLE", f"{device.name}：下一跳 {hop} 不在任何已配置接口的直连网段内", "route", route.route_id)

    # Isolated-device warning, only once a topology has actual content.
    if project.devices:
        active_nodes: set[str] = set()
        for link in project.links:
            if not link.enabled:
                continue
            a, b = devices_by_id.get(link.device_a), devices_by_id.get(link.device_b)
            if a is not None and b is not None and a.enabled and b.enabled:
                active_nodes.update((a.device_id, b.device_id))
        for device in project.devices:
            if device.enabled and device.device_id not in active_nodes:
                add("warning", "WARN_ISOLATED_DEVICE", f"{device.name} 当前没有启用的链路，处于孤立状态", "device", device.device_id)
    else:
        add("info", "INFO_EMPTY", "空白拓扑：可从左侧拖入或点击设备，逐步完成配置。", "project", "")

    order = {"error": 0, "warning": 1, "info": 2}
    issues.sort(key=lambda item: order.get(item.level, 9))
    return issues


def save_project_file(project: Project, path: str | Path) -> Path:
    """Validate and atomically write a UTF-8 JSON project."""
    errors = [issue for issue in validate_project(project) if issue.level == "error"]
    if errors:
        raise ProjectError("配置存在阻断错误，无法保存：" + "；".join(issue.message for issue in errors[:3]))
    file_path = Path(path)
    if not file_path.suffix:
        file_path = file_path.with_suffix(".json")
    payload = project.to_json()
    try:
        file_path.parent.mkdir(parents=True, exist_ok=True)
        temporary = file_path.with_name(file_path.name + ".tmp")
        with temporary.open("w", encoding="utf-8", newline="\n") as stream:
            stream.write(payload)
        os.replace(temporary, file_path)
    except OSError as exc:
        raise ProjectFileError(f"无法写入文件：{exc}") from exc
    return file_path


def load_project_file(path: str | Path) -> Project:
    project = Project.from_file(path)
    errors = [issue for issue in validate_project(project) if issue.level == "error"]
    if errors:
        raise ProjectFileError("文件配置不合法：" + "；".join(issue.message for issue in errors[:3]))
    return project


def sample_project() -> Project:
    """Return an editable copy of the six-node dual-router teaching case."""
    project = Project(name="双路由器通信 · 六节点示例")
    pc1 = Device(
        "pc1", "PC1", "pc", gateway="192.168.1.1",
        interfaces=[Interface("if-pc1-1", "eth0", "02:00:00:00:00:01", "192.168.1.2", 24, 1500)],
    )
    s1 = Device(
        "s1", "S1", "switch",
        interfaces=[
            Interface(f"if-s1-{i}", f"Eth0/{i}", f"02:00:00:00:00:{10 + i:02X}", "", None, 1500)
            for i in range(1, 9)
        ],
    )
    r1 = Device(
        "r1", "R1", "router",
        interfaces=[
            Interface("if-r1-1", "G0/0", "02:00:00:00:01:01", "192.168.1.1", 24, 1500),
            Interface("if-r1-2", "G0/1", "02:00:00:00:01:02", "10.0.0.1", 30, 1500),
            Interface("if-r1-3", "G0/2", "02:00:00:00:01:03", "", None, 1500),
            Interface("if-r1-4", "G0/3", "02:00:00:00:01:04", "", None, 1500),
        ],
    )
    r2 = Device(
        "r2", "R2", "router",
        interfaces=[
            Interface("if-r2-1", "G0/0", "02:00:00:00:02:01", "10.0.0.2", 30, 1500),
            Interface("if-r2-2", "G0/1", "02:00:00:00:02:02", "192.168.3.1", 24, 1500),
            Interface("if-r2-3", "G0/2", "02:00:00:00:02:03", "", None, 1500),
            Interface("if-r2-4", "G0/3", "02:00:00:00:02:04", "", None, 1500),
        ],
    )
    s2 = Device(
        "s2", "S2", "switch",
        interfaces=[
            Interface(f"if-s2-{i}", f"Eth0/{i}", f"02:00:00:00:00:{20 + i:02X}", "", None, 1500)
            for i in range(1, 9)
        ],
    )
    pc2 = Device(
        "pc2", "PC2", "pc", gateway="192.168.3.1",
        interfaces=[Interface("if-pc2-1", "eth0", "02:00:00:00:00:02", "192.168.3.2", 24, 1500)],
    )
    project.devices = [pc1, s1, r1, r2, s2, pc2]
    project.links = [
        Link("link-01", "pc1", "if-pc1-1", "s1", "if-s1-1"),
        Link("link-02", "s1", "if-s1-2", "r1", "if-r1-1"),
        Link("link-03", "r1", "if-r1-2", "r2", "if-r2-1"),
        Link("link-04", "r2", "if-r2-2", "s2", "if-s2-1"),
        Link("link-05", "s2", "if-s2-2", "pc2", "if-pc2-1"),
    ]
    project.routes = [
        RouteEntry("route-r1-remote", "r1", "192.168.3.0", 24, "10.0.0.2", "if-r1-2"),
        RouteEntry("route-r2-remote", "r2", "192.168.1.0", 24, "10.0.0.1", "if-r2-1"),
    ]
    project.layout = {
        # A compact U-shaped path: larger cards at the default window size,
        # and every hop remains easy to follow without crossing links.
        "pc1": {"x": 104.0, "y": 76.0},
        "s1": {"x": 270.0, "y": 76.0},
        "r1": {"x": 436.0, "y": 76.0},
        "r2": {"x": 436.0, "y": 292.0},
        "s2": {"x": 270.0, "y": 292.0},
        "pc2": {"x": 104.0, "y": 292.0},
    }
    project.initial_params = {
        "source_device_id": "pc1",
        "destination_ip": "192.168.3.2",
        "ttl": 64,
        "df": False,
        "payload_length": 4000,
        "ip_header_length": 20,
    }
    return project
