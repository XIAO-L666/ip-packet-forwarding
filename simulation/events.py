"""事件类型字典：A 按此表取标题与配色。"""

from __future__ import annotations

EVENTS = {
    "START": "发出报文",
    "NAT_TRANSLATE": "静态地址转换",
    "NAT_MISS": "未命中静态映射",
    "NAPT_TRANSLATE": "地址与端口转换",
    "NAPT_MISS": "无端口映射",
    "NAPT_EXHAUSTED": "端口耗尽",
    "REPLY_SKIPPED": "未收到请求，跳过回包",
    "ROUTE_LOOKUP": "逐条查表",
    "ROUTE_SELECT": "选中路由",
    "ARP_RESOLVE": "解析 MAC",
    "TTL_DECREMENT": "TTL 递减",
    "TTL_EXPIRED": "TTL 超时",
    "FORWARD": "转发",
    "SWITCH_FORWARD": "交换机转发",
    "SWITCH_FLOOD": "洪泛",
    "SWITCH_FLOOD_DROP": "洪泛失败",
    "DELIVER": "交付",
    "UNREACHABLE": "不可达",
    "ARP_UNRESOLVED": "ARP 未解析",
    "AMBIGUOUS_NEXT_HOP": "下一跳歧义",
    "LOOP_DETECTED": "环路",
    "HOP_LIMIT": "超过跳数",
    "FRAGMENT_REQUIRED": "待分片",
    "FRAGMENT_SPLIT": "已分片",
    "FRAGMENT_RECEIVED": "目的端收到分片",
    "REASSEMBLED": "重组完成",
    "REASSEMBLY_TIMEOUT": "重组超时",
    "FRAGMENT_BLOCKED": "禁止分片",
}

DROP_EVENTS = ("NAPT_MISS", "NAPT_EXHAUSTED", "UNREACHABLE", "TTL_EXPIRED", "REASSEMBLY_TIMEOUT", "ARP_UNRESOLVED", "AMBIGUOUS_NEXT_HOP",
               "LOOP_DETECTED", "HOP_LIMIT", "FRAGMENT_BLOCKED", "SWITCH_FLOOD_DROP")


def title(kind: str) -> str:
    return EVENTS.get(kind, kind)
