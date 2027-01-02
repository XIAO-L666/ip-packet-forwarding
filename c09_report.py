"""从六节点案例复算 C09。只生成仿真报告，不读写实抓证据。"""

from pathlib import Path

from engine.ipv4 import Ipv4Fragmenter, decode_ipv4, fragment_packet
from simulation import load_case, simulate

ROOT = Path(__file__).resolve().parent
CASES = ROOT / "cases"


def check(condition, message):
    if not condition:
        raise ValueError(message)


def run_case(mtu, df, second=None):
    _, _, case = load_case(CASES / "two_router_six_nodes.json")
    case["initial_params"].update(df=df, payload_length=4000, ttl=64)
    for device in case["topology"]["devices"]:
        for port in device["interfaces"]:
            port["mtu"] = second if second and port["interface_id"] == "if-r1-2" else mtu
    return simulate(case, protocol=Ipv4Fragmenter())


def report():
    rows = [
        "# C09　IPv4 分片与逐跳转发仿真记录",
        "",
        "**证据范围**　以下数据来自本地仿真。独立的 Linux 内核实抓结果见 [C09 实测报告](C09-实测报告.md)。",
        "",
        "从项目根目录执行 `python -B c09_report.py` 可重新生成本文件。"
        "基于 cases/two_router_six_nodes.json，每组统一设置链路 MTU，避免中途再次分片影响 T03 计数。",
        "",
        "## T03　4000 B 载荷，20 B 首部，初始 TTL 64",
        "",
        "| MTU (B) | DF | 设计预期 | 仿真结果 | PC2 收到的 TTL | 交付次数 |",
        "|---:|---:|---|---|---:|---:|",
    ]
    for mtu, count in [(576, 8), (1500, 3), (9000, 1)]:
        for df in (False, True):
            result = run_case(mtu, df)
            events = result["events"]
            sent = [e for e in events if e["type"] == "FORWARD" and e["device_id"] == "pc1"]
            delivered = [e for e in events if e["type"] == "DELIVER"]
            blocked = df and mtu < 4020
            expected = "本地失败" if blocked else f"{count} 个数据报"
            check(len(sent) == (0 if blocked else count), f"源端数量异常 {mtu=} {df=}")
            if blocked:
                last = events[-1]
                check(not result["ok"] and last.get("local_failure") and last["device_id"] == "pc1"
                      and "icmp" not in last and not delivered, "DF 源端阻断异常")
                observed, ttl = "本地失败，未发包", "—"
            else:
                check(result["ok"] and len(delivered) == 1 and delivered[0]["device_id"] == "pc2"
                      and result["ttl_left"] == 62, "PC2 交付异常")
                observed, ttl = f"{len(sent)} 个数据报", result["ttl_left"]
            rows.append(f"| {mtu} | {int(df)} | {expected} | {observed} | {ttl} | {len(delivered)} |")

    rows += ["", "## 逐跳对照　MTU 1500 B，DF 为 0", "",
             "PC1 → S1 → R1 → R2 → S2 → PC2。偏移单位是 8 B。序号来自仿真事件，不是抓包帧号。",
             "", "| 片 ID | IP 总长 (B) | 偏移 | MF | PC1 / R1 / R2 TTL | 首部校验和（十六进制） | 发送及两次递减事件序号 |",
             "|---|---:|---:|---:|---|---|---|"]
    baseline = run_case(1500, False)
    events = baseline["events"]
    parts = fragment_packet((CASES / "ipv4/large.bin").read_bytes(), 1500)
    sent = [e for e in events if e["type"] == "FORWARD" and e["device_id"] == "pc1"]
    check(len(parts) == len(sent) == 3, "基线分片数量异常")
    for raw, e in zip(parts, sent):
        h, _ = decode_ipv4(raw)
        changes = [x for x in events if x["packet_id"] == e["packet_id"] and x["type"] == "TTL_DECREMENT"]
        check([x["device_id"] for x in changes] == ["r1", "r2"], "递减节点异常")
        a, b = changes
        check((e["total_length"], e["offset"], e["mf"]) ==
              (len(raw), h["fragment_offset"], h["mf"]), "样例与调度器分片不符")
        check(a["before"]["checksum"] == h["checksum"] and a["after"] == b["before"], "首部变化不连续")
        states = [a["before"], a["after"], b["after"]]
        check([s["ttl"] for s in states] == [64, 63, 62], "TTL 异常")
        sums = " / ".join(format(s["checksum"], "04X") for s in states)
        rows.append(f"| {e['packet_id']} | {len(raw)} | {e['offset']} | {int(e['mf'])} | 64 / 63 / 62 "
                    f"| {sums} | {e['seq']} / {a['seq']} / {b['seq']} |")

    second = run_case(1500, False, 576)
    splits = [x["after"]["count"] for x in second["events"]
              if x["device_id"] == "r1" and x["type"] == "FRAGMENT_SPLIT"]
    check(second["ok"] and splits == [3, 3, 2] and second["ttl_left"] == 62
          and sum(e["type"] == "DELIVER" for e in second["events"]) == 1, "二次分片异常")
    rows += ["", "## T04　将 R1 的 if-r1-2 出口改为 576 B", "",
             "R1 对三片分别切出 3、3、2 个子片。PC2 重组并核对 4000 B 载荷，只交付一次，TTL 为 62。",
             "", "实抓对照与尚未验证内容见 [C09 抓包交接表](C09-抓包交接.md)。"]
    return "\n".join(rows) + "\n"


if __name__ == "__main__":
    out = ROOT / "docs" / "C09-仿真记录.md"
    out.write_text(report(), encoding="utf-8")
    print(out)
