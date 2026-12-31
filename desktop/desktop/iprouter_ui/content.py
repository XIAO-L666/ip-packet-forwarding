"""Navigation and inspector metadata. Display-only fixtures live in workspaces."""

from __future__ import annotations

from .theme import AMBER, BLUE, TEAL, VIOLET


NAV_ITEMS = [
    {
        "key": "home",
        "label": "工作台",
        "group": "工作空间",
        "icon": "dashboard",
        "accent": BLUE,
        "tint": "#EAF1FF",
    },
    {
        "key": "topology",
        "label": "拓扑编辑",
        "group": "实验与推演",
        "icon": "topology",
        "accent": BLUE,
        "tint": "#EAF1FF",
    },
    {
        "key": "protocol",
        "label": "协议推演",
        "group": "实验与推演",
        "icon": "layers",
        "accent": TEAL,
        "tint": "#E7F7F4",
    },
    {
        "key": "timeline",
        "label": "报文与回放",
        "group": "实验与推演",
        "icon": "play_circle",
        "accent": AMBER,
        "tint": "#FFF3E2",
    },
    {
        "key": "exercise",
        "label": "习题模式",
        "group": "教学与系统",
        "icon": "exercise",
        "accent": VIOLET,
        "tint": "#F1EAFF",
    },
    {
        "key": "settings",
        "label": "设置",
        "group": "教学与系统",
        "icon": "settings",
        "accent": "#52657A",
        "tint": "#EEF2F7",
    },
]


MODULE_CARDS = [
    {
        "key": "topology",
        "icon": "topology",
        "title": "拓扑编辑",
        "desc": "搭建并保存网络拓扑，管理设备、接口和链路。",
        "accent": BLUE,
        "tint": "#EAF1FF",
    },
    {
        "key": "protocol",
        "icon": "layers",
        "title": "协议推演",
        "desc": "逐步查看封装、分片、路由与转发过程。",
        "accent": TEAL,
        "tint": "#E7F7F4",
    },
    {
        "key": "timeline",
        "icon": "play_circle",
        "title": "报文与回放",
        "desc": "从事件时间线回看报文变化与判定依据。",
        "accent": AMBER,
        "tint": "#FFF3E2",
    },
    {
        "key": "exercise",
        "icon": "exercise",
        "title": "习题模式",
        "desc": "先预测、后核对，在练习中检验理解。",
        "accent": VIOLET,
        "tint": "#F1EAFF",
    },
]


