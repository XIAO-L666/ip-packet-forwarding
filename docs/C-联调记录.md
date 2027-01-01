# IPv4 与六节点调度器联调

在仓库根目录运行 `python -B -m unittest discover -s tests -v`。下例使用 B 提供的会话入口。

```python
from engine.ipv4 import Ipv4Fragmenter
from simulation import build_session, load_case

_, _, case = load_case("cases/two_router_six_nodes.json")
session = build_session(case, protocol=Ipv4Fragmenter())
result = session.result()
print(result["ok"], result["ttl_left"])
for event in result["events"]:
    print(event["seq"], event["device_id"], event["type"], event["packet_id"])
```

## 本地仿真结果

| 出口设置 | PC2 收片数 | 重组次数 | 交付次数 | 交付 TTL |
|---|---:|---:|---:|---:|
| 默认 1500 B | 3 | 1 | 1 | 62 |
| if-r1-2 改为 576 B | 8 | 1 | 1 | 62 |

使用 C01 的循环字节载荷、协议号 253、标识 2。两组都在交付前逐字节核对 4000 B 载荷。仅仿真，尚未对照抓包。

## 对接约定

- D 通过 protocol 参数注入实例。旧版仅计算片表的 fragment 方法仍可用，返回的 offset 以 8 B 为单位。未注入协议时保留 B 的 FRAGMENT_REQUIRED 行为。
- B 的调度器通过可选 new_run 为单个源报文创建独立状态。set_ttl 同步绝对 TTL，split 处理实际数据报，receive 在目的端重组。每次重置重新创建状态。多层子号通过 parent_id 关联父片。
- A 可读取 TTL_DECREMENT 的 before/after 中的 ttl 和 checksum。FRAGMENT_RECEIVED 表示缓存，REASSEMBLED 的 after 为完整首部，最后 DELIVER 使用原报文 ID。
- DF 超长在源端报告 local_failure，不产生 ICMP。中间路由器报告 3/4，下一跳 MTU 写入 ICMP 首部。
- C05 的 Reassembler.push(packet, now_ms) 接受二进制数据报。按源、目的、协议、标识分组，默认使用 30000 ms 模拟时间窗口，可配置。重复片不续期，完成或冲突后在原窗口内抑制重复组。相同四元组在窗口内不能复用于新的分片报文。空闲时调用 expire(now_ms) 回收缺片组并返回键。缺片和乱序由单元测试注入，六节点调度器目前按顺序送片。

## 交叉验收

B 可复跑 test_c01、test_c02、test_c04、test_c05、test_c06 及原调度测试。A 和 D 需确认 L02 事件字段。

## C06 差错与回程

注入 Ipv4Fragmenter 后，TTL_EXPIRED 对应 11/0，REASSEMBLY_TIMEOUT 对应 11/1，路由器 FRAGMENT_BLOCKED 对应 3/4，路由器 UNREACHABLE 对应 3/0。差错引用进入该节点时的 20 B IPv4 首部和至多 8 B 载荷。重组超时只在收到首片时产生差错。

原包仍然失败。界面可从差错事件的 icmp_return 读取独立的回程结果。

- delivered 表示已返回，unreachable 表示回程失败，suppressed 表示按规则抑制差错（例如非首片）。
- path、route_ids、ttl_left 记录回程路径、命中的路由与剩余 TTL。packet_base64 是生成的完整 IPv4 数据报，received_base64 仅在返回成功时提供。
- 独立调度器按差错报文实际长度查路，按回程剩余 TTL 重建接收端首部。不会递归生成 ICMP。未注入协议时仅提供基础事件。

运行 `python -B -m unittest discover -s tests -p test_c06.py -v`。超时测试在接收缓存入口模拟缺片，未使用真实网络。

## C07 静态 NAT 往返

从项目根目录运行 `python -B -m unittest discover -s tests -p test_c07.py -v`。以下两个案例各自启动一次独立仿真，使用相同的静态规则 R1-NAT-1。外侧地址选用 R1 已有的 10.0.0.1，仅用于本拓扑实验。

| 案例 | R1 改写字段 | 原值 | 新值 | IPv4 校验和变化 | 接收端 |
|---|---|---|---|---|---|
| [出向](../cases/nat_outbound.json) | src_ip | 192.168.1.2 | 10.0.0.1 | 62858 → 44340 | PC2 |
| [回程](../cases/nat_inbound.json) | dst_ip | 10.0.0.1 | 192.168.1.2 | 44340 → 62858 | PC1 |

两组使用 12 B 实验载荷，初始 TTL 64，到达 TTL 62。另有回归用例还测试了 4000 B 载荷，两方向均为 3 片，重组后各交付一次。

- **A** 可读取 [两条仿真事件](../cases/nat_events.json)，按 direction、rule_id 和 before/after 展示变化。示例没有传输层首部，不显示端口。静态 NAT 保留端口，涉及端口改写的题目另归 NAPT。
- **B** 在路由器 nat 中配置 enabled、mode=static、inside_interface_id、outside_interface_id 和 rules。内到外在选定出口后改源地址，外到内在本机接收判断和查表前改目的地址。未命中记录 NAT_MISS 并保留原包。
- **D** 使用 simulate(case, Ipv4Fragmenter()) 或 build_session(case, protocol=Ipv4Fragmenter())。独立计算可调用 StaticNAT(rules).translate(packet, direction)，传入完整 IPv4 bytes 和 outbound 或 inbound，返回改写后的 bytes 和事件字段。仅调度器添加事件序号、模拟时间、设备号和报文号。

TCP 和 UDP 的校验和使用增量更新，前提是原传输层校验和有效。IPv4 UDP 校验和为零时保持禁用。未实现动态地址池、端口转换或 ICMP 差错内嵌原包的 NAT 还原。
