# IP 分组转发与路由过程演示组件 · A 岗桌面交互界面

> 计算机网络课程设计 · 8 号选题 · 四人团队 A 岗（界面与拓扑）交付仓库
>
> 版本：v0.4.0 ｜ 技术栈：Python 3.10 · PySide6 6.8.3 · Qt Graphics View · JSON · unittest

面向计算机网络课程设计的离线桌面教学辅助组件：在可编辑的网络拓扑之上，用可交互的界面演示 IP 分组封装 / 分片、路由查表（最长前缀匹配）、逐跳转发，以及 ICMP / NAT 等异常与习题场景。

![工作台首页](desktop/previews/home.png)

## 项目定位

- 四人分工：**A 界面与拓扑**；**B 网络模型与路由**；**C 分组协议与可视化**；**D 习题模式与教学案例**。
- 本仓库收录的是 **A 岗（桌面交互界面）** 的代码、测试、验证证据与文档，以及团队开题材料。
- 技术路线为独立桌面应用、离线运行；协议推演与判分最终由 B / C / D 的引擎提供，界面不重复实现算法。

## 已实现内容（v0.4.0）

| 模块 | 交付内容 | 真实程度 |
| --- | --- | --- |
| A01 工作台与壳层 | 统一视觉主题、侧栏导航、顶部模式切换、上下文检查器、快捷键、状态栏 | 可真实使用；未连接时如实显示“本地服务未连接” |
| A02 拓扑画布 | 五类设备（PC / 交换机 / 路由器 / 服务器 / 防火墙）、拖入设备、按空闲端口自动连线、缩放平移、拖动保持稳定 ID | 可真实使用 |
| A03 属性、校验与文件 | 设备 / 接口 / 静态路由编辑，本地校验，UTF-8 JSON 保存 / 打开 / 另存 / 导出 | 可真实使用 |
| A05 协议可视化 | 封装 / 解封装 4 步动画、5 类首部字段释义、IP 分片 3 片对照、R1 / R2 转发前后对照 | 固定教学样例（离线样式，非引擎输出） |
| A06 时间线与回放 | 5 条候选最长前缀匹配逐条揭示、10 个事件回放、播放 / 倍速 / 拖动游标、路径与判定导出 | 固定教学样例（离线样式，非引擎输出） |
| A07 习题与导出 | 4 道样例题（分片、TTL、ICMP、NAT）、提交后反馈、ICMP / NAT 事件对照解锁、练习记录导出 | 固定样例题，不代表真实成绩 |
| A08 投屏聚焦 | 收起 / 恢复左右栏的“投屏 · 1080p”聚焦模式，Esc 退出 | 可真实使用 |
| A09 操作与验证材料 | 操作手册、原生截图、离线导出样例、41 项自动化测试、A08/T01 正式 GUI 回归证据 | 已提供 |

> **范围声明（重要）**
> - **A01 / A02 / A03 / A08** 可在本机真实使用：编辑设备、接口、链路与静态路由，做本地配置校验，以 UTF-8 JSON 保存、打开、另存和导出，以及切换投屏聚焦。
> - **A05–A07 是写死的可交互离线样式样例**，用于先把交互、布局和讲解体验做出来。界面不执行协议算法，不消耗后端推演事件，也不产生真实成绩；所有样例在界面上都有“离线样式样例”“非引擎输出”等可见标识。
> - 当前没有连接本地服务。导出的样例 JSON 分别标明 `is_real_engine_output: false`（路径与判定样例）和 `is_real_grade: false`（练习记录样例）。
> - FastAPI / WebSocket 服务、B/C/D 的真实拓扑 / 路由 / 协议事件、D07 真实题库与判分尚未接入，属于后续联调范围。

### 界面预览（Qt 原生实际渲染）

以下截图均为真实窗口渲染，离线样例的“非引擎输出”标签在图中可见。

