"""把调度器事件投影成 A 岗界面可直接渲染的三种结构。

A 的时间线只认 seq / short / node / tone / title / detail / before / after / evidence
九个字符串字段，路由候选表与分片卡另有固定键；本模块负责翻译，界面不重算协议。
"""

from __future__ import annotations

from typing import Dict, Iterable, List, Optional

SHORT = {
    "START": "封装",
    "FRAGMENT_SPLIT": "分片",
    "SWITCH_FORWARD": "转发",
    "SWITCH_FLOOD": "洪泛",
    "TTL_DECREMENT": "TTL",
    "ROUTE_LOOKUP": "查表",
    "ROUTE_SELECT": "选路",
    "FORWARD": "转发",
    "NAT_TRANSLATE": "NAT",
    "NAPT_TRANSLATE": "NAPT",
    "NAPT_EXHAUSTED": "端口耗尽",
    "NAPT_MISS": "无端口映射",
    "REPLY_SKIPPED": "跳过回包",
    "FRAGMENT_RECEIVED": "收到分片",
    "REASSEMBLED": "重组",
    "DELIVER": "交付",
    "TTL_EXPIRED": "TTL 超时",
    "UNREACHABLE": "不可达",
    "FRAGMENT_REQUIRED": "待分片",
    "FRAGMENT_BLOCKED": "分片受阻",
    "REASSEMBLY_TIMEOUT": "重组超时",
    "NAT_MISS": "NAT 未命中",
}

TONE = {
    "START": "#2563EB",
    "FRAGMENT_SPLIT": "#0D9488",
    "SWITCH_FORWARD": "#D97706",
    "SWITCH_FLOOD": "#D97706",
    "TTL_DECREMENT": "#2563EB",
    "ROUTE_LOOKUP": "#0EA5A4",
    "ROUTE_SELECT": "#0EA5A4",
    "FORWARD": "#2563EB",
    "NAT_TRANSLATE": "#DB2777",
    "NAPT_TRANSLATE": "#DB2777",
    "NAPT_EXHAUSTED": "#DC2626",
    "REPLY_SKIPPED": "#64748B",
    "NAPT_MISS": "#DC2626",
    "FRAGMENT_RECEIVED": "#7C3AED",
    "REASSEMBLED": "#7C3AED",
    "DELIVER": "#7C3AED",
    "TTL_EXPIRED": "#DC2626",
    "UNREACHABLE": "#DC2626",
    "FRAGMENT_REQUIRED": "#DC2626",
    "FRAGMENT_BLOCKED": "#DC2626",
    "REASSEMBLY_TIMEOUT": "#DC2626",
    "NAT_MISS": "#DC2626",
}

EVIDENCE = {
    "START": "源主机封装 IPv4 首部后发出，初始 TTL 由任务参数给定。",
    "FRAGMENT_SPLIT": "除末片外每片载荷为 8 B 的倍数，片偏移以 8 B 为单位，MF 标记后续是否还有分片。",
    "SWITCH_FORWARD": "二层交换机按目的 MAC 选端口，不改写 IP 首部，也不递减 TTL。",
    "TTL_DECREMENT": "只有路由器递减 TTL；递减后同步重算首部校验和。",
    "ROUTE_LOOKUP": "逐条比较：掩码按位与 → 前缀最长 → 管理距离 → 度量。",
    "ROUTE_SELECT": "胜出条目是前缀最长且管理距离、度量最优的一条。",
    "FORWARD": "下一跳由路由表决定，出接口 MTU 决定是否需要分片。",
    "NAT_TRANSLATE": "静态映射按方向改写源或目的地址，回程按同一映射反查。",
    "NAPT_TRANSLATE": "出向改写源地址和端口，回程按协议和外部端口还原目的地址和端口。",
    "FRAGMENT_RECEIVED": "中间路由器不重组，只有目的主机缓存分片。",
    "REASSEMBLED": "按标识、偏移与 MF 还原完整载荷，并与源端输入逐字节比对。",
    "DELIVER": "目的地址命中本机接口，报文交回上层。",
    "TTL_EXPIRED": "进入路由器时 TTL 已不大于 1，丢弃并回 ICMP 11/0。",
    "UNREACHABLE": "路由表无匹配条目，丢弃并回 ICMP 3/0（源端本地失败不回 ICMP）。",
    "FRAGMENT_REQUIRED": "报文超过出接口 MTU，需交给协议模块分片。",
    "FRAGMENT_BLOCKED": "DF=1 时超过 MTU 不可分片；源端记为本地发送失败。",
    "REASSEMBLY_TIMEOUT": "分片未在超时前收齐，放弃重组。",
}

