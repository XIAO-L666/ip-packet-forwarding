# B 岗接口说明（路由模型 / 选路 / 调度 / 会话）

适用范围：`models/`、`engine/routing/`、`simulation/`、`adapters/`。
上层（A 界面、D API）只消费事件与结论，不重算协议；下层（C 协议）只实现分片契约。

## 1. 拓扑数据契约（schema 1.0）

以 A 岗项目文件为准，`Topology.from_dict()` 直接接收该结构：

```json
{
  "schema_version": "1.0",
  "topology_id": "dual-router",
  "topology": {
    "devices": [
      {"device_id": "r1", "name": "R1", "type": "router",
       "interfaces": [{"interface_id": "if-r1-1", "name": "G0/0",
                       "ip": "192.168.1.1", "prefix_length": 24,
                       "mac": "02:00:01:01:00:01", "mtu": 1500, "enabled": true}]},
      {"device_id": "pc1", "name": "PC1", "type": "pc", "gateway": "192.168.1.1",
       "interfaces": [{"interface_id": "if-pc1-1", "name": "eth0",
                       "ip": "192.168.1.2", "prefix_length": 24}]}
    ],
    "links": [
      {"link_id": "link-1", "enabled": true, "cost": 1,
       "endpoints": [{"device_id": "r1", "interface_id": "if-r1-1"},
                     {"device_id": "pc1", "interface_id": "if-pc1-1"}]}
    ],
    "routes": [
      {"route_id": "route-r1-remote", "device_id": "r1",
       "destination": "192.168.3.0", "prefix_length": 24, "next_hop": "10.0.0.2",
       "out_interface_id": "if-r1-2", "source": "static",
       "administrative_distance": 1, "metric": 10, "enabled": true}
    ]
  },
  "initial_params": {
    "source_device_id": "pc1", "destination_ip": "192.168.3.2",
    "ttl": 64, "ip_header_length": 20, "payload_length": 4000, "df": false
  }
}
```

兼容规则：

- `ip` 为空字符串或 `prefix_length` 为 `null` 视为二层口，不参与选路。
- `links[].endpoints` 与 `a_device/a_interface/b_device/b_interface` 两种写法都可读。
- `route` 允许写在 `device.routes` 内（无需 `device_id`），也允许写在顶层 `topology.routes` 并带 `device_id`。
- 未写 `routes` 但写了 `gateway` 的主机，自动生成 `0.0.0.0/0` 默认路由。
- 未给 `mac` 时按设备序号自动生成，仅用于演示。

任务参数两种写法等价：`task.{src,dst,ttl,header_length,payload_length,df}` 与
`initial_params.{source_device_id,destination_ip,ttl,ip_header_length,payload_length,df}`。
`source_device_id` 可写设备 ID 或接口地址，加载时统一解析为接口地址。

## 2. 选路接口

```python
from engine.routing import build_table, lookup, validate, subnet_of

table  = build_table(device)          # 直连 Cxx + 静态 Sxx，含 valid / invalid_reason
result = lookup(device, "192.168.3.2")  # Lookup
result.winner      # RouteEntry 或 None
result.egress      # 出接口 Interface
result.mtu         # 出接口 MTU
result.candidates  # 逐条判定，含 and_result / matched / status / reason
result.summary()   # 一句话结论，可直接显示
```

判定顺序：有效性 → 掩码按位与 → 前缀最长 → 管理距离小 → 度量小 → `route_id` 字典序。

`candidate.status` 取值：

| status | 含义 |
|---|---|
| `winner` | 命中并胜出 |
| `shorter_prefix` | 掩码匹配但前缀更短 |
| `higher_admin_distance` | 前缀并列，管理距离更大 |
| `higher_metric` | 前缀与管理距离并列，度量更大 |
| `masked_out` | 按位与结果与目的网段不符 |
| `invalid` | 条目本身无效（下一跳不可达、接口停用、路由停用等） |

每条候选同时带有 `next_hop`（直连条目为“直连”），A 的候选表可直接渲染，无需回查路由表。

## 3. 校验接口

```python
issues = validate(topology, task)     # List[Issue]
[item.to_dict() for item in issues]   # level: error / warning
```

错误码：`IFACE_DUP` `IFACE_MTU` `IFACE_MTU_MIN` `IFACE_IP` `LINK_DANGLING` `LINK_DUP`
`LINK_COST` `ROUTE_INVALID` `ADDR_CONFLICT` `TASK_FIELD` `TASK_SRC` `TASK_DST` `TASK_TTL` `TASK_PAYLOAD`；
警告码：`IFACE_BOUNDARY` `SWITCH_L3` `DEVICE_ISOLATED`。

`subnet_of(address, prefix_length)` 返回 `network / prefix_length / broadcast / netmask / usable`。

## 4. 调度与会话接口

```python
from simulation import simulate, build_session

outcome = simulate(case, protocol=None)
# {ok, reason, path, ttl_left, events, snapshots, issues}

session = build_session(case, protocol=None)
session.start(); session.step("event" | "hop")
session.seek(12); session.run_until(device="r1", event="ROUTE_SELECT", max_steps=50)
session.state()    # {seq, device_id, packet_id, ttl, path, type, status, total}
session.result()   # {ok, reason, path, ttl_left, events, total}
```

