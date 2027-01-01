# B 岗验收记录

记录对象：`feature/routing` 分支 B01–B08 提交 `de8e05a`。
记录方式：本地实测，命令与输出可复现，不依赖未提交的文件。

## 1. 环境

| 项 | 值 |
|---|---|
| 操作系统 | Windows（PowerShell 5.1） |
| Python | 3.10 |
| 依赖 | 仅标准库，无需安装第三方包 |
| 工作目录 | 仓库根 `ip-packet-forwarding/` |

复现命令：

```powershell
python -m unittest discover -s tests -v
python demo.py
```

## 2. 总体结果

```
Ran 76 tests in 0.117s
OK
```

76 项用例全部通过：B 原有 21 项、C 的协议用例 44 项、新增界面投影用例 11 项。

## 3. 逐项验收

| 编号 | 验收项 | 判定 | 证据 |
|---|---|---|---|
| B01 | 拓扑与事件模型，可读写 A 岗项目文件 | 通过 | `tests/test_routing.py::AExampleTest` 读取 `cases/two_router_six_nodes.json`，识别 6 台设备、主机 `gateway` 自动生成默认路由、交换机端口无三层地址 |
| B02 | 直连与静态选路，给出下一跳、出接口、MTU | 通过 | `T02Test`：目的 `192.168.1.130` 命中 `/25`，出接口 `if-r1-2`，MTU 1500 |
| B02 | 逐条候选与淘汰原因 | 通过 | `T02Test` 断言 7 条候选全部带 `reason`；无关网段判 `masked_out`，短前缀判 `shorter_prefix` |
| B02 | 同前缀比管理距离 | 通过 | `test_admin_distance_preferred_on_tie`：`low-ad`(AD 1) 胜 `high-ad`(AD 110)，后者 `higher_admin_distance` |
| B02 | 无效与停用路由被排除 | 通过 | `test_invalid_route_is_excluded`（下一跳不在直连网段）、`test_disabled_route_falls_back_to_direct`（停用后由直连路由接管） |
| B03 | 六节点路径与 TTL | 通过 | `demo.py`：`pc1 → s1 → r1 → r2 → s2 → pc2`，到达 TTL 62 |
| B03 | 交换机不减 TTL | 通过 | `test_switches_do_not_decrement_ttl`：`TTL_DECREMENT` 只出现于 `r1`、`r2` |
| B03 | 同网段直接交付 | 通过 | `test_same_subnet_delivered_without_ttl_change`：`pc1 → s1 → pc3`，TTL 保持 64 |
| B03 | 不可达与 TTL 超时 | 通过 | `test_no_route_drops_at_r1`（ICMP 3/0）、`test_ttl_one_expires_at_r1`（ICMP 11/0） |
| B04 | 配置校验 | 通过 | `validate()` 覆盖 14 个错误码与 3 个警告码；地址冲突、悬空引用、无效静态路由均在 `simulate()` 前置拦截 |
| B05 | 会话控制与快照 | 通过 | `SessionTest`：`step` 与 `seek` 状态一致、`run_until` 推进到末尾、运行期配置锁生效 |
| B06 | 分片交接 | 通过 | 4000 B 载荷在 `pc1` 记录 `FRAGMENT_REQUIRED`；接入测试用分片器后分 3 片，偏移 `0 / 185 / 370` |
| B06 | DF=1 拒绝分片 | 通过 | `test_df_blocks_at_source`：源端 `FRAGMENT_BLOCKED`，ICMP 3/4 |
| B07 | 样例齐备 | 通过 | `cases/` 四套：六节点双路由、无路由、同网段、A 岗原始样例 |
| B08 | 自检脚本 | 通过 | `demo.py` 输出 T02 全表、逐跳事件与四套案例汇总 |

## 4. 关键实测数据

**六节点转发（载荷 1000 B）**

```
路径 pc1 → s1 → r1 → r2 → s2 → pc2
TTL 64 → 63（r1）→ 62（r2），到达 TTL 62
交换机 s1、s2 各转发一次，TTL 不变
```

