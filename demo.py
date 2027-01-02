"""B 部分自检：A 岗样例 + T02 逐条匹配 + 三套案例。"""

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))

from engine.ipv4 import Ipv4Fragmenter
from engine.routing.routing import lookup
from models import Topology
from simulation import simulate, title

A_EXAMPLE = ROOT / "cases" / "two_router_six_nodes.json"


def load(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def line(text):
    print("\n" + "=" * 76)
    print(text)
    print("=" * 76)


line("A 岗样例：pc1 → pc2（载荷 1000 B）")
data = load(ROOT / "cases" / "dual_route.json")
outcome = simulate(data)
for event in outcome["events"]:
    print(f"{event['seq']:>3}. [{title(event['type']):<10}] {event['device_id']:<4}{event.get('detail', '')}")
print(f"\n路径 {' → '.join(outcome['path'])}　到达 TTL {outcome['ttl_left']}　{outcome['reason']}")

line("A 岗原始样例（载荷 4000 B，MTU 1500，接入 C 的协议模块）")
big = simulate(load(A_EXAMPLE), protocol=Ipv4Fragmenter())
for event in big["events"]:
    if event["type"] == "FRAGMENT_SPLIT":
        print(f"{event['seq']:>3}. 分片：{event['detail']}（MTU {event['after']['mtu']}）")
        for item in event["fragments"]:
            print(f"      {item['packet_id']:<6} 总长 {item['total_length']:<5} 偏移 {item['offset']:<4} MF {int(item['mf'])}")
    elif event["type"] in ("FRAGMENT_RECEIVED", "REASSEMBLED"):
        print(f"{event['seq']:>3}. [{title(event['type'])}] {event['device_id']} {event.get('reason', '')}")
print(f"\n路径 {' → '.join(big['path'])}　到达 TTL {big['ttl_left']}　{big['reason']}")

line("T02 逐条匹配：目的 192.168.1.130")
t02 = Topology.from_dict({
    "devices": [
        {"device_id": "r1", "type": "router",
         "interfaces": [{"interface_id": "if-r1-1", "name": "G0/0", "ip": "192.168.1.1", "prefix_length": 24},
                        {"interface_id": "if-r1-2", "name": "G0/1", "ip": "10.0.0.1", "prefix_length": 30}]},
        {"device_id": "r2", "type": "router",
         "interfaces": [{"interface_id": "if-r2-1", "name": "G0/0", "ip": "10.0.0.2", "prefix_length": 30}]},
    ],
    "routes": [
        {"route_id": "r1-/16", "device_id": "r1", "destination": "192.168.0.0", "prefix_length": 16, "next_hop": "10.0.0.2"},
        {"route_id": "r1-/24", "device_id": "r1", "destination": "192.168.1.0", "prefix_length": 24, "next_hop": "10.0.0.2"},
        {"route_id": "r1-/25", "device_id": "r1", "destination": "192.168.1.128", "prefix_length": 25, "next_hop": "10.0.0.2"},
        {"route_id": "r1-默认", "device_id": "r1", "destination": "0.0.0.0", "prefix_length": 0, "next_hop": "10.0.0.2"},
        {"route_id": "r1-无关", "device_id": "r1", "destination": "172.16.8.0", "prefix_length": 24, "next_hop": "10.0.0.2"},
    ],
    "links": [{"link_id": "l1", "endpoints": [{"device_id": "r1", "interface_id": "if-r1-2"},
                                              {"device_id": "r2", "interface_id": "if-r2-1"}]}],
})
decision = lookup(t02.device("r1"), "192.168.1.130")
print(f"{'route_id':<10}{'前缀':<20}{'按位与':<16}{'匹配':<6}{'AD':<4}{'度量':<5}状态")
for item in decision.candidates:
    print(f"{item.route_id:<10}{item.prefix:<20}{item.and_result:<16}"
          f"{'是' if item.matched else '否':<6}{item.admin_distance:<4}{item.metric:<5}{item.status}")
print("\n淘汰原因：")
for item in decision.candidates:
    print(f"  {item.route_id:<10}{item.reason}")
print(f"\n结论：{decision.summary()}")

line("案例一览")
for path in sorted((ROOT / "cases").glob("*.json")):
    data = load(path)
    if "topology" not in data:
        continue
    result = simulate(data, protocol=Ipv4Fragmenter())
    state = "送达" if result["ok"] else result["reason"]
    print(f"{path.name:<28}TTL {result.get('ttl_left', 0):<4}{state}")
