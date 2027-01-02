"""C11 双主机同源端口实验：独立转换及七节点调度。"""

from pathlib import Path


from adapters.desktop_feed import timeline
from engine.ipv4 import NAPT, decode_ipv4
from engine.ipv4.napt import transport_packet as packet
from simulation import build_session, load_case

HOSTS = ("192.168.1.10", "192.168.1.11")
OUTSIDE = "203.0.113.5"
SERVER = "198.51.100.20"


def demo(proto=6):
    table = NAPT(OUTSIDE, 62001, 62002)
    events = []
    replies = []

    def step(raw, direction):
        result, event = table.translate(raw, direction)
        seq = len(events) + 1
        events.append(dict(event, seq=seq, time_ms=seq, device_id="r1",
                           packet_id=f"P{seq}", route_id=None, detail=event["reason"]))
        if result is None:
            raise RuntimeError(event["reason"])
        return decode_ipv4(result)

    for host in HOSTS:
        h, segment = step(packet(host, SERVER, 52341, 443, proto), "outbound")
        replies.append((host, packet(SERVER, h["src_ip"], 443,
                                     int.from_bytes(segment[:2], "big"), proto)))
    for host, reply in reversed(replies):
        h, segment = step(reply, "inbound")
        if (h["dst_ip"], int.from_bytes(segment[2:4], "big")) != (host, 52341):
            raise RuntimeError("回包目的主机或端口错误")
    return dict(events=events, timeline=timeline(events))


def scheduled_demo(proto=6):
    path = Path(__file__).resolve().parent / "cases" / "napt_exchange.json"
    _, _, case = load_case(path)
    for step in case["initial_params"]["exchange"]:
        if "reply_to" not in step:
            step["protocol"] = proto
    return build_session(case).result()


if __name__ == "__main__":
    for name, trace in (("TCP", demo(6)), ("UDP", demo(17))):
        print(name)
        for row in trace["timeline"]:
            print(row["seq"], row["title"], row["before"], "→", row["after"])
    for proto in (6, 17):
        result = scheduled_demo(proto)
        print("七节点联调", "TCP" if proto == 6 else "UDP", result["reason"])
        for item in result["packets"]:
            dest = item["delivered"]
            print(item["packet_id"], " → ".join(item["path"]), item["reason"],
                  f"{dest['dst_ip']}:{dest['dst_port']} TTL={dest['ttl']}" if dest else "")
