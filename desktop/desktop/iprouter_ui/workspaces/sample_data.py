"""Fixed UI fixtures for the offline A05–A07 style pages.

Nothing here is computed at runtime.  Values are static teaching examples,
kept separate from backend sessions and marked as samples everywhere they are
shown.  The ten timeline events describe one dual-router forwarding story.
"""

from __future__ import annotations

OFFLINE_LABEL = "离线样式样例 · 非引擎输出"

PATH_NODES = ("PC1", "S1", "R1", "R2", "S2", "PC2")

SOURCE = {
    "source": "PC1",
    "destination": "PC2",
    "destination_ip": "192.168.3.2",
    "payload_bytes": 4000,
    "ip_header_bytes": 20,
    "ttl": 64,
    "df": False,
    "mtu": 1500,
}

# ------------------------------------------------------------------ A05 ---------
# Each segment is (key, text, background, foreground, weight).
ENCAP_LAYERS = [
    {
        "key": "application",
        "layer": "应用层",
        "caption": "产生数据",
        "segments": [
            ("payload", "应用数据 4000 B", "#E0EAFF", "#23408F"),
        ],
    },
    {
        "key": "transport",
        "layer": "传输层",
        "caption": "添加传输层首部",
        "segments": [
            ("transport_header", "传输层首部", "#2563EB", "#FFFFFF"),
            ("payload", "应用数据 4000 B", "#E0EAFF", "#23408F"),
        ],
    },
    {
        "key": "network",
        "layer": "网络层",
        "caption": "添加 IPv4 首部",
        "segments": [
            ("ip_header", "IP 首部 20 B", "#0D9488", "#FFFFFF"),
            ("transport_header", "传输层首部", "#2563EB", "#FFFFFF"),
            ("payload", "应用数据 4000 B", "#E0EAFF", "#23408F"),
        ],
    },
    {
        "key": "link",
        "layer": "链路层",
        "caption": "封装为以太网帧",
        "segments": [
            ("frame_header", "帧首部 14 B", "#D97706", "#FFFFFF"),
            ("ip_header", "IP 首部 20 B", "#0D9488", "#FFFFFF"),
            ("transport_header", "传输层首部", "#2563EB", "#FFFFFF"),
            ("payload", "数据载荷", "#DCE5F0", "#31465B"),
            ("fcs", "FCS 4 B", "#DC2626", "#FFFFFF"),
        ],
    },
]

# Static field dictionary shown in the right-hand inspect card.
FIELD_INFO = {
    "payload": {
        "title": "应用数据",
        "meta": "样例长度 4000 B",
        "accent": "#2563EB",
        "tint": "#EAF1FF",
        "text": "由应用层产生的数据，是逐层封装时始终被保留的核心载荷；分片时也只拆分数据部分，传输层首部位于首片所在的 IP 载荷中。",
        "facts": [("角色", "待交付的数据"), ("变化", "封装时不变")],
    },
    "transport_header": {
        "title": "传输层首部",
        "meta": "UDP / TCP · 位于 IP 载荷内",
        "accent": "#2563EB",
        "tint": "#EAF1FF",
        "text": "用于标识源和目的端口及传输层控制信息。界面只展示它在报文内部的相对位置；端口语义与首部长度口径以 C 岗字段字典为准。",
        "facts": [("位置", "紧随 IP 首部"), ("典型字段", "端口 / 标志位")],
    },
    "ip_header": {
        "title": "IPv4 首部",
        "meta": "样例 20 B · TTL 64 · DF=0",
        "accent": "#0D9488",
        "tint": "#E8F8F5",
        "text": "包含源/目的地址、TTL、协议、分片标识、标志位、片偏移和首部校验和等字段。分片时每片都会带上完整 IP 首部（首片可选携带传输层首部）。",
        "facts": [("关键字段", "TTL / DF / MF / 片偏移"), ("长度口径", "含在 MTU 内")],
    },
    "frame_header": {
        "title": "链路层帧首部",
        "meta": "样例 14 B · 随链路层实现变化",
        "accent": "#D97706",
        "tint": "#FFF4E5",
        "text": "用于在直连链路上定位接收方。每经过一台路由器，旧帧首部被剥离，再按出接口绑定新的链路层首部；IP 数据报本身继续转发。",
        "facts": [("作用范围", "仅当前直连链路"), ("每跳", "重新封装")],
    },
    "fcs": {
        "title": "帧校验序列 FCS",
        "glyph": "FCS",
        "meta": "样例 4 B · 链路层校验",
        "accent": "#DC2626",
        "tint": "#FEECEC",
        "text": "只校验当前链路的一帧是否受损，不负责 IP 首部校验，也不保证端到端可靠交付。本界面仅作位置样式，不计算或改写校验值。",
        "facts": [("作用", "检错并丢弃"), ("重算时点", "逐链路重新封装")],
    },
}

