# ip-packet-forwarding

IP 分组转发与路由过程演示组件。通过拓扑、逐跳事件和报文字段变化，解释一个 IPv4 数据报如何从 PC1 到达 PC2。

**当前阶段为协作框架搭建。** 尚无可运行的应用。加入项目后先看 [协作指南](CONTRIBUTING.md)，再按下表切换到自己的分支。

| 成员 | 分支 | 负责目录 | 首次交接 |
| --- | --- | --- | --- |
| A 桌面与演示 | `feature/desktop` | `desktop/` | A01 用样例搭建 PySide6 界面 |
| B 模型与调度 | `feature/routing` | `models/`、`engine/routing/`、`simulation/` | B01 提供六节点拓扑、接口 ID 和事件模型 |
| C 组长与协议 | `feature/ipv4` | `engine/ipv4/` | C01 提供小包和大包，L02 组织接口核对 |
| D 服务与习题 | `feature/api` | `api/`、`exercises/`，与 B 协作维护会话 | D01 提供依赖、启动命令、健康检查和接口文档入口 |

`main` 保存稳定版本，`dev` 用于联调。四个功能分支向 `dev` 提交 Pull Request。全员共用 `cases/`、`tests/` 和 `docs/`。上下层接口预留在 `adapters/`。

## 第一次联调

固定路径为 PC1 → S1 → R1 → R2 → S2 → PC2。先用小包核对 TTL，再验证分片。以下均为设计预期。

- PC1 发出时 TTL 为 64，R1、R2 转发后依次为 63、62。两台交换机均不减 TTL。
- 20 B 首部、4000 B 载荷、DF=0、MTU 1500 B 时，三片的载荷长度依次为 1480、1480、1040 B，片偏移依次为 0、185、370（单位 8 B）。PC2 应只交付一次完整载荷。

[MIT 许可证](LICENSE)
