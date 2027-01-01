# IP 分组转发演示平台 · 桌面交互界面 v0.4.0

面向计算机网络课程设计的桌面教学辅助组件，对应 **A 岗（桌面交互界面）**。v0.1 建立统一壳层，v0.2–v0.3 完成拓扑编辑、协议样式、时间线、离线习题与投屏聚焦；**v0.4.0** 继续补齐不依赖队友的 A 岗交付：转发前后逐跳对照、候选逐条揭示、ICMP/NAT 样例事件对照、离线路径与判定记录导出，以及 A08/T01 的正式 GUI 回归证据。

> **范围声明（重要）**
> - **A02 / A03 拓扑编辑**可在本机真实使用：编辑设备、接口、链路与静态路由，做本地配置校验，以 UTF-8 JSON 保存、打开、另存和导出。
> - **A05–A07 是写死的可交互离线样式样例**，用于先把交互、布局和讲解体验做出来。界面不执行协议算法，不消耗后端推演事件，也不产生真实成绩；所有样例都有“离线样式样例”“非引擎输出”等可见标识。
> - 当前没有连接本地服务；顶部、侧栏和检查器均如实显示未连接。接入真实协议时，应由 B/C/D 提供接口数据，替换这些离线样例，不在前端重算选路、分片、封装、TTL、NAT 或判分。

## 1. 直接运行

工作区已准备 `.venv`（Python 3.10、PySide6 6.8.3、Qt 6.8）。在仓库根目录执行：

```powershell
powershell -ExecutionPolicy Bypass -File .\desktop\run_desktop.ps1
```

也可以：

```powershell
cd desktop
..\.venv\Scripts\python.exe main.py
```

启动自检（打开真实窗口后自动退出）：

```powershell
.\desktop\run_desktop.ps1 --smoke-test
```