会话状态：`ready → running ⇄ paused → finished / stopped`，`reset()` 回到 `ready`。
`editable` 为 `True` 时（仅 `ready`）允许改配置；运行中改配置会抛 `RuntimeError`。
`step("hop")` 一次推进到下一台设备的首个事件。

## 5. 事件结构

每条事件公共字段：`seq`、`time_ms`、`type`、`device_id`、`packet_id`、`route_id`、
`before`、`after`、`reason`、`detail`。`snapshots[i]` 对应第 `i+1` 条事件的画面状态。

| type | 附带字段 | 说明 |
|---|---|---|
| `START` | `after.ttl` `after.total_length` `after.dst` | 源端发出 |
| `ROUTE_LOOKUP` | `candidates[]` | 逐条查表，A 用 `status` 高亮 |
| `ROUTE_SELECT` | `after.next_hop` `after.out_interface_id` `after.mtu` | 选中路由 |
| `ARP_RESOLVE` | `after.target` `after.mac` | 下一跳 MAC |
| `TTL_DECREMENT` | `before.ttl` `after.ttl` | 仅路由器 |
| `FORWARD` | `egress` `next_hop` `mtu` `total_length` | 三层转发 |
| `SWITCH_FORWARD` | `ingress` `egress` | 二层转发，`ttl` 不变 |
| `SWITCH_FLOOD` / `SWITCH_FLOOD_DROP` | `egress` | MAC 表未命中 |
| `DELIVER` | — | 目的接口命中 |
| `TTL_EXPIRED` | `icmp: {type:11, code:0}` | TTL 归零 |
| `UNREACHABLE` | `icmp: {type:3, code:0}` | 无可用路由 |
| `ARP_UNRESOLVED` / `AMBIGUOUS_NEXT_HOP` / `LOOP_DETECTED` / `HOP_LIMIT` | — | 中止原因 |
| `FRAGMENT_REQUIRED` | `mtu` `total_length` | 需分片但未接入 C |
| `FRAGMENT_SPLIT` | `fragments[]` `after.count` | 已分片 |
| `FRAGMENT_BLOCKED` | `icmp: {type:3, code:4}` 或 `local_failure` | DF=1 超 MTU；源端记 `local_failure`，中途路由器回 ICMP 3/4 |
| `FRAGMENT_RECEIVED` | `after.total_length` | 目的端缓存分片（C 接入后） |
| `REASSEMBLED` | `after.total_length` | 目的端重组完成 |
| `REASSEMBLY_TIMEOUT` | `icmp: {type:11, code:1}` | 分片未收齐，终止 |
| `NAT_TRANSLATE` | `after.src_ip` `after.dst_ip` | 静态映射改写地址 |
| `NAT_MISS` | — | 未命中静态映射 |

`simulation.events.EVENTS` 为全部类型的中文标题，`title(type)` 取标题；
`DROP_EVENTS` 为终止类事件。新增事件类型必须同时写入该表，否则测试会失败。

## 6. 分片契约（给 C）

```python
class Fragmenter(Protocol):
    def fragment(self, payload_length: int, header_length: int, mtu: int,
                 df: bool, packet_id: str) -> FragmentResult: ...
```

- 可分片：`{"blocked": False, "fragments": [{"packet_id": "P1-1", "total_length": 1500, "offset": 0, "mf": True}, ...]}`
- 禁止分片：`{"blocked": True, "icmp": {"type": 3, "code": 4}}`

`offset` 单位为 8 字节，首部长度由 B 传入，偏移与总长度由 C 计算。
B 收到子片后继续逐跳调度，TTL 不重复递减。未接入实现时，B 记录 `FRAGMENT_REQUIRED` 后停机。

C 还实现了可选钩子 `new_run(task, packet_id)`：返回一个携带 `packets[root]` 字节流的运行对象，
B 在 TTL 递减时调用它的 `set_ttl()` 同步首部校验和，用 `split()` 切真实字节流，
并在目的端用 `receive()` 收片与校验。未实现该钩子时退化为“只按长度分片”，事件字段与结论不变。

## 7. 给 A 的界面投影

A 的时间线只认九个字符串字段，B 不要求 A 自己拼文案，改用 `adapters/desktop_feed.py`：

```python
from adapters.desktop_feed import feed, timeline, route_candidates, fragment_cards

data = feed(simulate(case, protocol=Ipv4Fragmenter()))
# data["timeline"]    → 时间线，键：seq / short / node / tone / title / detail / before / after / evidence
# data["candidates"]  → 候选路由表，键：network / mask / bits / verdict / next / winner
# data["fragments"]   → 分片卡，键：key / title / total / header / payload / offset / mf / 配色与 note
```

`timeline(events, mode="coarse")` 为投屏模式：查表与选路合并为一步，多个子片只讲一遍路径并标注“（每片）”；
`mode="fine"` 逐事件输出，供排障使用。六节点 4000 B 案例在 coarse 下为 14 步，fine 下为 39 步。

## 8. 装配方式

```python
from simulation import build_session, simulate
from engine.ipv4 import Ipv4Fragmenter      # C 提供

session = build_session(case, protocol=Ipv4Fragmenter())
result = simulate(case, protocol=Ipv4Fragmenter())
```

启动必须在仓库根目录，`models`、`engine`、`simulation`、`adapters` 为顶层包名。
