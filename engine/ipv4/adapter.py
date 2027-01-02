"""兼容 B 的长度计算接口，并为每次仿真创建独立的二进制报文状态。"""

from .codec import decode_ipv4, encode_ipv4
from .fragmentation import FragmentationNeeded, fragment_packet, plan_fragments
from .reassembly import Reassembler


class Ipv4Fragmenter:
    def fragment(self, payload_length, header_length, mtu, df, packet_id):
        try:
            parts = plan_fragments(payload_length, mtu, df, header_length=header_length)
        except FragmentationNeeded:
            return {"blocked": True, "icmp": {"type": 3, "code": 4}}
        return {"blocked": False, "fragments": [
            dict(packet_id=f"{packet_id}-{i}", total_length=p["total_length"],
                 offset=p["fragment_offset"], mf=p["mf"])
            for i, p in enumerate(parts, 1)
        ]}

    def new_run(self, task, packet_id):
        return _DatagramRun(task, packet_id)


class _DatagramRun:
    def __init__(self, task, packet_id):
        length = task.get("payload_length", 60)
        if not 0 <= length <= 65515 or task.get("header_length", 20) != 20:
            raise ValueError("仅支持 20 B 首部和 0 到 65515 B 载荷")
        self.root = packet_id
        self.receiver = Reassembler()
        if "wire" in task:
            raw = task["wire"]
            h, self.payload = decode_ipv4(raw)
            if (h["src_ip"], h["dst_ip"], h["ttl"], h["df"], len(self.payload)) != (
                task["src"], task["dst"], task["ttl"], task["df"], length
            ):
                raise ValueError("数据报与调度参数不一致")
            self.packets = {packet_id: raw}
            return
        self.payload = bytes(i % 256 for i in range(length))
        header = dict(version=4, ihl=5, dscp=0, ecn=0, identification=2,
                      df=task.get("df", False), mf=False, fragment_offset=0,
                      ttl=task.get("ttl", 64), protocol=253,
                      src_ip=task["src"], dst_ip=task["dst"])
        self.packets = {packet_id: encode_ipv4(header, self.payload)}

    def set_ttl(self, packet_id, ttl):
        # B 已完成递减，此处只同步绝对值与校验和。
        h, payload = decode_ipv4(self.packets[packet_id])
        raw = encode_ipv4(dict(h, ttl=ttl), payload)
        self.packets[packet_id] = raw
        return h["checksum"], int.from_bytes(raw[10:12], "big")

    def split(self, packet_id, mtu):
        children = fragment_packet(self.packets.pop(packet_id), mtu)
        parts = []
        for i, raw in enumerate(children, 1):
            child_id = f"{packet_id}-{i}"
            self.packets[child_id] = raw
            h, _ = decode_ipv4(raw)
            parts.append(dict(packet_id=child_id, parent_id=packet_id,
                              total_length=len(raw), offset=h["fragment_offset"], mf=h["mf"]))
        return {"blocked": False, "fragments": parts}

    def receive(self, packet_id, now_ms):
        packet = self.receiver.push(self.packets.pop(packet_id), now_ms)
        if packet is None:
            return None
        h, payload = decode_ipv4(packet)
        if payload != self.payload:
            raise ValueError("重组载荷与源端输入不一致")
        return h
