"""共享数据模型入口。"""

from .schema import (
    ADMIN_DISTANCE,
    SCHEMA_VERSION,
    Device,
    Interface,
    Link,
    RouteEntry,
    Topology,
    as_ip,
    as_network,
    auto_mac,
)

__all__ = [
    "ADMIN_DISTANCE",
    "SCHEMA_VERSION",
    "Device",
    "Interface",
    "Link",
    "RouteEntry",
    "Topology",
    "as_ip",
    "as_network",
    "auto_mac",
]
