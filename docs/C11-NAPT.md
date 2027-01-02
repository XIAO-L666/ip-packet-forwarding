# C11　双主机同端口的 NAPT 往返

对应 [Issue #47](https://github.com/XIAO-L666/ip-packet-forwarding/issues/47)。本次选择端口转换。两台内网主机都从 52341 端口向 198.51.100.20 的 443 端口发包。转换设备共用一个示例外部地址 203.0.113.5。

## 本地演示

在项目根目录运行 `python demo_c11.py`。TCP、UDP 分别按下表演示，外部回复故意倒序返回。

| 步骤 | 方向 | 改写前 | 改写后 |
|---|---|---|---|
| 1 | 出向源端点 | 192.168.1.10:52341 | 203.0.113.5:62001 |
| 2 | 出向源端点 | 192.168.1.11:52341 | 203.0.113.5:62002 |
| 3 | 回程目的端点 | 203.0.113.5:62002 | 192.168.1.11:52341 |
| 4 | 回程目的端点 | 203.0.113.5:62001 | 192.168.1.10:52341 |

外部端口区分同协议的两台主机。回程同时检查目的地址、协议和外部端口，不依赖发送顺序。TCP 和 UDP 各自独立分配端口。

## 七节点调度与会话

同一演示程序随后运行 [七节点案例](../cases/napt_exchange.json)。沿用原双路由拓扑，S1 新接 PC3，R1 的外部地址自动取自 if-r1-2（10.0.0.1）。下列代码从项目根目录运行。

```python
from simulation import build_session, load_case
from adapters.desktop_feed import feed

_, _, case = load_case("cases/napt_exchange.json")
session = build_session(case)
session.start()
session.run_until(event="NAPT_TRANSLATE")
print(session.state())
result = session.result()
print(result["packets"])
print(feed(result)["timeline"])
```

| ID | 发送与接收路径 | 对端实际收到的端点 | 到达 TTL |
|---|---|---|---:|
| P1 | PC1 → S1 → R1 → R2 → S2 → PC2 | 10.0.0.1:62001 → 192.168.3.2:443 | 62 |
| P2 | PC3 → S1 → R1 → R2 → S2 → PC2 | 10.0.0.1:62002 → 192.168.3.2:443 | 62 |
| P3 回复 P2 | PC2 → S2 → R2 → R1 → S1 → PC3 | 192.168.3.2:443 → 192.168.1.11:52341 | 62 |
| P4 回复 P1 | PC2 → S2 → R2 → R1 → S1 → PC1 | 192.168.3.2:443 → 192.168.1.10:52341 | 62 |

- initial_params.exchange 按顺序执行。请求给出 src、dst、src_port、dst_port、protocol，ttl 默认 64。reply_to 引用已执行的报文 ID，调度器从实际交付的报文反转端点构造回复。每包使用固定的 3 B 教学数据，DF 为 1。
- 查看 [七节点事件摘录](../cases/c11_exchange_events.json) 中的 packets 和 timeline。顶层 path 和 ttl_left 仅对应最后一包。回放 seek 以原始 events 的 seq 定位，界面合并步骤后的序号单独计算。
- 将 R1 的 last_port 改为 62001 可复现端口耗尽。P2 产生 NAPT_EXHAUSTED，P3 记录 REPLY_SKIPPED，P4 仍能回到 PC1。外部包无可用映射时记录 NAPT_MISS 并停止交付。
- 运行 `python -B -m unittest discover -s tests -p test_napt_scheduler.py -v` 核对 TCP、UDP、端口变更、反向路径、会话隔离、重置和回放。

## 对接

- 每个实验创建独立的 `NAPT(outside_ip, first_port, last_port)` 实例。同一实验的请求和回复共用此对象，重置时调用 `reset()`。同一协议、内网地址和源端口复用原映射。
- `translate(packet, direction)` 接收完整的未分片 IPv4 字节串及 outbound 或 inbound。返回转换后的字节串和事件。无映射或端口耗尽时返回 None 和对应事件，不发送原包。
- [演示事件与时间线](../cases/c11_napt.json) 中 6 代表 TCP，17 代表 UDP。按 mapping_id 对照去程和回程。前后字段包含端口和校验和。事件已通过桌面适配层，尚未在 GUI 或服务端会话中运行。
- 调用 `python -B -m unittest discover -s tests -p test_c11.py -v` 复核端口冲突、倒序回复、映射复用、耗尽、重置、协议隔离和校验和。TShark 已离线核对 8 个转换后构造报文的 IP 和传输层校验和。

## 验证边界

七节点实验已接入本地调度器、Session 和桌面事件适配层，尚未连接实际 GUI 或 HTTP 服务。案例在内存中顺序处理报文，没有真实发包或抓包。默认六节点案例仍使用协议号 253，静态 NAT 案例独立保留。NAPT 不处理分片、连接超时、TCP 状态跟踪或 ICMP 内嵌报文。
