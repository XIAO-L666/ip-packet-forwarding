"""单包与顺序报文调度。每轮独立维护地址映射、事件和快照。"""

from __future__ import annotations

from typing import List, Optional, Tuple
from base64 import b64encode
from struct import unpack_from

from engine.routing.graph import switch_port_towards
from engine.routing.routing import lookup
from models import Device, Interface, Topology
from engine.ipv4 import NAPT, Ipv4Fragmenter, StaticNAT, build_icmp_error, decode_ipv4, encode_ipv4
from engine.ipv4.napt import transport_packet


class Scheduler:
    def __init__(self, topology: Topology, protocol=None, hop_limit: int = 32) -> None:
        self.topology = topology
        self.protocol = protocol
        self.hop_limit = hop_limit
        self.events: List[dict] = []
        self.snapshots: List[dict] = []
        self.path: List[str] = []
        self.reason = ""
        self.ttl_left = 0
        self._clock = 0
        self._packet_index = 0
        self._device_id = ""
        self._ttl = 0

    def run(self, task: dict) -> dict:
        self.events, self.snapshots = [], []
        self.path, self.reason, self.ttl_left = [], "", 0
        self._clock, self._packet_index = 0, 0
        self._nat = {}
        if "exchange" in task:
            return self._exchange(task["exchange"])
        return self._single(task)

    def _exchange(self, steps):
        """每次运行重建映射。回复从先前实际交付的报文取反向端点。"""
        results, delivered = [], {}
        for step in steps:
            if not isinstance(step, dict):
                raise ValueError("exchange 条目须为对象")
            ttl = step.get("ttl", 64)
            if type(ttl) is not int or not 1 <= ttl <= 255:
                raise ValueError("TTL 必须为 1 到 255 的整数")
            ref = step.get("reply_to")
            if ref is not None:
                if not isinstance(ref, str) or ref not in delivered:
                    raise ValueError("reply_to 只能引用之前的报文 ID")
                if delivered[ref] is None:
                    pid = self._next_packet_id()
                    self.path, self._ttl, self._device_id = [], 0, "scheduler"
                    self._emit("REPLY_SKIPPED", pid, reply_to=ref, reason="原请求未交付")
                    results.append(dict(packet_id=pid, ok=False, path=[], ttl_left=0, delivered=None,
                                        reason="原请求未交付", reply_to=ref))
                    delivered[pid] = None
                    continue
                previous = delivered[ref]
                src, dst = previous["dst_ip"], previous["src_ip"]
                sport, dport = previous["dst_port"], previous["src_port"]
                proto = previous["protocol"]
            else:
                src, dst = step.get("src"), step.get("dst")
                sport, dport = step.get("src_port"), step.get("dst_port")
                proto = step.get("protocol")
                if not all(isinstance(ip, str) for ip in (src, dst)):
                    raise ValueError("请求须指定 src 和 dst IPv4 地址")
                if any(type(p) is not int or not 1 <= p <= 65535 for p in (sport, dport)):
                    raise ValueError("端口必须为 1 到 65535 的整数")
            if type(proto) is not int or proto not in (6, 17):
                raise ValueError("exchange 仅支持 TCP 6 或 UDP 17")
            raw = transport_packet(src, dst, sport, dport, proto, ttl=ttl,
                                   identification=(self._packet_index + 1) % 65536)
            result = self._single(dict(src=src, dst=dst, ttl=ttl, df=True, wire=raw,
                                       payload_length=len(raw)-20, reply_to=ref))
            pid = f"P{self._packet_index}"
            delivered[pid] = self.events[-1]["after"] if result["ok"] else None
            results.append(dict(packet_id=pid, reply_to=ref, delivered=delivered[pid],
                                **{k: result[k] for k in ("ok","path","ttl_left","reason")}))
        count = sum(p["ok"] for p in results)
        return dict(ok=count == len(results), reason=f"已交付 {count}/{len(results)} 个报文",
                    packets=results, path=results[-1]["path"], ttl_left=results[-1]["ttl_left"],
                    events=self.events, snapshots=self.snapshots)

    def _single(self, task):
        self.reason = ""

        src = str(task["src"])
        dst = str(task["dst"])
        ttl = int(task.get("ttl", 64))
        header = int(task.get("header_length", 20))
        payload = int(task.get("payload_length", 60))
        df = bool(task.get("df", False))

        device, interface = self.topology.locate(src)
        packet_id = self._next_packet_id()
        factory = getattr(self.protocol, "new_run", None)
        if "wire" in task and not factory:
            factory = Ipv4Fragmenter().new_run
        self._datagram = factory(task, packet_id) if factory else None
        if self._datagram:
            for node in self.topology.devices.values():
                config = node.nat
                if node.device_id in self._nat:
                    continue
                if config.get("enabled") and config.get("mode") in ("static", "napt"):
                    inside = config.get("inside_interface_id")
                    outside = config.get("outside_interface_id")
                    ports = {i.interface_id for i in node.l3_interfaces()}
                    if inside == outside or not {inside, outside} <= ports:
                        raise ValueError("NAT 需要两个不同的有效三层接口")
                    if config["mode"] == "napt":
                        if "wire" not in task:
                            raise ValueError("NAPT 案例须使用 exchange 传入 TCP/UDP 报文")
                        self._nat[node.device_id] = NAPT(str(node.interface(outside).address),
                                                        config.get("first_port", 62001),
                                                        config.get("last_port", 65535))
                    else:
                        self._nat[node.device_id] = StaticNAT(config["rules"])
        if self._datagram:
            self._datagram.receiver.on_timeout = self._timeout_error
        size = header + payload
        self.path = [device.device_id]
        self.ttl_left = ttl
        self._device_id, self._ttl = device.device_id, ttl
        self._emit("START", packet_id, before={}, reply_to=task.get("reply_to"),
                   after={"ttl": ttl, "total_length": size, "dst": dst},
                   reason="源端封装后发出",
                   detail=f"{device.device_id} 从 {interface.name} 发出，目的 {dst}，总长 {size} B，TTL {ttl}")
        ok = self._walk(device, dst, packet_id, ttl, size, header, df, 0)
        if self._datagram:
            # 单包调度已无在途子片。若尚有缺口，推进模拟时钟至到期点。
            receiver = self._datagram.receiver
            deadline = receiver.next_deadline
            if deadline is not None:
                self._clock = max(self._clock, deadline - 1)
                self._device_id = self._receiver_id
                if receiver.expire(self._clock + 1) and self.events[-1]["type"] != "REASSEMBLY_TIMEOUT":
                    self._emit("REASSEMBLY_TIMEOUT", packet_id, reason="缺少首片，无法构造 ICMP")
            if self.events[-1]["type"] == "REASSEMBLY_TIMEOUT":
                ok, self.reason = False, "目的端重组超时"
            elif ok and self.events[-1]["type"] != "DELIVER":
                ok, self.reason = False, "目的端分片尚未收齐"
        if not self.reason:
            self.reason = "已完成" if ok else "未完成"
        return {
            "ok": ok,
            "reason": self.reason,
            "path": self.path,
            "ttl_left": self.ttl_left,
            "events": self.events,
            "snapshots": self.snapshots,
        }

    def _translate(self, device, packet_id, direction):
        raw, event = self._nat[device.device_id].translate(self._datagram.packets[packet_id], direction)
        self._emit(event.pop("type"), packet_id, **event)
        if raw is None:
            self.reason, self.ttl_left = event["reason"], self._ttl
            return None
        self._datagram.packets[packet_id] = raw
        return event["after"]["dst_ip"]

    def _walk(self, device: Device, dst: str, packet_id: str, ttl: int,
              size: int, header: int, df: bool, depth: int, ingress=None) -> bool:
        self._device_id, self._ttl = device.device_id, ttl

        # 回程必须先反查映射，否则外侧接口地址会被判为本机交付。
        if device.device_id in self._nat and ingress == device.nat["outside_interface_id"]:
            table = self._nat[device.device_id]
            if not isinstance(table, NAPT) or dst == table.outside_ip:
                dst = self._translate(device, packet_id, "inbound")
                if dst is None:
                    return False

        owner = device.interface_holding(dst)
        if owner is not None:
            if self._datagram and packet_id != self._datagram.root:
                self._receiver_id = device.device_id
                self._emit("FRAGMENT_RECEIVED", packet_id, after={"total_length": size},
                           reason="目的端缓存分片")
                complete = self._datagram.receive(packet_id, self._clock)
                if complete is None:
                    return True
                packet_id = self._datagram.root
                ttl = complete["ttl"]
                self._ttl = ttl
                self._emit("REASSEMBLED", packet_id, after=complete,
                           reason="载荷完整且与源端逐字节一致")
            received = {"ttl": ttl}
            if self._datagram and packet_id in self._datagram.packets:
                h, segment = decode_ipv4(self._datagram.packets[packet_id])
                if h["protocol"] in (6, 17):
                    src_port, dst_port = unpack_from("!HH", segment)
                    received.update(h, src_port=src_port, dst_port=dst_port)
            self._emit("DELIVER", packet_id, before={"ttl": ttl}, after=received,
                       reason="目的地址是本机接口",
                       detail=f"{dst} 是 {device.device_id} 的 {owner.name}，报文交付本机")
            self.reason, self.ttl_left = "目的主机已收到", ttl
            return True

        if depth >= self.hop_limit:
            self._emit("HOP_LIMIT", packet_id, reason="超过跳数上限",
                       detail=f"超过 {self.hop_limit} 跳，停止推演")
            self.reason, self.ttl_left = "超过跳数上限", ttl
            return False

        # 保留进入本跳时的原包，供差错报文引用。
        self._incoming = self._datagram.packets[packet_id] if self._datagram else None
        if depth and device.type in ("router", "firewall") and ttl <= 1:
            self._ttl = 0
            self._emit("TTL_EXPIRED", packet_id, icmp={"type": 11, "code": 0},
                       before={"ttl": ttl}, after={"ttl": 0},
                       reason="TTL 耗尽", detail="终止转发，检查 ICMP 11/0 回程")
            self.reason, self.ttl_left = "TTL 超时", 0
            return False

        decision = lookup(device, dst)
        self._emit("ROUTE_LOOKUP", packet_id,
                   route_id=decision.winner.route_id if decision.winner else None,
                   before={"dst": dst}, after={"candidates": len(decision.candidates)},
                   reason=decision.summary(),
                   detail=f"{device.device_id} 逐条比较 {len(decision.candidates)} 条路由",
                   candidates=[item.to_dict() for item in decision.candidates])
        if decision.winner is None or decision.egress is None:
            self._emit("UNREACHABLE", packet_id, icmp={"type": 3, "code": 0} if depth else None,
                       reason="没有可用路由", detail=f"{device.device_id} 无路由可达 {dst}")
            self.reason, self.ttl_left = "目的网络不可达", ttl
            return False

        route = decision.winner
        egress = decision.egress
        target = dst if route.direct else route.next_hop
        self._emit("ROUTE_SELECT", packet_id, route_id=route.route_id,
                   before={"route_id": None},
                   after={"route_id": route.route_id, "next_hop": route.next_hop,
                          "out_interface_id": egress.interface_id, "mtu": egress.mtu},
                   reason=f"前缀 {route.prefix_length} 最长且管理距离/度量最优",
                   detail=decision.summary())

        owners = self.topology.owners(target)
        if not owners:
            self._emit("ARP_UNRESOLVED", packet_id, reason="链路层地址无法解析",
                       detail=f"{target} 没有任何接口应答")
            self.reason, self.ttl_left = "下一跳不可达（ARP 未解析）", ttl
            return False
        if len(owners) > 1:
            names = ",".join(item[0].device_id for item in owners)
            self._emit("AMBIGUOUS_NEXT_HOP", packet_id, reason="下一跳地址歧义",
                       detail=f"{target} 同时属于 {names}，无法唯一定位，中止本次转发")
            self.reason, self.ttl_left = "下一跳地址歧义", ttl
            return False
        next_device, next_interface = owners[0]
        self._emit("ARP_RESOLVE", packet_id, reason="按下一跳查 MAC",
                   after={"target": target, "mac": next_interface.mac},
                   detail=f"解析 {target} 的 MAC {next_interface.mac}")

        if depth and device.type in ("router", "firewall"):
            ttl -= 1
            self._ttl = ttl
            before, after = {"ttl": ttl + 1}, {"ttl": ttl}
            if self._datagram:
                before["checksum"], after["checksum"] = self._datagram.set_ttl(packet_id, ttl)
            self._emit("TTL_DECREMENT", packet_id, before=before, after=after,
                       reason="路由器转发前 TTL 减 1",
                       detail=f"{device.device_id} 把 TTL 从 {ttl + 1} 减为 {ttl}")

        if (device.device_id in self._nat and ingress == device.nat["inside_interface_id"]
                and egress.interface_id == device.nat["outside_interface_id"]):
            if self._translate(device, packet_id, "outbound") is None:
                return False

        if size > egress.mtu:
            return self._split(device, egress, dst, next_interface.mac,
                               packet_id, ttl, size, header, df, depth)

        self._device_id, self._ttl = device.device_id, ttl
        self._emit("FORWARD", packet_id, route_id=route.route_id,
                   before={"ttl": ttl}, after={"ttl": ttl},
                   reason="按出接口转发",
                   detail=f"从 {egress.interface_id} 发出，交给 {target}（MTU {egress.mtu}）",
                   egress=egress.interface_id, next_hop=target, mtu=egress.mtu,
                   total_length=size)
        hop = self._l2_hop(device, egress, next_interface.mac, packet_id)
        if hop is None:
            return False
        return self._walk(hop[0], dst, packet_id, ttl, size, header, df, depth + 1, hop[1])

    def _l2_hop(self, device: Device, egress: Interface, dest_mac: str,
                packet_id: str) -> Optional[Tuple[Device, str]]:
        peer_device, peer_interface, _ = self.topology.peer(device.device_id, egress.interface_id)
        self._append(peer_device.device_id)
        ingress = peer_interface.interface_id
        guard = 0
        while peer_device.is_switch:
            guard += 1
            if guard > self.hop_limit:
                self._emit("LOOP_DETECTED", packet_id, reason="二层链路成环",
                           detail="交换机转发层数超过上限")
                self.reason, self.ttl_left = "检测到二层环路", 0
                return None
            port = switch_port_towards(self.topology, peer_device.device_id, ingress, dest_mac)
            if port is None:
                ports = [item for item in peer_device.interfaces
                         if item.interface_id != ingress and item.enabled]
                if len(ports) != 1:
                    self._emit("SWITCH_FLOOD_DROP", packet_id, reason="MAC 表未命中且无法确定端口",
                               detail=f"{peer_device.device_id} 不知道 {dest_mac} 在哪个端口")
                    self.reason, self.ttl_left = "交换机无法确定出端口", 0
                    return None
                port = ports[0]
                self._emit("SWITCH_FLOOD", packet_id, reason="MAC 表未命中，向其余端口洪泛",
                           detail=f"{peer_device.device_id} 未知 {dest_mac}，从 {port.name} 送出",
                           egress=port.interface_id)
            switch_id = peer_device.device_id
            self._device_id = switch_id
            self._emit("SWITCH_FORWARD", packet_id, reason="交换机按目的 MAC 转发，不改 TTL",
                       before={"ttl": self._ttl}, after={"ttl": self._ttl},
                       detail=f"{switch_id} 从 {ingress} 收到，从 {port.name} 送出",
                       ingress=ingress, egress=port.interface_id)
            peer_device, peer_interface, _ = self.topology.peer(switch_id, port.interface_id)
            self._append(peer_device.device_id)
            ingress = peer_interface.interface_id
        if peer_device.device_id in self.path[:-1]:
            self._emit("LOOP_DETECTED", packet_id, reason="报文再次进入同一设备",
                       detail=f"再次进入 {peer_device.device_id}，判定为环路")
            self.reason, self.ttl_left = "检测到环路", 0
            return None
        return peer_device, ingress

    def _split(self, device: Device, egress: Interface, dst: str, dest_mac: str,
               packet_id: str, ttl: int, size: int, header: int, df: bool, depth: int) -> bool:
        if df:
            if depth == 0:
                self.reason, self.ttl_left = "源端禁止分片，本地发送失败", ttl
                self._emit("FRAGMENT_BLOCKED", packet_id, reason=self.reason,
                           local_failure=True, mtu=egress.mtu, total_length=size)
                return False
            self._emit("FRAGMENT_BLOCKED", packet_id, icmp={"type": 3, "code": 4},
                       reason="需要分片但 DF=1",
                       detail=f"报文 {size} B 超过出接口 MTU {egress.mtu}，DF=1 时丢弃并回 ICMP 3/4",
                       mtu=egress.mtu, total_length=size)
            self.reason, self.ttl_left = "需要分片但禁止分片", ttl
            return False
        if self.protocol is None:
            self._emit("FRAGMENT_REQUIRED", packet_id, reason="等待协议模块处理分片",
                       detail=f"报文 {size} B 超过出接口 MTU {egress.mtu}，需由协议模块分片",
                       mtu=egress.mtu, total_length=size)
            self.reason, self.ttl_left = "需要分片（未接入协议模块）", ttl
            return False

        if self._datagram:
            outcome = self._datagram.split(packet_id, egress.mtu)
        else:
            outcome = self.protocol.fragment(payload_length=size - header, header_length=header,
                                             mtu=egress.mtu, df=df, packet_id=packet_id)
        if outcome.get("blocked"):
            self._emit("FRAGMENT_BLOCKED", packet_id, icmp=outcome.get("icmp", {"type": 3, "code": 4}),
                       reason="协议模块判定不可分片", detail="按协议模块结果丢弃",
                       mtu=egress.mtu, total_length=size)
            self.reason, self.ttl_left = "需要分片但禁止分片", ttl
            return False

        fragments = outcome.get("fragments", [])
        self._emit("FRAGMENT_SPLIT", packet_id, before={"total_length": size},
                   after={"count": len(fragments), "mtu": egress.mtu},
                   reason="按出口 MTU 分片",
                   detail=f"在 {device.device_id} 的 {egress.interface_id} 分为 {len(fragments)} 片",
                   fragments=fragments)

        all_ok = True
        base_path = list(self.path)
        for fragment in fragments:
            sub_id = str(fragment["packet_id"])
            sub_size = int(fragment["total_length"])
            self.path = list(base_path)
            self._ttl = ttl
            self._device_id = device.device_id
            self._emit("FORWARD", sub_id, before={"ttl": ttl}, after={"ttl": ttl},
                       reason="按出接口转发子片",
                       detail=(f"偏移 {fragment['offset']} 的子片从 {egress.interface_id} 发出，"
                               f"总长 {sub_size} B"),
                       egress=egress.interface_id, next_hop=dst, mtu=egress.mtu,
                       total_length=sub_size, offset=fragment["offset"], mf=fragment["mf"])
            hop = self._l2_hop(device, egress, dest_mac, sub_id)
            if hop is None:
                all_ok = False
                continue
            all_ok = self._walk(hop[0], dst, sub_id, ttl, sub_size, header, df, depth + 1, hop[1]) and all_ok
        return all_ok

    def _append(self, device_id: str) -> None:
        if not self.path or self.path[-1] != device_id:
            self.path.append(device_id)

    def _next_packet_id(self) -> str:
        self._packet_index += 1
        return f"P{self._packet_index}"

    def _emit(self, kind: str, packet_id: str, **fields) -> dict:
        if self._datagram and fields.get("icmp"):
            error = fields["icmp"]
            report = self.route_error(self._device_id, self._incoming, error["type"],
                                      error["code"], mtu=fields.get("mtu"))
            fields["icmp_return"] = report
            if report["status"] == "suppressed":
                fields.pop("icmp")
                fields["detail"] = "原包丢弃，按 ICMP 差错规则抑制回应"
        self._clock += 1
        event = {
            "seq": len(self.events) + 1,
            "time_ms": self._clock,
            "type": kind,
            "device_id": self._device_id,
            "packet_id": packet_id,
        }
        event.update({key: value for key, value in fields.items() if value is not None})
        event.setdefault("route_id", None)
        event.setdefault("before", {})
        event.setdefault("after", {})
        self.events.append(event)
        self.snapshots.append({
            "seq": event["seq"],
            "device_id": self._device_id,
            "packet_id": packet_id,
            "ttl": self._ttl,
            "path": list(self.path),
            "type": kind,
        })
        return event

    def _timeout_error(self, first):
        self._incoming = first
        self._emit("REASSEMBLY_TIMEOUT", self._datagram.root,
                   icmp={"type": 11, "code": 1}, reason="目的端重组超时")

    def route_error(self, device_id, original, kind, code, *, mtu=None):
        """单独查回程。内层调度器不注入协议，避免对差错再次生成差错。"""
        device = self.topology.device(device_id)
        original_header, _ = decode_ipv4(original)
        dst = original_header["src_ip"]
        decision = lookup(device, dst)
        interface = decision.egress or device.l3_interfaces()[0]
        src = str(interface.address)
        raw = build_icmp_error(original, src, kind, code, mtu=mtu)
        if raw is None:
            return {"status": "suppressed", "returned": False, "path": []}
        header, message = decode_ipv4(raw)
        reverse = Scheduler(self.topology, hop_limit=self.hop_limit)
        result = reverse.run(dict(src=src, dst=dst, ttl=header["ttl"], payload_length=len(message)))
        report = dict(status="delivered" if result["ok"] else "unreachable",
                      returned=result["ok"], path=result["path"], reason=result["reason"],
                      ttl_left=result["ttl_left"], packet_base64=b64encode(raw).decode("ascii"),
                      route_ids=[e["route_id"] for e in result["events"] if e["type"] == "ROUTE_SELECT"])
        if result["ok"]:
            received = encode_ipv4(dict(header, ttl=result["ttl_left"]), message)
            report["received_base64"] = b64encode(received).decode("ascii")
        return report
