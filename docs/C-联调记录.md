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
- DF 超长在源端报告 local_failure，不产生 ICMP。中间路由器报告 3/4。当前只记录差错事件，未构造 ICMP 回程报文。
- C05 的 Reassembler.push(packet, now_ms) 接受二进制数据报。按源、目的、协议、标识分组，默认使用 30000 ms 模拟时间窗口，可配置。重复片不续期，完成或冲突后在原窗口内抑制重复组。相同四元组在窗口内不能复用于新的分片报文。空闲时调用 expire(now_ms) 回收缺片组并返回键。缺片和乱序由单元测试注入，六节点调度器目前按顺序送片。

## 交叉验收

B 可复跑 test_c01、test_c02、test_c04、test_c05 及原调度测试。A 和 D 需确认 L02 事件字段。C06 继续处理差错报文及回程。
