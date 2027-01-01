"""Small, native-modal dialogs for the help menu."""

from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtGui import QFont
from PySide6.QtWidgets import QDialog, QFrame, QHBoxLayout, QLabel, QPushButton, QVBoxLayout

from ..icons import svg_pixmap
from ..theme import FONT_FAMILY
from .common import LogoMark, make_label


def _font(px: int, weight: QFont.Weight = QFont.Weight.Normal) -> QFont:
    font = QFont(FONT_FAMILY)
    font.setPixelSize(px)
    font.setWeight(weight)
    return font


def _button(text: str, primary: bool = False) -> QPushButton:
    button = QPushButton(text)
    button.setCursor(Qt.CursorShape.PointingHandCursor)
    button.setMinimumHeight(38)
    button.setFont(_font(13, QFont.Weight.DemiBold))
    if primary:
        button.setStyleSheet(
            """
            QPushButton { background:#2563EB; color:#FFFFFF; border:none; border-radius:9px; padding:0 20px; }
            QPushButton:hover { background:#1D4ED8; }
            QPushButton:pressed { background:#1E40AF; }
            """
        )
    else:
        button.setStyleSheet(
            """
            QPushButton { background:#FFFFFF; color:#3C566F; border:1px solid #D4DFEA; border-radius:9px; padding:0 18px; }
            QPushButton:hover { background:#F2F6FA; border-color:#B9CADB; }
            QPushButton:pressed { background:#E9F0F6; }
            """
        )
    return button


class QuickStartDialog(QDialog):
    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.setWindowTitle("快速开始")
        self.setModal(True)
        self.setFixedWidth(610)
        self.setStyleSheet("QDialog { background:#FFFFFF; }")
        self.open_topology = False
        root = QVBoxLayout(self)
        root.setContentsMargins(28, 24, 28, 24)
        root.setSpacing(0)

        top = QHBoxLayout()
        top.setSpacing(13)
        top.addWidget(LogoMark(48), 0, Qt.AlignmentFlag.AlignTop)
        title_col = QVBoxLayout()
        title_col.setSpacing(3)
        title_col.addWidget(make_label("欢迎使用 · 离线工作区 v0.4.0", 10.5, "#0D9488", QFont.Weight.Bold))
        title_col.addWidget(make_label("先把拓扑画对，再把过程看清", 23, "#10263D", QFont.Weight.Bold))
        top.addLayout(title_col, 1)
        root.addLayout(top)
        root.addSpacing(14)
        intro = make_label(
            "拓扑编辑已可本地使用；协议推演、报文回放与习题模式也接入了可操作的离线样式样例，等待后端契约替换真实数据。",
            13,
            "#62798F",
            wrap=True,
        )
        root.addWidget(intro)
        root.addSpacing(16)

        steps = QFrame()
        steps.setObjectName("StepsCard")
        steps.setStyleSheet("QFrame#StepsCard { background:#F6F9FC; border:1px solid #E5EDF4; border-radius:12px; }")
        steps_layout = QVBoxLayout(steps)
        steps_layout.setContentsMargins(16, 13, 16, 13)
        steps_layout.setSpacing(0)
        items = [
            ("01", "先载入六节点示例", "从设备库拖入或点击添加设备，移动节点并用空闲端口或自动选口连线。", "#2563EB"),
            ("02", "再看三类离线样式", "协议里对照转发前后；回放里看候选逐条揭示；习题里先答后核对 ICMP / NAT 事件。", "#0D9488"),
            ("03", "保存、导出与复核", "保存拓扑 JSON；路径判定与习题记录也可导出。\n不代替引擎推演或 D07 真实成绩。", "#D97706"),
        ]
        for i, (num, head, body, color) in enumerate(items):
            row = QHBoxLayout()
            row.setSpacing(11)
            badge = QLabel(num)
            badge.setFixedSize(32, 27)
            badge.setAlignment(Qt.AlignmentFlag.AlignCenter)
            badge.setFont(_font(10.5, QFont.Weight.Bold))
            badge.setStyleSheet(f"color:{color}; background:#FFFFFF; border:1px solid #DDE7EF; border-radius:7px;")
            row.addWidget(badge, 0, Qt.AlignmentFlag.AlignTop)
            text_col = QVBoxLayout()
            text_col.setSpacing(2)
            text_col.addWidget(make_label(head, 13.5, "#1B3953", QFont.Weight.DemiBold))
            text_col.addWidget(make_label(body, 12, "#667E95", wrap=True))
            row.addLayout(text_col, 1)
            steps_layout.addLayout(row)
            if i < len(items) - 1:
                steps_layout.addSpacing(11)
        root.addWidget(steps)
        root.addSpacing(14)

        note = QFrame()
        note.setObjectName("WelcomeNote")
        note.setStyleSheet("QFrame#WelcomeNote { background:#FFF8EC; border:1px solid #F9E6C2; border-radius:10px; }")
        note_layout = QHBoxLayout(note)
        note_layout.setContentsMargins(13, 9, 13, 9)
        note_layout.setSpacing(8)
        icon = QLabel()
        icon.setPixmap(svg_pixmap("spark", "#C9830D", 16, 1.8))
        icon.setStyleSheet("background:transparent; border:none;")
        note_layout.addWidget(icon)
        note_layout.addWidget(
            make_label(
                "工程边界：A05–A07 是写死的离线样式，不执行协议算法，不伪造会话、连接或真实判分。",
                11.8,
                "#89620F",
                wrap=True,
            ),
            1,
        )
        root.addWidget(note)
        root.addSpacing(20)

        actions = QHBoxLayout()
        actions.addStretch(1)
        later = _button("先看看工作台")
        later.clicked.connect(self.reject)
        enter = _button("开始编辑拓扑", primary=True)
        enter.clicked.connect(self._accept_open)
        actions.addWidget(later)
        actions.addSpacing(8)
        actions.addWidget(enter)
        root.addLayout(actions)

    def _accept_open(self) -> None:
        self.open_topology = True
        self.accept()