VERDICT = {
    "winner": "最长匹配 · 胜出",
    "shorter_prefix": "被更长前缀覆盖",
    "higher_admin_distance": "管理距离更大",
    "higher_metric": "度量更大",
    "masked_out": "掩码不匹配",
    "invalid": "条目无效",
}

CARD_COLORS = [
    ("#EFF6FF", "#93C5FD", "#2563EB"),
    ("#ECFDF5", "#6EE7B7", "#059669"),
    ("#FFF7ED", "#FDBA74", "#D97706"),
]

DEFAULT_SKIP = ("ARP_RESOLVE", "FRAGMENT_RECEIVED", "REASSEMBLY_TIMEOUT")


def _ttl(value) -> str:
    return f"TTL {value}" if value is not None else "TTL -"


def _pair(event: dict) -> tuple:
    kind, before, after = event["type"], event.get("before") or {}, event.get("after") or {}
    if kind == "START":
        return "封装前", f"IP 数据报 {after.get('total_length', '-')} B · TTL {after.get('ttl', '-')}"
    if kind == "FRAGMENT_SPLIT":
        parts = " + ".join(f"{item['total_length']} B" for item in event.get("fragments", []))
        return f"IP 数据报 {before.get('total_length', '-')} B", parts or "-"
    if kind in ("SWITCH_FORWARD", "SWITCH_FLOOD"):
        return (f"入 {event.get('ingress', '-')} · {_ttl(after.get('ttl'))}",
                f"出 {event.get('egress', '-')} · {_ttl(after.get('ttl'))}")
    if kind == "TTL_DECREMENT":
        return _ttl(before.get("ttl")), _ttl(after.get("ttl"))
    if kind == "ROUTE_LOOKUP":
        return f"目的 {before.get('dst', '-')}", f"候选 {after.get('candidates', 0)} 条"
    if kind == "ROUTE_SELECT":
        return "未选定", f"下一跳 {after.get('next_hop') or '直连'} · {after.get('out_interface_id', '-')}"
    if kind == "FORWARD":
        return _ttl(before.get("ttl")), f"出 {event.get('egress', '-')} · MTU {event.get('mtu', '-')}"
    if kind == "FRAGMENT_RECEIVED":
        return "分片到达", f"缓存 {after.get('total_length', '-')} B"
    if kind == "REASSEMBLED":
        return "分片收齐", f"恢复 {after.get('total_length', '-')} B"
    if kind == "DELIVER":
        if "dst_port" in after:
            return _ttl(before.get("ttl")), f"{after['dst_ip']}:{after['dst_port']}"
        return _ttl(before.get("ttl")), "交付本机"
    if kind == "NAT_TRANSLATE":
        field = "src_ip" if event.get("direction", "outbound") == "outbound" else "dst_ip"
        return str(before.get(field, "-")), str(after.get(field, "-"))
    if kind.startswith("NAPT_"):
        side = "src" if event["direction"] == "outbound" else "dst"
        def endpoint(fields):
            return f"{fields[side + '_ip']}:{fields[side + '_port']}" if fields else "未转发"
        return endpoint(before), endpoint(after)
    return "-", "-"


def _detail(event: dict) -> str:
    parts = [event.get("reason") or ""]
    if event["type"] == "FORWARD" and event.get("total_length"):
        parts.append(f"本跳报文 {event['total_length']} B")
    if event["type"] == "FRAGMENT_SPLIT":
        parts.append(f"分片数 {event.get('after', {}).get('count', 0)}")
    return "；".join(item for item in parts if item)


def _row(event: dict, seq: int, header_length: int) -> dict:
    kind = event["type"]
    before, after = _pair(event)
    if kind == "REASSEMBLED":
        total = int((event.get("after") or {}).get("total_length") or 0)
        after = f"恢复 {max(total - header_length, 0)} B 载荷"
    return {
        "seq": seq,
        "packet_id": event.get("packet_id"),
        "short": f"{event['device_id']} {SHORT.get(kind, kind)}",
        "node": event["device_id"],
        "tone": TONE.get(kind, "#64748B"),
        "title": event.get("detail") or kind,
        "detail": _detail(event),
        "before": before,
        "after": after,
        "evidence": EVIDENCE.get(kind, ""),
        "type": kind,
    }


