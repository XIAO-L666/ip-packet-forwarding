"""统一数据模型：与 A 岗项目文件 schema 1.0 对齐，兼容 B 内部紧凑写法。"""

from __future__ import annotations

import ipaddress
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple

SCHEMA_VERSION = "1.0"

ADMIN_DISTANCE = {"direct": 0, "static": 1}

IPv4 = ipaddress.IPv4Address
IPv4Net = ipaddress.IPv4Network


def as_ip(value: str) -> IPv4:
    return ipaddress.IPv4Address(str(value).strip())


def as_network(address: str, prefix_length: int) -> IPv4Net:
    return ipaddress.IPv4Network(f"{str(address).strip()}/{int(prefix_length)}", strict=False)


def auto_mac(device_index: int, interface_index: int) -> str:
    return f"02:00:{device_index:02x}:{interface_index:02x}:00:01"


@dataclass
class Interface:
    interface_id: str
    name: str
    ip: Optional[str] = None
    prefix_length: Optional[int] = None
    mac: str = ""
    mtu: int = 1500
    enabled: bool = True
    device_id: str = field(default="", repr=False, compare=False)

    @property
    def l3(self) -> bool:
        return self.enabled and self.ip is not None and self.prefix_length is not None

    @property
    def address(self) -> IPv4:
        return as_ip(self.ip)

    @property
    def network(self) -> IPv4Net:
        return as_network(self.ip, self.prefix_length)

    def holds(self, address: str) -> bool:
        if not self.l3:
            return False
        try:
            return as_ip(address) in self.network
        except ValueError:
            return False

    def is_address(self, address: str) -> bool:
        return self.l3 and self.address == as_ip(address)

    def to_dict(self) -> dict:
        return {
            "interface_id": self.interface_id,
            "name": self.name,
            "mac": self.mac,
            "ip": self.ip or "",
            "prefix_length": self.prefix_length,
            "mtu": self.mtu,
            "enabled": self.enabled,
        }


@dataclass
class RouteEntry:
    route_id: str
    dst: str
    prefix_length: int
    next_hop: Optional[str] = None
    interface_id: Optional[str] = None
    origin: str = "static"
    admin_distance: int = 1
    metric: int = 0
    enabled: bool = True
    valid: bool = True
    invalid_reason: str = ""

    @property
    def network(self) -> IPv4Net:
        return as_network(self.dst, self.prefix_length)

    @property
    def direct(self) -> bool:
        return self.origin == "direct"

    def to_dict(self) -> dict:
        data = {
            "route_id": self.route_id,
            "destination": str(self.network.network_address),
            "prefix_length": self.prefix_length,
            "next_hop": self.next_hop,
            "out_interface_id": self.interface_id,
            "source": self.origin,
            "administrative_distance": self.admin_distance,
            "metric": self.metric,
            "enabled": self.enabled,
            "valid": self.valid,
        }
        if self.invalid_reason:
            data["invalid_reason"] = self.invalid_reason
        return data


@dataclass
class Device:
    device_id: str
    name: str
    type: str = "router"
    enabled: bool = True
    interfaces: List[Interface] = field(default_factory=list)
    routes: List[RouteEntry] = field(default_factory=list)
    gateway: Optional[str] = None
    nat: dict = field(default_factory=dict)

    @property
    def is_switch(self) -> bool:
        return self.type == "switch"

    def interface(self, interface_id: str) -> Optional[Interface]:
        for item in self.interfaces:
            if item.interface_id == interface_id:
                return item
        return None

    def interface_holding(self, address: str) -> Optional[Interface]:
        for item in self.interfaces:
            if item.enabled and item.is_address(address):
                return item
        return None

    def l3_interfaces(self) -> List[Interface]:
        return [item for item in self.interfaces if item.l3]

    def egress_for(self, next_hop: str) -> Optional[Interface]:
        for item in self.l3_interfaces():
            if item.holds(next_hop):
                return item
        return None

    def to_dict(self) -> dict:
        data = {
            "device_id": self.device_id,
            "name": self.name,
            "type": self.type,
            "enabled": self.enabled,
            "interfaces": [item.to_dict() for item in self.interfaces],
        }
        if self.gateway:
            data["gateway"] = self.gateway
        if self.nat:
            data["nat"] = self.nat
        return data


@dataclass
class Link:
    link_id: str
    a_device: str
    a_interface: str
    b_device: str
    b_interface: str
    enabled: bool = True
    cost: int = 1

    def ends(self) -> List[Tuple[str, str]]:
        return [(self.a_device, self.a_interface), (self.b_device, self.b_interface)]

    def other(self, device_id: str, interface_id: str) -> Tuple[str, str]:
        if (device_id, interface_id) == (self.a_device, self.a_interface):
            return self.b_device, self.b_interface
        return self.a_device, self.a_interface

    def to_dict(self) -> dict:
        return {
            "link_id": self.link_id,
            "enabled": self.enabled,
            "cost": self.cost,
            "endpoints": [{"device_id": self.a_device, "interface_id": self.a_interface},
                          {"device_id": self.b_device, "interface_id": self.b_interface}],
        }


def _route_from(item: dict, fallback_id: str) -> RouteEntry:
    return RouteEntry(
        route_id=str(item.get("route_id") or fallback_id),
        dst=str(item.get("destination") or item.get("dst") or "0.0.0.0"),
        prefix_length=int(item.get("prefix_length", 0)),
        next_hop=(item.get("next_hop") or None),
        interface_id=(item.get("out_interface_id") or item.get("interface_id") or None),
        origin=str(item.get("source") or item.get("origin") or "static"),
        admin_distance=int(item.get("administrative_distance", item.get("admin_distance", 1))),
        metric=int(item.get("metric", 0)),
        enabled=bool(item.get("enabled", True)),
    )