换机安装：

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r .\desktop\requirements.txt
```

默认窗口 1440×900（原生截图在 Windows 150% 缩放下为 2160×1350），最小 1180×740。进入拓扑编辑时右侧“上下文检查器”会自动折叠以让出画布宽度，可手动展开；离开后恢复。窄窗口下首页隐藏装饰插画、模块卡片改用紧凑排版。

## 2. 本版可用内容

| 区域 | 当前交付 | 关键入口与边界 |
| --- | --- | --- |
| A01 工作台与壳层 | 统一视觉主题、侧栏导航、顶部模式切换、上下文检查器、快捷键、页面状态栏 | 首页四个模块入口可直达；Ctrl+B / Ctrl+I 切换侧栏；**F11** 原生全屏；未连接时始终显示“本地服务未连接” |
| A02 拓扑画布 | 空白网格画布、五类设备、按空闲端口自动连接、手动指定接口、拖动保持稳定 ID、删除设备级联删线和释放端口 | 左侧设备库单击或拖入；顶部“连接端口”“适应画布”“− / +”、Ctrl+滚轮缩放；画布底部保留布局提示 |
| A03 属性、校验与文件 | 设备/接口/静态路由编辑；五类实体使用独立多色 SVG 图标；悬停显示端口提示；链路代价/MTU/启用；本地检查；JSON 保存/打开/另存/导出 | 单击设备或链路在右侧编辑；“应用设备属性”“应用接口修改”“静态路由 · 本地配置”；未保存有 `●` 标记，关闭前确认 |
| A05 协议可视化 | 逐层封装/解封装 4 步动画、5 类首部字段释义、IP 分片 3 片对照；**新增“转发前后对照”**：R1、R2 两个固定跳点，绿色标出改写字段（帧首部、TTL、首部校验和），灰色标出保持不变字段 | “封装 / 解封装”“IP 分片 / 重组”“转发前后对照”；上一步/下一步、点击彩色首部/分片卡/跳点查看静态说明。**只展示固定样例，不计算校验和、片偏移、TTL 或重组状态** |
| A06 时间线与回放 | 最长前缀匹配 5 条候选对照；10 个顺序事件；播放/暂停、下一事件、重置、0.5×/1×/2×、滑块；**seq 05 按 5 条候选逐条揭示，完成前不提前宣布最终胜出**；可导出当前路径与判定记录 | 点击事件或播放只移动**本地查看游标**；倍速只调节 UI 计时器。路由和事件为固定教学样例，不读取当前工程路由表，不调用引擎。导出 JSON 明示 `is_real_engine_output: false` |
| A07 习题与导出 | 4 道固定样例题（IP 分片、TTL 递减、ICMP 差错、NAT 回程）；选择-提交-反馈；**Q03/Q04 提交后解锁对应 ICMP/NAT 固定事件对照卡**；重置本题保留历史；导出记录 JSON | 提交前只显示题面和“提交后展开”占位，不泄露答案或事件对照；提交后反馈与事件卡均为静态样例，即使答错也可查看标准事件对照。“+10 分（样例）”不是真实成绩；导出文件明示 `is_real_grade: false` 和 `D07 not connected` |
| A08 投屏聚焦 | 点击顶部“投屏 · 1080p”收起左右栏，放大内容区，按钮变为“退出投屏 · Esc”；退出后恢复此前布局 | 只改变界面聚焦状态，不伪造连接。需要全屏演示时可再按 F11；Esc 可退出投屏聚焦 |
| A09 操作与验证材料 | 本手册、原生截图、离线练习/路径判定导出样例、自动化测试、**A08/T01 正式 GUI 回归证据** | [`previews/`](previews/)；[`tests/`](tests/)；[`evidence/A08_T01/`](evidence/A08_T01/)；FastAPI/WebSocket/真实判分属于后续联调 |

### A05 的固定样例值

- 逐层封装：应用数据 4000 B → 加传输层首部 → 加 IPv4 首部 20 B（TTL=64、DF=0）→ 加帧首部并显示 FCS 位置。FCS 仅作结构展示，不计算校验值。
- 解封装从完整帧开始，按“帧校验 → 去帧首尾 → 检查/剥离 IP 首部 → 剥离传输层首部 → 交付应用数据”的顺序展示；这是讲解顺序，不是引擎状态机。
- 分片样例：原始载荷 4000 B，L=4000、h=20、MTU=1500，单片最大载荷 `floor((1500−20)/8)×8 = 1480 B`；三片载荷 1480/1480/1040 B，总长 1500/1500/1060 B，片偏移 0/185/370（8 B 单位），MF=1/1/0。分片由目的主机重组，中间路由器不重组。
- 以上均是**固定教学样例**；改动真实拓扑、接口 MTU 或报文参数不会驱动这些数字，真正推演需等 B04/B05/B06/C02–C05/D03 等后端接口。
- “转发前后对照”只读呈现同一 IPv4 数据报的单跳快照：R1 的 TTL 64→63，R2 的 TTL 63→62；两跳都显示帧首部被改写、首部校验和“旧值→按新首部重算”，源/目的 IP 与 4000 B 载荷保持不变。页面不模拟递减或校验和算法，只说明被改写字段及前后值。

### A06 的教学样例

- 目的 IP `192.168.3.2`；五条候选为 `192.168.3.0/24`（24 位匹配、胜出，下一跳 R2）、`192.168.0.0/16`、`192.0.0.0/8`、`192.168.3.128/25`（网络位不一致，排除）、`0.0.0.0/0`（默认兜底）。全部候选都展示依据，不只给下一跳。
- 固定路径 PC1 → S1 → R1 → R2 → S2 → PC2，共 10 个事件：封装、分片、S1 转发、R1 TTL、R1 查表、R1 转发、R2 TTL、R2 直连查表、S2 转发、重组交付。界面展示 TTL 64→63→62；这是样例序列，不是实测抓包。
- “下一事件”会暂停自动播放并前进一步；自动播放到 seq 10 停止；再次播放会从头开始。切换页面时计时器暂停，不会在后台继续跑。
- 到达 seq 05（R1 查表）后，5 条候选以 120 ms 间隔逐条出现：未出现的行显示“待比较”，首条出现的行只标“暂列最长·待比较”，5/5 完成后才显示最终的掩码匹配、判定和下一跳。切换事件、重置或离开页面会停止揭示计时器，不改变当前工程或引擎状态。
- “导出路径与判定”保存当前事件、固定转发路径、5 条候选及 10 个事件的前后值/依据（关键证据：seq 04、05、07、08）。`export_type` 为 `a06_offline_path_decision_sample`，`is_real_engine_output` 与 `is_capture` 均为 `false`，`backend` 说明 B05/D05/D06 尚未接入。示例见 [`previews/sample-path-decision.json`](previews/sample-path-decision.json)。

### A07 的样例作答规则

- Q01 分片载荷：正确项 B（1480 / 1480 / 1040 B）；Q02 TTL 递减：正确项 C（62）；Q03 ICMP 差错：正确项 C（丢弃并返回 ICMP 类型 3、代码 4）；Q04 NAT 回程：正确项 B（目的 IP/端口改为 192.168.1.10:52341）。正确项和解析只存在于离线样例数据中，作答前不显示正确项。
- 先选一个选项，才可提交；同一题已提交后再点不会重复记分。每题作答后生成一条记录，重置本题只清除当前选择并允许重试，不清空历史。切换题目时保留各题历史和作答状态。
- Q03 提交前只显示“关联异常事件 · ICMP 差错 · 提交后展开”；提交后展开 `DF=1 且报文超 MTU → 丢弃并返回 ICMP Type 3 / Code 4` 的固定对照。Q04 同理展示 `192.168.1.10:52341 ↔ 202.118.1.5:62001` 的 NAT 回程改写。提交后页面自动滚动到反馈；F5 风格的手动“重置本题”会重新隐藏事件对照，但历史导出仍保留。两张事件卡只是教学样例，不参与判分，也不由真实引擎产生。
- “导出练习记录”默认不落盘；点击后选择 JSON 路径。导出结构包含 `export_type: "a07_offline_exercise_sample"`、`is_real_grade: false`、`backend: "D07 not connected"`，每条记录也带 `real_grade: false` 与 `backend: "D07 not connected"`。示例见 [`previews/sample-records.json`](previews/sample-records.json)。
- 真实题库、判分、成绩与账号记录必须由 D07 接入；A 岗不本地实现判分算法，也不把样例分数冒充真实成绩。

## 3. 文件与 JSON

- `Ctrl+N` 新建空白拓扑；`Ctrl+O` 打开 JSON；`Ctrl+S` 保存；`Ctrl+Shift+S` 另存为；`Ctrl+Shift+E` 导出副本。
- 打开文件不会覆盖原文件；畸形 JSON、非法字段或校验失败时保留当前工程并提示原因。保存前先检查，存在阻断错误时不会写出坏文件。
- 随项目提供可编辑样例：[`examples/dual_router_6_nodes.json`](examples/dual_router_6_nodes.json)（2 台终端、2 台路由器、2 台交换机、5 条链路、2 条静态路由）。也可在拓扑页点“六节点示例”载入内存副本，再保存成自己的文件。
- 当前 A 岗本地 JSON `schema_version` 为 `"1.0"`，仅用于案例保存与 A 模块内联调，**不是冻结的全队接口契约**。
- 拓扑数据分三块：`topology`（设备/接口/链路/路由）、`layout`（节点 x/y）、`initial_params`（初始报文参数占位）。拖动只更新 `layout`，不改稳定 ID 或配置。真实推演事件格式应以后端 B/C/D 契约为准，A05/A06 的展示模型不是该契约。

## 4. 界面预览（Qt 原生实际渲染）

以下均来自 `desktop/tools/capture_previews.py` 对真实窗口的截图；离线样例的“非引擎输出”标签在图中可见。

| 阶段 | 预览 |
| --- | --- |
| 工作台与壳层 | [home.png](previews/home.png) · [projection.png](previews/projection.png) · [quickstart.png](previews/quickstart.png) · [about.png](previews/about.png) |
| A02 / A03 拓扑编辑 | [topology.png](previews/topology.png) · [topology-empty.png](previews/topology-empty.png) · [topology-device.png](previews/topology-device.png) · [topology-link.png](previews/topology-link.png) · [topology-all-devices.png](previews/topology-all-devices.png) |
| A05 协议可视化 | [protocol.png](previews/protocol.png) · [protocol-encap-full.png](previews/protocol-encap-full.png) · [protocol-decap.png](previews/protocol-decap.png) · [protocol-fragment.png](previews/protocol-fragment.png) · [protocol-forward-r1.png](previews/protocol-forward-r1.png) · [protocol-forward-r2.png](previews/protocol-forward-r2.png) |
| A06 时间线与回放 | [timeline.png](previews/timeline.png) · [timeline-route-matching.png](previews/timeline-route-matching.png)（比较中）· [timeline-event5.png](previews/timeline-event5.png)（5/5）· [timeline-event6.png](previews/timeline-event6.png) · [sample-path-decision.json](previews/sample-path-decision.json) |
| A07 离线习题 | [exercise.png](previews/exercise.png) · [exercise-feedback-wrong.png](previews/exercise-feedback-wrong.png) · [exercise-feedback-right.png](previews/exercise-feedback-right.png) · [exercise-icmp-locked.png](previews/exercise-icmp-locked.png) · [exercise-icmp-answered.png](previews/exercise-icmp-answered.png) · [exercise-nat-locked.png](previews/exercise-nat-locked.png) · [exercise-nat-answered.png](previews/exercise-nat-answered.png) · [sample-records.json](previews/sample-records.json) |
| 未接入后端的设置页 | [settings.png](previews/settings.png) |

## 5. 自动化验证

在 `desktop` 目录执行：

```powershell
$env:QT_QPA_PLATFORM = "offscreen"
..\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