| 阶段 | 预览 |
| --- | --- |
| 工作台与壳层 | [home.png](desktop/previews/home.png) · [projection.png](desktop/previews/projection.png) · [quickstart.png](desktop/previews/quickstart.png) · [about.png](desktop/previews/about.png) |
| A02 / A03 拓扑编辑 | [topology.png](desktop/previews/topology.png) · [topology-empty.png](desktop/previews/topology-empty.png) · [topology-device.png](desktop/previews/topology-device.png) · [topology-link.png](desktop/previews/topology-link.png) · [topology-all-devices.png](desktop/previews/topology-all-devices.png) |
| A05 协议可视化 | [protocol.png](desktop/previews/protocol.png) · [protocol-encap-full.png](desktop/previews/protocol-encap-full.png) · [protocol-decap.png](desktop/previews/protocol-decap.png) · [protocol-fragment.png](desktop/previews/protocol-fragment.png) · [protocol-forward-r1.png](desktop/previews/protocol-forward-r1.png) · [protocol-forward-r2.png](desktop/previews/protocol-forward-r2.png) |
| A06 时间线与回放 | [timeline.png](desktop/previews/timeline.png) · [timeline-route-matching.png](desktop/previews/timeline-route-matching.png) · [timeline-event5.png](desktop/previews/timeline-event5.png) · [timeline-event6.png](desktop/previews/timeline-event6.png) |
| A07 离线习题 | [exercise.png](desktop/previews/exercise.png) · [exercise-feedback-wrong.png](desktop/previews/exercise-feedback-wrong.png) · [exercise-feedback-right.png](desktop/previews/exercise-feedback-right.png) · [exercise-icmp-locked.png](desktop/previews/exercise-icmp-locked.png) · [exercise-icmp-answered.png](desktop/previews/exercise-icmp-answered.png) · [exercise-nat-locked.png](desktop/previews/exercise-nat-locked.png) · [exercise-nat-answered.png](desktop/previews/exercise-nat-answered.png) |
| 未接入后端的设置页 | [settings.png](desktop/previews/settings.png) |

## 目录结构

```text
ip-packet-forwarding-demo/
├── README.md                          # 本文件：仓库总览
├── .gitignore
├── desktop/                           # A 岗桌面应用（可运行源码）
│   ├── main.py                        # 启动入口
│   ├── requirements.txt               # PySide6==6.8.3
│   ├── run_desktop.ps1                # Windows 启动脚本（使用仓库根目录 .venv）
│   ├── README.md                      # 操作手册、功能边界与验证说明（详细）
│   ├── iprouter_ui/
│   │   ├── main_window.py             # 主窗口、导航、投屏聚焦
│   │   ├── theme.py / icons.py / content.py
│   │   ├── widgets/                   # 顶栏、侧栏、检查器、通用页面与对话框
│   │   ├── topology/                  # A02 / A03：拓扑模型、画布、属性编辑、文件读写
│   │   ├── workspaces/                # A05–A07：协议、时间线、习题离线样例
│   │   └── assets/devices/            # 五类设备 SVG 图标
│   ├── tests/                         # 41 项自动化测试
│   ├── tools/                         # 截图 / 回归证据 / 交付文档生成脚本
│   ├── examples/                      # 可编辑六节点示例拓扑（双路由）
│   ├── previews/                      # 原生界面截图与离线导出 JSON 样例
│   └── evidence/A08_T01/              # 正式 GUI 回归证据（截图 / JSON / 验收记录）
├── 交付物/                             # v0.4.0 最终交付文档（PPTX / DOCX / PDF）
├── docs/
│   ├── 开题材料/                       # 开题报告、开题汇报（第一版 / 第二版）及 .univer 源文件
│   └── 工作细则/                       # A 岗专属工作细则与流程大纲
├── build/                             # 开题汇报 PPT 制作脚本与逐页 SVG
└── build_doc_a/                       # 工作细则文档生成脚本
```

> `desktop/README.md` 中提到的 `.venv` 是原开发工作区里的本机虚拟环境，**未随仓库上传**（约 500 MB）。首次使用请按下方步骤自行创建；除此之外，所有相对路径与脚本均可在本目录结构下直接使用。

## 快速开始

环境：Windows 10 / 11（PowerShell），Python 3.10（已验证版本 3.10.11）。桌面应用依赖仅 `PySide6==6.8.3`。

```powershell
# 1) 在仓库根目录创建虚拟环境并安装依赖
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r .\desktop\requirements.txt

# 2) 启动桌面界面（任选其一）
powershell -ExecutionPolicy Bypass -File .\desktop\run_desktop.ps1
.\.venv\Scripts\python.exe .\desktop\main.py

# 3) 启动自检：打开真实窗口后自动退出
powershell -ExecutionPolicy Bypass -File .\desktop\run_desktop.ps1 --smoke-test
```

- 默认窗口 1440×900（Windows 150% 缩放下原生截图为 2160×1350），最小 1180×740。
- 常用快捷键：`Ctrl+N` 新建、`Ctrl+O` 打开、`Ctrl+S` 保存、`Ctrl+Shift+S` 另存为、`Ctrl+Shift+E` 导出副本、`Ctrl+B` / `Ctrl+I` 切换侧栏 / 检查器、`F11` 全屏、`Esc` 退出投屏聚焦。
- 随项目提供可直接打开的可编辑样例：`desktop/examples/dual_router_6_nodes.json`（2 台终端、2 台路由器、2 台交换机、5 条链路、2 条静态路由）。