@dataclass
class Topology:
    topology_id: str = "T0"
    name: str = ""
    schema_version: str = SCHEMA_VERSION
    devices: Dict[str, Device] = field(default_factory=dict)
    links: List[Link] = field(default_factory=list)

    @classmethod
    def from_dict(cls, data: dict) -> "Topology":
        payload = data.get("topology", data)
        devices: Dict[str, Device] = {}

        for device_index, raw in enumerate(payload.get("devices", []), start=1):
            device_id = str(raw["device_id"]).strip()
            if device_id in devices:
                raise ValueError(f"设备 ID 重复：{device_id}")
            interfaces: List[Interface] = []
            for interface_index, item in enumerate(raw.get("interfaces", []), start=1):
                name = str(item.get("name") or f"Eth{interface_index}")
                ip = (item.get("ip") or "").strip() or None
                prefix = item.get("prefix_length")
                interfaces.append(Interface(
                    interface_id=str(item.get("interface_id") or f"if-{device_id}-{interface_index}"),
                    name=name,
                    ip=ip,
                    prefix_length=int(prefix) if (ip and prefix is not None) else None,
                    mac=str(item.get("mac") or auto_mac(device_index, interface_index)),
                    mtu=int(item.get("mtu", 1500)),
                    enabled=bool(item.get("enabled", True)),
                    device_id=device_id,
                ))
            routes = [_route_from(item, f"{device_id}-S{index:02d}")
                      for index, item in enumerate(raw.get("routes", []), start=1)]
            devices[device_id] = Device(
                device_id=device_id,
                name=str(raw.get("name") or device_id),
                type=str(raw.get("type", "router")),
                enabled=bool(raw.get("enabled", True)),
                interfaces=interfaces,
                routes=routes,
                gateway=(raw.get("gateway") or None),
                nat=raw.get("nat") or {},
            )

        for index, item in enumerate(payload.get("routes", []), start=1):
            device_id = str(item.get("device_id", "")).strip()
            if device_id not in devices:
                raise ValueError(f"路由 {item.get('route_id')} 引用了不存在的设备 {device_id}")
            devices[device_id].routes.append(_route_from(item, f"{device_id}-S{index:02d}"))

        links: List[Link] = []
        for index, item in enumerate(payload.get("links", []), start=1):
            if "endpoints" in item:
                left, right = item["endpoints"][0], item["endpoints"][1]
                a_device, a_interface = str(left["device_id"]), str(left["interface_id"])
                b_device, b_interface = str(right["device_id"]), str(right["interface_id"])
            else:
                a_device, a_interface = str(item["a_device"]), str(item["a_interface"])
                b_device, b_interface = str(item["b_device"]), str(item["b_interface"])
            links.append(Link(
                link_id=str(item.get("link_id") or f"link-{index:02d}"),
                a_device=a_device, a_interface=a_interface,
                b_device=b_device, b_interface=b_interface,
                enabled=bool(item.get("enabled", True)),
                cost=int(item.get("cost", 1)),
            ))

        topology = cls(
            topology_id=str(payload.get("topology_id") or data.get("topology_id") or "T0"),
            name=str(payload.get("name") or data.get("name") or ""),
            schema_version=str(data.get("schema_version", payload.get("schema_version", SCHEMA_VERSION))),
            devices=devices,
            links=links,
        )
        topology._sync_gateways()
        for link in links:
            for device_id, interface_id in link.ends():
                if device_id not in devices:
                    raise ValueError(f"链路引用了不存在的设备：{device_id}")
                if devices[device_id].interface(interface_id) is None:
                    raise ValueError(f"链路引用了不存在的接口：{interface_id}")
        return topology

    def _sync_gateways(self) -> None:
        for device in self.devices.values():
            if not device.gateway:
                continue
            has_default = any(item.prefix_length == 0 for item in device.routes)
            if has_default:
                continue
            device.routes.append(RouteEntry(
                route_id=f"{device.device_id}-S00",
                dst="0.0.0.0",
                prefix_length=0,
                next_hop=device.gateway,
            ))

    def device(self, device_id: str) -> Device:
        if device_id not in self.devices:
            raise LookupError(f"拓扑中没有设备 {device_id}")
        return self.devices[device_id]

    def link_of(self, device_id: str, interface_id: str) -> Link:
        for link in self.links:
            if (device_id, interface_id) in link.ends():
                return link
        raise LookupError(f"接口 {interface_id} 没有连接链路")

    def peer(self, device_id: str, interface_id: str) -> Tuple[Device, Interface, Link]:
        link = self.link_of(device_id, interface_id)
        peer_device, peer_interface = link.other(device_id, interface_id)
        device = self.device(peer_device)
        interface = device.interface(peer_interface)
        if interface is None:
            raise LookupError(f"对端接口不存在：{peer_interface}")
        return device, interface, link

    def locate(self, address: str) -> Tuple[Device, Interface]:
        for device in self.devices.values():
            for item in device.interfaces:
                if item.enabled and item.is_address(address):
                    return device, item
        raise LookupError(f"地址 {address} 不属于拓扑中任何接口")

    def owners(self, address: str) -> List[Tuple[Device, Interface]]:
        found = []
        for device in self.devices.values():
            for item in device.interfaces:
                if item.enabled and item.is_address(address):
                    found.append((device, item))
        return found

    def to_dict(self) -> dict:
        payload = {
            "devices": [item.to_dict() for item in self.devices.values()],
            "links": [item.to_dict() for item in self.links],
            "routes": [entry.to_dict() for device in self.devices.values() for entry in device.routes],
        }
        return {
            "schema_version": self.schema_version,
            "topology_id": self.topology_id,
            "name": self.name,
            "topology": payload,
        }