def _merge_lookup(lookup: dict, select: dict, seq: int) -> dict:
    """查表与选路合成一步：候选数目来自查表，结论来自选路。"""
    row = _row(select, seq, 20)
    row["short"] = f"{select['device_id']} 查表选路"
    row["type"] = "ROUTE_SELECT"
    row["title"] = select.get("detail") or "最长前缀匹配"
    row["detail"] = (f"候选 {len(lookup.get('candidates', []))} 条；"
                     + (lookup.get("reason") or ""))
    row["before"] = f"目的 {(lookup.get('before') or {}).get('dst', '-')}"
    row["after"] = f"下一跳 {(select.get('after') or {}).get('next_hop') or '直连'}"
    row["evidence"] = EVIDENCE["ROUTE_LOOKUP"]
    return row


def timeline(events: Iterable[dict], *, mode: str = "coarse",
             skip=DEFAULT_SKIP, header_length: int = 20) -> List[dict]:
    """事件序列 → A 的时间线列表。

    coarse：查表与选路合并，分片的多个子片只讲一遍路径并标注片数，适合课堂投屏；
    fine：逐事件原样输出，适合排障。
    """
    stream = [item for item in events if item["type"] not in skip]
    if not stream:
        return []
    root = stream[0]["packet_id"]
    order: List[str] = []
    for item in stream:
        if item["packet_id"] not in order:
            order.append(item["packet_id"])
    sub_count = len(order) - 1
    split = any(item["type"] == "FRAGMENT_SPLIT" for item in stream)
    guard = order[1] if (mode == "coarse" and split and sub_count >= 1) else None

    rows: List[dict] = []
    index = 0
    while index < len(stream):
        event = stream[index]
        kind = event["type"]

        if guard and event["packet_id"] not in (root, guard):
            index += 1
            continue

        if (mode == "coarse" and kind == "ROUTE_LOOKUP"
                and index + 1 < len(stream) and stream[index + 1]["type"] == "ROUTE_SELECT"):
            rows.append(_merge_lookup(event, stream[index + 1], len(rows) + 1))
            index += 2
        else:
            rows.append(_row(event, len(rows) + 1, header_length))
            index += 1

        if guard and event["packet_id"] == guard and sub_count > 1:
            rows[-1]["short"] += "（每片）"
            rows[-1]["evidence"] += f"本行代表全部 {sub_count} 个分片的同一动作。"

    for position, row in enumerate(rows, 1):
        row["seq"] = position
    return rows


def route_candidates(events: Iterable[dict], device_id: Optional[str] = None) -> dict:
    """取某台路由器的一条查表事件，转成 A 的候选表结构。"""
    for event in events:
        if event["type"] != "ROUTE_LOOKUP":
            continue
        if device_id and event["device_id"] != device_id:
            continue
        rows = []
        for item in event.get("candidates", []):
            matched = bool(item.get("matched"))
            rows.append({
                "network": item.get("prefix", "-"),
                "mask": "✓" if matched else "×",
                "bits": str(item.get("prefix_length")) if matched else "—",
                "verdict": VERDICT.get(item.get("status"), item.get("status", "-")),
                "next": item.get("next_hop") or "直连",
                "winner": item.get("status") == "winner",
            })
        return {"device": event["device_id"], "dst": (event.get("before") or {}).get("dst", "-"),
                "candidates": rows}
    return {"device": device_id or "-", "dst": "-", "candidates": []}


def fragment_cards(events: Iterable[dict], header_length: int = 20) -> List[dict]:
    """取首条分片事件，转成 A 的分片卡结构。"""
    for event in events:
        if event["type"] != "FRAGMENT_SPLIT":
            continue
        cards = []
        for index, item in enumerate(event.get("fragments", [])):
            tint, border, accent = CARD_COLORS[index % len(CARD_COLORS)]
            total = int(item["total_length"])
            payload = total - header_length
            cards.append({
                "key": f"frag{index + 1}",
                "title": f"第 {index + 1} 片",
                "total": f"{total} B",
                "header": f"{header_length} B",
                "payload": f"{payload} B",
                "offset": str(item["offset"]),
                "mf": "1" if item.get("mf") else "0",
                "tint": tint,
                "border": border,
                "accent": accent,
                "note": (f"偏移 {item['offset']} × 8 = {int(item['offset']) * 8} B；"
                         + ("后面还有分片。" if item.get("mf") else "最后一片，MF=0。")),
            })
        return cards
    return []


def feed(result: Dict, *, mode: str = "coarse") -> Dict:
    """一次推演的完整界面数据。"""
    events = result.get("events") or []
    return {
        **({"packets": result["packets"]} if "packets" in result else {}),
        "ok": bool(result.get("ok")),
        "reason": result.get("reason"),
        "path": result.get("path") or [],
        "ttl_left": result.get("ttl_left"),
        "timeline": timeline(events, mode=mode),
        "candidates": route_candidates(events),
        "fragments": fragment_cards(events),
    }