## 自动化测试

```powershell
$env:QT_QPA_PLATFORM = "offscreen"
Push-Location .\desktop
..\.venv\Scripts\python.exe -m unittest discover -s tests -v
Pop-Location
```

共 **41 项**测试：壳层 / 响应式 / 对话框与状态诚实性 12 项、拓扑设备图标 3 项、拓扑模型与本地文件操作 14 项、A05–A07 离线样例与交互 12 项，全部通过（全量约 20–25 秒）。

- A08/T01 正式 GUI 回归证据见 [desktop/evidence/A08_T01/A08_T01_验收记录.md](desktop/evidence/A08_T01/A08_T01_验收记录.md)（本轮 12/12 断言 PASS，磁盘模板 SHA-256 前后一致）。
- 重新生成原生截图：在仓库根目录运行 `.\.venv\Scripts\python.exe .\desktop\tools\capture_previews.py`。
- 重新生成 A08/T01 证据：在仓库根目录运行 `.\.venv\Scripts\python.exe .\desktop\tools\capture_a08_t01.py`。
- 更多功能细节、样例数值与边界说明见 [desktop/README.md](desktop/README.md)。

## 交付物与文档

| 文件 | 说明 |
| --- | --- |
| [A岗界面方案与成果_v0.4.0.pptx](交付物/A岗界面方案与成果_v0.4.0.pptx) | 投屏汇报，11 页，可编辑，带逐页讲解备注 |
| [A岗界面方案与成果_v0.4.0.pdf](交付物/A岗界面方案与成果_v0.4.0.pdf) | 上述汇报的 PDF 预览 |
| [A岗界面实现报告与验证证据_v0.4.0.docx](交付物/A岗界面实现报告与验证证据_v0.4.0.docx) | 实现报告，17 页，含功能实现、数据契约、测试与 T01 回归证据 |
| [A岗界面实现报告与验证证据_v0.4.0.pdf](交付物/A岗界面实现报告与验证证据_v0.4.0.pdf) | 上述报告的 PDF 预览 |
| [desktop/README.md](desktop/README.md) | A 岗操作手册：功能、样例值、JSON 说明、测试与证据索引 |
| [docs/开题材料/](docs/开题材料/) | 开题报告（第二版 DOCX）、开题汇报（第一版 PPTX / 第二版修订 PPTX）及 `.univer` 源文件 |
| [docs/工作细则/](docs/工作细则/) | 《A岗专属工作细则与流程大纲》DOCX 及 `.univer` 源文件 |
| `build/`、`build_doc_a/` | 制作开题汇报 PPT 与工作细则文档所用的脚本与 SVG 页面源文件（非应用运行时依赖） |

## 数据与边界说明

- 当前 A 岗本地 JSON 的 `schema_version` 为 `"1.0"`，仅用于案例保存与 A 模块内联调，不是冻结的全队接口契约；真实推演事件格式以后端 B/C/D 契约为准。
- 拓扑 JSON 分三块：`topology`（设备 / 接口 / 链路 / 路由）、`layout`（节点 x/y）、`initial_params`（初始报文参数占位）。拖动只更新 `layout`，不改稳定 ID 或配置。
- 离线路径与判定导出样例：[desktop/previews/sample-path-decision.json](desktop/previews/sample-path-decision.json)；离线练习记录导出样例：[desktop/previews/sample-records.json](desktop/previews/sample-records.json)。
- **尚未接入**：D01 健康检查与 FastAPI 服务消费、D03/D05 HTTP/WS 实时推演、D06 统一模拟接口、D07 题库与真实判分，以及 B/C 的真实拓扑 / 路由 / 协议事件。协议推演、真实抓包对照、故障与异常模拟仅预留展示容器和视觉语言，界面不会假装它们已完成。
- 接入原则：后端事件到达后替换离线样例的数据源；界面继续只负责展示、交互与证据回看，不在前端写第二套算法。

## 仓库整理说明

本目录为可上传 GitHub 的整理版本：仅收录工程源码、测试、正式预览与证据、最终交付物、开题 / 细则文档和文档制作脚本；本机虚拟环境 `.venv`、`__pycache__` 缓存以及评审过程中的中间截图与草稿未纳入。`.gitignore` 已覆盖这些内容，后续提交不会误传。