ENCAP_STEPS = [
    "应用层数据准备就绪。",
    "传输层添加首部，数据单元向下交付。",
    "网络层添加 IPv4 首部，TTL=64、DF=0。",
    "链路层添加帧首部并计算 FCS；此帧在以太网链路上传输。",
]
DECAP_STEPS = [
    "从完整帧开始；接收端先看帧首部并核对 FCS。",
    "剥离帧首部与 FCS，取出 IP 数据报。",
    "剥离 IP 首部并检查 TTL、目的地址与分片标志。",
    "剥离传输层首部；若是分片，需先在目的主机重组，再交付应用数据。",
]

FRAGMENTS = [
    {
        "key": "frag1",
        "title": "第 1 片",
        "total": "1500 B",
        "header": "20 B",
        "payload": "1480 B",
        "offset": "0",
        "mf": "1",
        "tint": "#EFF6FF",
        "border": "#93C5FD",
        "accent": "#2563EB",
        "note": "携带 IPv4 首部与传输层首部；片偏移为 0，后面还有分片。",
    },
    {
        "key": "frag2",
        "title": "第 2 片",
        "total": "1500 B",
        "header": "20 B",
        "payload": "1480 B",
        "offset": "185",
        "mf": "1",
        "tint": "#ECFDF5",
        "border": "#6EE7B7",
        "accent": "#059669",
        "note": "185 × 8 = 1480 B；只携带 IPv4 首部，没有传输层首部。",
    },
    {
        "key": "frag3",
        "title": "第 3 片",
        "total": "1060 B",
        "header": "20 B",
        "payload": "1040 B",
        "offset": "370",
        "mf": "0",
        "tint": "#FFF7ED",
        "border": "#FDBA74",
        "accent": "#D97706",
        "note": "最后一片：MF=0；载荷1040 B可以不被8整除，总长仍含首部20 B。",
    },
]

FRAGMENT_INFO = {
    "key": "fragmentation",
    "title": "IP 分片 / 重组",
    "formula": "L=4000 B, h=20 B, MTU=1500 B → M=floor((1500−20)/8)×8=1480 B",
    "text": "除最后一片外，每片载荷长度为 8 B 的倍数，片偏移以 8 B 为计量单位。三个分片都能≤1500 B，其中首片1500 B、第二片1500 B、末片1060 B，三片载荷之和仍为4000 B。",
    "facts": [("原始数据报", "4020 B"), ("分片数", "3 片"), ("重装位置", "目的主机 PC2")],
}

# ------------------------------------------------------------------ A05 notes ---

# ------------------------------------------------------------------ A06 ---------
ROUTE_SAMPLE_NOTE = "静态样式数据 · 不读取当前工程路由表"
ROUTE_DESTINATION = "192.168.3.2"
ROUTE_CANDIDATES = [
    {
        "network": "192.168.3.0/24",
        "mask": "✓",
        "bits": "24",
        "verdict": "最长匹配 · 胜出",
        "next": "R2",
        "winner": True,
    },
    {
        "network": "192.168.0.0/16",
        "mask": "✓",
        "bits": "16",
        "verdict": "被更长前缀覆盖",
        "next": "R2",
        "winner": False,
    },
    {
        "network": "192.0.0.0/8",
        "mask": "✓",
        "bits": "8",
        "verdict": "被更长前缀覆盖",
        "next": "R1",
        "winner": False,
    },
    {
        "network": "192.168.3.128/25",
        "mask": "×",
        "bits": "—",
        "verdict": "网络位不一致 · 排除",
        "next": "—",
        "winner": False,
    },
    {
        "network": "0.0.0.0/0",
        "mask": "✓",
        "bits": "0",
        "verdict": "默认路由 · 仅兜底",
        "next": "R3",
        "winner": False,
    },
]