- 共 **41 项**：壳层/响应式/对话框与状态诚实性 12 项、拓扑设备图标 3 项、拓扑模型与本地文件操作 14 项、A05–A07 离线样例与交互 12 项。
- [`tests/test_workspaces.py`](tests/test_workspaces.py) 覆盖：固定样例数据自洽、封装 4 步与解封装逆序、字段/分片检查器刷新、转发前后 R1/R2 静态对照、时间线步进/倍速/重置/本地计时播放、候选从 0→5 逐条揭示、停止条件与离线证据 JSON（含 `is_real_engine_output: false`）、作答门槛、错误与正确反馈、ICMP/NAT 事件提交后解锁与重置再隐藏、记录不重复、重置留历史、JSON 导出标识。
- 原 `test_shell.py`、`test_topology.py`、`test_device_icons.py` 已同步更新并全部通过。UI 全量回归约 8 秒（离屏平台无 Windows 字体属测试环境提示，不影响逻辑断言；原生截图使用 Windows 平台插件，字体正常）。
- 重新生成截图：在仓库根目录原生运行 `.venv\Scripts\python.exe desktop\tools\capture_previews.py`（会短暂弹出应用窗口并关闭）。
- 重新生成 A08/T01 正式证据：在仓库根目录运行 `.venv\Scripts\python.exe desktop\tools\capture_a08_t01.py`。脚本驱动真实主窗口，演示改名为 `R1-边界`、原生鼠标拖动 R1、新增 `S1 ↔ R2` 链路、保存后重新读盘，并对完整工程做规范化 JSON 对比。输出见 [`evidence/A08_T01/A08_T01_验收记录.md`](evidence/A08_T01/A08_T01_验收记录.md)、[`A08_T01_回归证据.json`](evidence/A08_T01/A08_T01_回归证据.json) 及截图；本轮 **12/12 断言 PASS**，磁盘模板 SHA-256 前后一致。