class AboutDialog(QDialog):
    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.setWindowTitle("关于")
        self.setModal(True)
        self.setFixedWidth(540)
        self.setStyleSheet("QDialog { background:#FFFFFF; }")
        root = QVBoxLayout(self)
        root.setContentsMargins(28, 25, 28, 23)
        root.setSpacing(0)

        top = QHBoxLayout()
        top.setSpacing(13)
        top.addWidget(LogoMark(48))
        text_col = QVBoxLayout()
        text_col.setSpacing(4)
        text_col.addWidget(make_label("IP 分组转发与路由过程演示组件", 19, "#11283E", QFont.Weight.Bold))
        text_col.addWidget(make_label("桌面交互界面 · 离线工作区 v0.4.0", 12.3, "#0D9186", QFont.Weight.DemiBold))
        top.addLayout(text_col, 1)
        root.addLayout(top)
        root.addSpacing(15)
        desc = make_label(
            "面向网络层教学的可视化演示组件。A02 / A03 拓扑编辑已可用；A05–A07 提供可交互的离线样式：封装分片、逐跳前后对照、候选揭示、事件回放、ICMP/NAT 对照与样例导出。",
            12.8,
            "#61788E",
            wrap=True,
        )
        root.addWidget(desc)
        root.addSpacing(14)
        info = QFrame()
        info.setObjectName("AboutInfo")
        info.setStyleSheet("QFrame#AboutInfo { background:#F5F8FC; border:1px solid #E4ECF4; border-radius:11px; }")
        info_layout = QVBoxLayout(info)
        info_layout.setContentsMargins(14, 10, 14, 10)
        info_layout.setSpacing(6)
        for key, value in (
            ("界面技术", "Python 3.10  ·  PySide6 6.8.3  ·  Qt 6.8"),
            ("当前阶段", "A02/A03 本地可用；A05–A07 离线样式增强（协议与判分待后端）"),
            ("工程约定", "拓扑本地编辑；协议事件与判定只来源于后端，不在前端重算"),
        ):
            row = QHBoxLayout()
            row.addWidget(make_label(key, 11.8, "#7D91A6"))
            row.addSpacing(14)
            row.addWidget(make_label(value, 11.8, "#314D65", QFont.Weight.Medium), 1)
            info_layout.addLayout(row)
        root.addWidget(info)
        root.addSpacing(19)
        actions = QHBoxLayout()
        actions.addStretch(1)
        close = _button("关闭", primary=True)
        close.clicked.connect(self.accept)
        actions.addWidget(close)
        root.addLayout(actions)