PAGE_META = {
    "home": {
        "eyebrow": "WORKSPACE / HOME",
        "title": "工作台",
        "subtitle": "统一入口，准备好后再进入各业务模块。",
        "phase_title": "当前阶段 · 离线工作区可用",
        "phase_body": "A02 / A03 拓扑编辑已可用；A05–A07 为离线样式样例。真实协议事件、判分与成绩仍待 B/C/D 后端接入。",
        "next_steps": [
            "拓扑编辑 · A02 / A03 本地编辑与 JSON 读写",
            "离线样式 · 协议推演、报文回放与习题模式",
            "A04 · 待 D03 / B01 契约落地后发起首包",
            "后端接入 · 用真实事件替换样例，不在前端重算",
        ],
    },
    "topology": {
        "eyebrow": "MODULE 02 / TOPOLOGY",
        "title": "拓扑编辑",
        "subtitle": "搭建网络拓扑，配置设备、接口、链路与路由。",
        "placeholder_title": "拓扑编辑器将在这里接入",
        "placeholder_text": "基础窗口和导航入口已就绪。设备库、拓扑画布、属性面板、配置校验与文件操作将在后续迭代接入。",
        "tags": ["设备库", "拓扑画布", "属性面板", "配置校验"],
        "next_steps": [
            "新增拓扑 / 打开 JSON 用例 / 载入六节点示例",
            "从设备库拖入或点击添加，支持移动、连线与删除",
            "右侧面板编辑设备、接口、链路与静态路由",
            "点击“检查配置”定位问题，再保存或导出 JSON",
        ],
    },
    "protocol": {
        "eyebrow": "MODULE 03 / PROTOCOL",
        "title": "协议推演",
        "subtitle": "用离线报文样式逐步观察封装、分片、字段与判定依据。",
        "phase_title": "当前阶段 · 离线报文样式",
        "phase_body": "A05 只展示固定题样与字段释义，不执行封装或分片算法；真实报文将由 C/B/D 事件驱动。",
        "placeholder_title": "协议推演工作区将在这里接入",
        "placeholder_text": "当前只搭建了页面容器。后续将在此呈现封装与解封装动画、分片重组视图、路由匹配与异常报文的逐步推演。",
        "tags": ["逐层封装", "IP 分片与重组", "候选路由", "异常报文"],
        "next_steps": [
            "切换封装 / 解封装或 IP 分片 / 重组样式",
            "按步观察层次与字段，点击字段查看释义",
            "分片样式核对三片的偏移、MF 与总长",
            "等待 C02 / B05 / D06 提供真实字段与事件",
        ],
    },
    "timeline": {
        "eyebrow": "MODULE 04 / TIMELINE",
        "title": "报文与回放",
        "subtitle": "用离线事件样式观察逐跳变化、回放控制与判定依据。",
        "phase_title": "当前阶段 · 离线回放样式",
        "phase_body": "A06 使用固定事件与路由样式；播放只移动本地时间线游标，不调用引擎，也不代表真实会话状态。",
        "placeholder_title": "事件时间线与回放控件将在这里接入",
        "placeholder_text": "目前仅保留页面入口。后续将在这里展示事件时间线、播放控制、前后状态对比以及可追溯的事件依据。",
        "tags": ["事件时间线", "播放控制", "前后值对比", "结果导出"],
        "next_steps": [
            "点击事件或使用播放、下一事件、重置控件",
            "倍速只影响自动播放间隔，不改变事件 seq",
            "查看 before / after 与离线规则依据",
            "等待 D05 推送、B/C 真实事件替换样例",
        ],
    },
    "exercise": {
        "eyebrow": "MODULE 05 / EXERCISE",
        "title": "习题模式",
        "subtitle": "用离线固定题样先作答、再核对依据，并导出本次练习记录。",
        "phase_title": "当前阶段 · 离线习题样式",
        "phase_body": "A07 的固定题样可作答、核对、重置与导出；不是 D07 真实判分，不写真实成绩，也不冒充在线题库。",
        "placeholder_title": "习题工作区将在这里接入",
        "placeholder_text": "这里将承载习题选择、作答提交、自动判分、错因解析与练习记录；当前阶段仅完成入口和空状态页面。",
        "tags": ["题目列表", "作答区", "判分反馈", "练习记录"],
        "next_steps": [
            "选择一道样式题并独立作答后提交",
            "对照样例反馈，查看正确项与解析",
            "重置后可重试；离线记录可导出 JSON",
            "等待 D07 接口替换为真实判分与题库",
        ],
    },
    "settings": {
        "eyebrow": "SYSTEM / SETTINGS",
        "title": "设置",
        "subtitle": "管理界面偏好、服务地址与运行选项。",
        "phase_title": "当前阶段 · 设置入口已就绪",
        "phase_body": "当前只保留设置入口；主题、服务端点与本地持久化将按 A/D 接口契约后续接入。",
        "placeholder_title": "设置中心将在这里接入",
        "placeholder_text": "后续将在这里集中管理主题、显示比例、服务端点、启动方式与本地配置。本轮只保留页面入口。",
        "tags": ["外观偏好", "服务端点", "启动方式", "缓存与日志"],
        "next_steps": [
            "D01 · 服务端点与启动方式",
            "D05 · WebSocket 地址与重连策略",
            "A01 · 界面偏好与本地持久化",
            "D09 · 打包配置与运行手册",
        ],
    },
}