## 6. 当前边界与下一阶段

**已落地**：A01 壳层、A02/A03 拓扑编辑与本地文件、A05–A07 可交互离线样式（含 v0.4.0 的转发前后对照、候选逐条揭示、ICMP/NAT 对照与样例导出）、A08 投屏聚焦及 T01 正式回归证据、A09 手册/截图/测试。

**尚未接入**：D01 健康检查与 FastAPI 服务消费、D03/D05 HTTP/WS 实时推演、D06 统一模拟接口、D07 题库与真实判分，以及 B/C 的真实拓扑/路由/协议事件。协议推演、真实抓包对照、故障与异常模拟仅预留展示容器和视觉语言，界面不会假装它们已完成。

**接入原则**：后端事件到达后替换离线样例的数据源；界面继续只负责展示、交互与证据回看，不在前端写第二套算法。A02/A03 的本地 JSON 与离线样例可独立演示，后续再与全队接口对齐。

**仍需队友或真实环境的 A 岗验收**：L02 联合契约评审、L03 首包链路、D03/D05/D06 实时消费、`/ws/sessions/{id}` 断线补发/重连、409/403/404/422 的真实错误处理、D07 真实题库判分与练习记录、真实抓包原始记录对照、换机独立复测。这些不能由固定样例替代，本轮没有标为“已验收”。

## 7. v0.4.0 交付材料

- 投屏汇报：[`A岗界面方案与成果_v0.4.0.pptx`](../交付物/A岗界面方案与成果_v0.4.0.pptx)（11 页，可编辑，带逐页讲解备注）及 [PDF 预览](../交付物/A岗界面方案与成果_v0.4.0.pdf)。
- 实现报告：[`A岗界面实现报告与验证证据_v0.4.0.docx`](../交付物/A岗界面实现报告与验证证据_v0.4.0.docx)（17 页，含功能实现、数据契约、测试与 T01 回归证据）及 [PDF 预览](../交付物/A岗界面实现报告与验证证据_v0.4.0.pdf)。
- 回归证据：[`evidence/A08_T01/A08_T01_验收记录.md`](evidence/A08_T01/A08_T01_验收记录.md)；原生预览与离线 JSON 样例：[`previews/`](previews/)。