TIMELINE_EVENTS = [
    {
        "seq": 1, "short": "封装", "node": "PC1", "tone": "#2563EB",
        "title": "PC1 封装 IPv4 数据报",
        "detail": "应用载荷 4000 B 加上 IPv4 首部 20 B，组成 4020 B 的 IP 数据报。初始 TTL=64、DF=0。",
        "before": "应用载荷 4000 B", "after": "IP 数据报 4020 B",
        "evidence": "固定参数样例：IPv4 首部 20 B。界面仅讲清封装关系，不计算校验和。",
    },
    {
        "seq": 2, "short": "分片", "node": "PC1", "tone": "#0D9488",
        "title": "按 MTU 1500 B 分为 3 片",
        "detail": "首部 20 B 也要计入 MTU，单片最大载荷为 1480 B。三片载荷 1480 / 1480 / 1040 B，每片都带 20 B 的 IP 首部。",
        "before": "IP 数据报 4020 B", "after": "1500 + 1500 + 1060 B",
        "evidence": "分片偏移以 8 B 为单位；除末片外 MF=1，末片 MF=0。",
    },
    {
        "seq": 3, "short": "S1 转发", "node": "S1", "tone": "#D97706",
        "title": "S1 在二层转发首片",
        "detail": "入接口 Eth0/1 收到帧，按目的地址从 Eth0/2 发给 R1。二层交换机不改写 IP 首部，也不递减 TTL。",
        "before": "入 Eth0/1 · TTL 64", "after": "出 Eth0/2 · TTL 64",
        "evidence": "示例按二层交换端口转发说明；三层选路由路由器负责。",
    },
    {
        "seq": 4, "short": "R1 TTL", "node": "R1", "tone": "#2563EB",
        "title": "R1 转发前递减 TTL：64 → 63",
        "detail": "路由器收到目的地址不属于本机的数据报，先检查 TTL：大于 1，递减 1 后继续处理路由。",
        "before": "TTL 64", "after": "TTL 63",
        "evidence": "固定规则：每经过一台路由器，TTL 减 1；交换机不减 TTL。",
    },
    {
        "seq": 5, "short": "R1 查表", "node": "R1", "tone": "#0EA5A4",
        "title": "R1 命中 192.168.3.0/24",
        "detail": "目的 IP 192.168.3.2 与 192.168.3.0/24 的前 24 位匹配，比较候选后由最长前缀胜出。",
        "before": "目的 IP 192.168.3.2", "after": "下一跳 10.0.0.2",
        "evidence": "路由依据固定为示例：静态路由 192.168.3.0/24 → 下一跳 10.0.0.2。",
    },
    {
        "seq": 6, "short": "R1 转发", "node": "R1", "tone": "#2563EB",
        "title": "R1 从 G0/1 发往 R2",
        "detail": "按路由出接口重新封装链路层帧，从 G0/1 发给下一跳 R2。IP 源/目的地址保持不变，TTL 已是 63。",
        "before": "TTL 63 · 入 G0/0", "after": "出 G0/1 · 下一跳 R2",
        "evidence": "每跳重封装帧首部；IP 首部逐跳更新 TTL 等字段。",
    },
    {
        "seq": 7, "short": "R2 TTL", "node": "R2", "tone": "#2563EB",
        "title": "R2 转发前递减 TTL：63 → 62",
        "detail": "第二台路由器重复转发的固定动作：检查 TTL >1，递减 1，再查路由。到达本跳后 TTL=62。",
        "before": "TTL 63", "after": "TTL 62",
        "evidence": "TTL 仍大于 1，所以不会触发 TTL 超时 ICMP 差错。",
    },
    {
        "seq": 8, "short": "R2 直连", "node": "R2", "tone": "#0EA5A4",
        "title": "R2 命中直连网段 192.168.3.0/24",
        "detail": "目的 IP 192.168.3.2 位于 R2 的直连网段，出接口为 G0/1；无需再交给下一台路由器。",
        "before": "目的 IP 192.168.3.2", "after": "直连出接口 G0/1",
        "evidence": "目的主机在直连网段：最后一段只需在链路上定位主机。",
    },
    {
        "seq": 9, "short": "S2 转发", "node": "S2", "tone": "#D97706",
        "title": "S2 将帧转发给目的主机 PC2",
        "detail": "入接口 Eth0/1 收帧，从 Eth0/2 发给 PC2。交换机不检查 TTL，也不参与分片重组。",
        "before": "入 Eth0/1 · TTL 62", "after": "出 Eth0/2 · TTL 62",
        "evidence": "示例固定路径 PC1 → S1 → R1 → R2 → S2 → PC2。",
    },
    {
        "seq": 10, "short": "重组交付", "node": "PC2", "tone": "#7C3AED",
        "title": "PC2 重组三片并交付应用",
        "detail": "目的主机 PC2 是重组发生的正确位置。它按标识、偏移与 MF 恢复完整数据，再剥离首部交回应用层。",
        "before": "3 个 IP 分片", "after": "恢复 4000 B 载荷",
        "evidence": "TTL 到达时 62；中间路由器不重组分片，目的主机才重组。",
    },
]

