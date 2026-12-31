import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from engine.routing import build_table, subnet_of
from engine.routing.routing import lookup
from models import Topology

A_EXAMPLE = ROOT / "cases" / "two_router_six_nodes.json"


def load(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def t02_topology():
    return Topology.from_dict({
        "devices": [
            {"device_id": "r1", "type": "router",
             "interfaces": [{"interface_id": "if-r1-1", "name": "G0/0", "ip": "192.168.1.1", "prefix_length": 24},
                            {"interface_id": "if-r1-2", "name": "G0/1", "ip": "10.0.0.1", "prefix_length": 30}]},
            {"device_id": "r2", "type": "router",
             "interfaces": [{"interface_id": "if-r2-1", "name": "G0/0", "ip": "10.0.0.2", "prefix_length": 30}]},
        ],
        "routes": [
            {"route_id": "s16", "device_id": "r1", "destination": "192.168.0.0", "prefix_length": 16, "next_hop": "10.0.0.2"},
            {"route_id": "s24", "device_id": "r1", "destination": "192.168.1.0", "prefix_length": 24, "next_hop": "10.0.0.2"},
            {"route_id": "s25", "device_id": "r1", "destination": "192.168.1.128", "prefix_length": 25, "next_hop": "10.0.0.2"},
            {"route_id": "s00", "device_id": "r1", "destination": "0.0.0.0", "prefix_length": 0, "next_hop": "10.0.0.2"},
            {"route_id": "sx", "device_id": "r1", "destination": "172.16.8.0", "prefix_length": 24, "next_hop": "10.0.0.2"},
        ],
        "links": [{"link_id": "l1", "endpoints": [{"device_id": "r1", "interface_id": "if-r1-2"},
                                                  {"device_id": "r2", "interface_id": "if-r2-1"}]}],
    })


class T02Test(unittest.TestCase):
    def setUp(self):
        self.device = t02_topology().device("r1")
        self.result = lookup(self.device, "192.168.1.130")

    def test_slash25_wins(self):
        self.assertEqual(self.result.winner.route_id, "s25")
        self.assertEqual(self.result.winner.prefix_length, 25)
        self.assertEqual(self.result.egress.interface_id, "if-r1-2")
        self.assertEqual(self.result.mtu, 1500)

    def test_all_candidates_have_verdict(self):
        self.assertEqual(len(self.result.candidates), 7)
        for item in self.result.candidates:
            self.assertTrue(item.reason)
        masked = [item for item in self.result.candidates if item.route_id == "sx"][0]
        self.assertEqual(masked.status, "masked_out")
        shorter = [item for item in self.result.candidates if item.route_id in ("s16", "s24", "s00")]
        self.assertTrue(all(item.status == "shorter_prefix" for item in shorter))

    def test_admin_distance_preferred_on_tie(self):
        topo = Topology.from_dict({
            "devices": [
                {"device_id": "r1", "type": "router",
                 "interfaces": [{"interface_id": "if-r1-1", "name": "G0/0", "ip": "10.0.0.1", "prefix_length": 30}]},
                {"device_id": "r2", "type": "router",
                 "interfaces": [{"interface_id": "if-r2-1", "name": "G0/0", "ip": "10.0.0.2", "prefix_length": 30}]},
            ],
            "routes": [
                {"route_id": "low-ad", "device_id": "r1", "destination": "192.168.9.0", "prefix_length": 24,
                 "next_hop": "10.0.0.2", "source": "static", "administrative_distance": 1, "metric": 50},
                {"route_id": "high-ad", "device_id": "r1", "destination": "192.168.9.0", "prefix_length": 24,
                 "next_hop": "10.0.0.2", "source": "static", "administrative_distance": 110, "metric": 1},
            ],
            "links": [{"link_id": "l1", "endpoints": [{"device_id": "r1", "interface_id": "if-r1-1"},
                                                      {"device_id": "r2", "interface_id": "if-r2-1"}]}],
        })
        result = lookup(topo.device("r1"), "192.168.9.9")
        self.assertEqual(result.winner.route_id, "low-ad")
        rejected = [item for item in result.candidates if item.route_id == "high-ad"][0]
        self.assertEqual(rejected.status, "higher_admin_distance")

    def test_invalid_route_is_excluded(self):
        topo = t02_topology()
        device = topo.device("r1")
        device.routes[0].next_hop = "192.0.2.9"
        table = build_table(device)
        invalid = [item for item in table if item.route_id == "s16"][0]
        self.assertFalse(invalid.valid)
        self.assertIn("直连网段", invalid.invalid_reason)
        self.assertNotEqual(lookup(device, "192.168.1.130").winner.route_id, "s16")

    def test_disabled_route_falls_back_to_direct(self):
        topo = t02_topology()
        device = topo.device("r1")
        device.routes[2].enabled = False
        result = lookup(device, "192.168.1.130")
        self.assertEqual(result.winner.route_id, "r1-C01")
        self.assertTrue(result.winner.direct)


class AExampleTest(unittest.TestCase):
    def test_example_loads_with_gateway_route(self):
        topo = Topology.from_dict(load(A_EXAMPLE))
        self.assertEqual(sorted(topo.devices), ["pc1", "pc2", "r1", "r2", "s1", "s2"])
        pc1 = topo.device("pc1")
        self.assertTrue(any(item.prefix_length == 0 and item.next_hop == "192.168.1.1" for item in pc1.routes))
        switch = topo.device("s1")
        self.assertTrue(all(not item.l3 for item in switch.interfaces))

    def test_remote_route_selected(self):
        topo = Topology.from_dict(load(A_EXAMPLE))
        result = lookup(topo.device("r1"), "192.168.3.2")
        self.assertEqual(result.winner.route_id, "route-r1-remote")
        self.assertEqual(result.winner.next_hop, "10.0.0.2")

    def test_subnet_math(self):
        info = subnet_of("192.168.1.130", 25)
        self.assertEqual(info["network"], "192.168.1.128")
        self.assertEqual(info["usable"], 126)


if __name__ == "__main__":
    unittest.main()