**T02 逐条匹配（目的 192.168.1.130，7 条候选）**

| 条目 | 前缀 | 按位与 | 匹配 | 判定 |
|---|---|---|---|---|
| `r1-/25` | 192.168.1.128/25 | 192.168.1.128 | 是 | winner |
| `r1-/24` | 192.168.1.0/24 | 192.168.1.0 | 是 | shorter_prefix |
| `r1-/16` | 192.168.0.0/16 | 192.168.0.0 | 是 | shorter_prefix |
| `r1-默认` | 0.0.0.0/0 | 0.0.0.0 | 是 | shorter_prefix |
| `r1-无关` | 172.16.8.0/24 | 192.168.1.0 | 否 | masked_out |
| `r1-C01` | 192.168.1.0/24 | 192.168.1.0 | 是 | shorter_prefix |
| `r1-C02` | 10.0.0.0/30 | 10.0.0.0 | 否 | masked_out |

**分片交接（载荷 4000 B，MTU 1500，接入 C 的 `Ipv4Fragmenter`）**

| 分片 | 载荷 | 偏移 | MF | 总长 |
|---|---|---|---|---|
| 1 | 1480 | 0 | 1 | 1500 |
| 2 | 1480 | 185 | 1 | 1500 |
| 3 | 1040 | 370 | 0 | 1060 |

数值由 C 的协议模块计算，B 负责调度子片并触发目的端重组。实测到达 TTL 62、重组后载荷 4000 B 与源端逐字节一致。

**界面投影（A 的时间线）**

六节点 4000 B 案例在 `mode="coarse"` 下输出 14 步：封装 → 查表选路 → 分片（3 片）→ 各跳转发（标注“每片”）→ 重组 → 交付；
`mode="fine"` 为 39 步逐事件输出。候选表 3 条（目的 192.168.3.2 命中直连），分片卡 3 张（偏移 0 / 185 / 370）。

**TTL 语义修正（由 C 引入，B 采纳）**

路由器在**进入**时若 TTL ≤ 1，立即丢弃并回 ICMP 11/0；不再“先减到 0 再转发一跳”。
B 原实现在 TTL=1 时会多走一跳才报错，修正后与 RFC 792 一致，`tests/test_simulation.py` 已覆盖。

## 5. 已知限制

1. 交换机为「配置 MAC + 查表转发」，未实现动态 MAC 学习；MAC 未知且候选端口多于一个时中止并记 `SWITCH_FLOOD_DROP`。
2. 单包调度，不实现排队、并发流与重传。
3. 分片数值、校验和、ICMP 报文构造与 NAT 改写不在 B 范围，由 C 提供。
4. 拓扑坐标、画布交互、投屏与习题模式由 A 负责；HTTP 封装由 D 负责。

## 6. 未验证项

| 项 | 原因 | 计划 |
|---|---|---|
| 真实抓包比对 | 需要隔离实验环境与抓包点授权 | B11，需环境就绪后补 |
| 双场景对比、路径 MTU 发现（PMTUD） | 属拓展项 | 核心闭环验收后追加 |
| A 界面实机联调 | A 的代码尚未合入 `dev` | A 的 PR 合并后替换 `sample_data.TIMELINE_EVENTS` 验证 |

## 7. 交接状态

| 对象 | 交付内容 | 状态 |
|---|---|---|
| A（界面） | 事件结构、快照、`title()` 标题表 | 已交付，A 可按 `seq` 直接回放 |
| A（界面） | `adapters/desktop_feed.py`：时间线 / 候选表 / 分片卡投影 | 已交付，11 项用例覆盖 |
| C（协议） | `adapters/protocol.py` 分片契约与可选 `new_run` 钩子 | 已对齐 C 的 `Ipv4Fragmenter` |
| D（API） | `simulate()` / `build_session()` / `validate()` | 已交付，可直接封装路由 |