# ------------------------------------------------------------------ A07 ---------
QUESTION_BANK = [
    {
        "id": "Q01",
        "topic": "IP 分片",
        "difficulty": "中等",
        "points": 10,
        "tone": "#0D9488",
        "tint": "#E8F8F5",
        "stem": "一个 IPv4 数据报的首部为 20 B、载荷为 4000 B，出接口 MTU 为 1500 B。以下哪组各片载荷长度正确？",
        "options": [
            "1500、1500、1000 B",
            "1480、1480、1040 B",
            "1472、1472、1056 B",
            "1480、1480、1040、20 B",
        ],
        "answer": 1,
        "explain": "首部 20 B 也要计入 MTU，单片最大载荷为 floor((1500−20)/8)×8 = 1480 B。前两片各 1480 B，剩余 1040 B 作为末片。",
        "tags": ["FRAGMENT", "载荷 1480 / 1480 / 1040 B"],
        "tag_tone": "#0D9488",
        "tag_tint": "#E8F8F5",
    },
    {
        "id": "Q02",
        "topic": "TTL 递减",
        "difficulty": "基础",
        "points": 10,
        "tone": "#2563EB",
        "tint": "#EAF1FF",
        "stem": "源主机以初始 TTL=64 发出报文，依次经过两层交换机 S1 和 S2、两台路由器 R1 和 R2 到达目的主机。目的主机看到的 TTL 是多少？",
        "options": ["64", "63", "62", "60"],
        "answer": 2,
        "explain": "只有路由器递减 TTL，交换机不修改 TTL。R1 后为 63，R2 后为 62；到达 PC2 时为 62。",
        "tags": ["TTL 递减", "64 → 63 → 62"],
        "tag_tone": "#2563EB",
        "tag_tint": "#EAF1FF",
    },
    {
        "id": "Q03",
        "topic": "ICMP 差错",
        "difficulty": "中等",
        "points": 10,
        "tone": "#D97706",
        "tint": "#FFF4E5",
        "stem": "IPv4 数据报的 DF=1，且长度超过出接口 MTU。设备按本标准应如何处理？",
        "options": [
            "分片后继续转发",
            "丢弃并返回 ICMP 类型 11、代码 0",
            "丢弃并返回 ICMP 类型 3、代码 4",
            "只递减 TTL，不改变报文",
        ],
        "answer": 2,
        "explain": "DF=1 表示禁止分片。报文又超过 MTU，路由器将其丢弃并向源主机返回 ICMP 类型 3（目的不可达）、代码 4（需要分片但设置了 DF 标志）。",
        "tags": ["ICMP 差错", "Type 3 / Code 4"],
        "tag_tone": "#D97706",
        "tag_tint": "#FFF4E5",
    },
    {
        "id": "Q04",
        "topic": "NAT 回程",
        "difficulty": "基础",
        "points": 10,
        "tone": "#7C3AED",
        "tint": "#F1EBFF",
        "stem": "样例出向映射为 192.168.1.10:52341 ↔ 202.118.1.5:62001（TCP）。外部主机回包到达 NAT 设备时，正确的回程改写是？",
        "options": [
            "源 IP 改为 202.118.1.5，目的端口保持不变",
            "目的 IP/端口改为 192.168.1.10:52341",
            "目的 IP 改为 192.168.1.10，目的端口仍为 62001",
            "只递减 TTL，地址与端口都保持不变",
        ],
        "answer": 1,
        "explain": "回程按同一映射反向转换：去掉公网侧目的 202.118.1.5:62001，还原为内网主机 192.168.1.10:52341；源地址保持外部主机。",
        "tags": ["NAT 回程", "202.118.1.5:62001 → 192.168.1.10:52341"],
        "tag_tone": "#7C3AED",
        "tag_tint": "#F1EBFF",
    },
]

EXERCISE_DISCLAIMER = "判分仅为离线样式演示；真实作答、成绩与解析由 D07 接口接入"

