"""图构建：邻接、交换机端口选择。"""

from __future__ import annotations

from typing import List, Optional, Tuple

from models import Device, Interface, Link, Topology


def peers(topology: Topology, device_id: str) -> List[Tuple[Interface, Device, Interface, Link]]:
    device = topology.device(device_id)
    found = []
    for link in topology.links:
        if not link.enabled:
            continue
        for interface in device.interfaces:
            if (device_id, interface.interface_id) not in link.ends():
                continue
            peer_device_id, peer_interface_id = link.other(device_id, interface.interface_id)
            peer_device = topology.device(peer_device_id)
            found.append((interface, peer_device, peer_device.interface(peer_interface_id), link))
    return found


def switch_port_towards(topology: Topology, switch_id: str, ingress: str,
                        target_mac: str) -> Optional[Interface]:
    queue = [switch_id]
    visited = {switch_id}
    while queue:
        current_id = queue.pop(0)
        for interface, peer_device, peer_interface, _ in peers(topology, current_id):
            if current_id == switch_id and interface.interface_id == ingress:
                continue
            if peer_device.is_switch:
                if peer_device.device_id not in visited:
                    visited.add(peer_device.device_id)
                    queue.append(peer_device.device_id)
                continue
            if peer_interface and peer_interface.mac.lower() == target_mac.lower():
                return interface
    return None