# A05 forwarding comparison.  These are fixed single-hop snapshots only: the
# page never derives a checksum, decrements TTL, or reads a live engine event.
FORWARD_SAMPLE_NOTE = (
    "固定教学样例：同一 IPv4 数据报依次经过 R1、R2；只对照单跳前后字段，"
    "不读取会话，也不计算校验和或路由。"
)
FORWARD_HOPS = [
    {
        "key": "r1",
        "hop": "第一跳",
        "device": "R1",
        "route": "入 G0/0 → 出 G0/1 → 下一跳 R2",
        "ttl_before": "64",
        "ttl_after": "63",
        "summary": "变化 3 项：帧首部、TTL、首部校验和；源/目的 IP 与载荷保持不变。",
        "fields": [
            {
                "name": "链路层帧首部",
                "before": "旧帧首部 · 入接口 G0/0",
                "after": "新帧首部 · 出接口 G0/1",
                "changed": True,
                "note": "旧帧只在本段链路有效；去往下一跳 R2 时重新封装。",
            },
            {
                "name": "IPv4 · TTL",
                "before": "64",
                "after": "63",
                "changed": True,
                "note": "路由器转发前将 TTL 递减 1，交换机不改写 TTL。",
            },
            {
                "name": "首部校验和",
                "before": "旧值（TTL=64 时）",
                "after": "按新首部重算",
                "changed": True,
                "note": "TTL 改变后需要重算；界面只高亮变化，不执行计算。",
            },
            {
                "name": "源 / 目的 IP",
                "before": "192.168.1.2 → 192.168.3.2",
                "after": "192.168.1.2 → 192.168.3.2",
                "changed": False,
                "note": "端到端地址不变；本跳没有 NAT。",
            },
            {
                "name": "IP 载荷",
                "before": "4000 B 应用数据",
                "after": "4000 B 应用数据",
                "changed": False,
                "note": "路由器本跳不拆分、不改写载荷（分片样例见上一标签）。",
            },
        ],
    },
    {
        "key": "r2",
        "hop": "第二跳",
        "device": "R2",
        "route": "入 G0/0（来自 R1）→ 出 G0/1 → PC2",
        "ttl_before": "63",
        "ttl_after": "62",
        "summary": "再来一跳：R2 同样重封装帧、TTL 减 1 并更新首部校验和；目的 IP 与载荷不变。",
        "fields": [
            {
                "name": "链路层帧首部",
                "before": "旧帧首部 · 入接口 G0/0",
                "after": "新帧首部 · 出接口 G0/1",
                "changed": True,
                "note": "R2 剥离来帧的链路首部，按出链路重新封装。",
            },
            {
                "name": "IPv4 · TTL",
                "before": "63",
                "after": "62",
                "changed": True,
                "note": "经过第二台路由器再减 1；到达 PC2 时 TTL 为 62。",
            },
            {
                "name": "首部校验和",
                "before": "旧值（TTL=63 时）",
                "after": "按新首部重算",
                "changed": True,
                "note": "随 TTL 变化更新；界面只展示改写关系，不计算具体校验值。",
            },
            {
                "name": "源 / 目的 IP",
                "before": "192.168.1.2 → 192.168.3.2",
                "after": "192.168.1.2 → 192.168.3.2",
                "changed": False,
                "note": "路由逐跳转发，端到端 IP 地址保持不变。",
            },
            {
                "name": "IP 载荷",
                "before": "4000 B 应用数据",
                "after": "4000 B 应用数据",
                "changed": False,
                "note": "载荷透明转发；完整性与分片规则由固定教学样例单独展示。",
            },
        ],
    },
]

# A07 anomaly spotlight.  Unlocked only after submitting the matching sample
# question so that the exercise never reveals an answer before submission.
ANOMALY_EVENTS = {
    "Q03": {
        "badge": "ICMP 差错",
        "tone": "#B45309",
        "tint": "#FFF4E5",
        "border": "#FDBA74",
        "before_label": "命中条件",
        "after_label": "标准处置",
        "before": "DF=1 · 报文超过出接口 MTU",
        "after": "丢弃并返回 Type 3 / Code 4",
        "note": "路由器不能分片，也不能继续转发；向源主机返回“目的不可达 / 需要分片但设置了 DF”。",
    },
    "Q04": {
        "badge": "NAT 回程",
        "tone": "#6D28D9",
        "tint": "#F1EBFF",
        "border": "#C4B5FD",
        "before_label": "回程到达时",
        "after_label": "回程改写后",
        "before": "公网侧目的 202.118.1.5:62001",
        "after": "还原目的为 192.168.1.10:52341",
        "note": "回程查同一张映射表，反向改写目的 IP/端口；外部源地址保持不变。",
    },
}
