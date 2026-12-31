"""A06 timeline and playback: an offline, scripted forwarding walkthrough.

Events, route comparison rows and before/after values come from one static
fixture.  Playback only moves a UI cursor; it does not run a protocol engine or
send session/control requests.  The D05/D06 contracts replace this fixture.
"""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

from PySide6.QtCore import Qt, QTimer, Signal
from PySide6.QtGui import QColor, QFont
from PySide6.QtWidgets import (
    QButtonGroup,
    QFileDialog,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QMessageBox,
    QPushButton,
    QSizePolicy,
    QSlider,
    QVBoxLayout,
    QWidget,
)

from . import sample_data as data
from .kit import WorkspaceHeader, button, label, pill, surface_card


class TimelinePage(QWidget):
    statusMessage = Signal(str)

    ACCENT = "#2563EB"
    TINT = "#EAF2FF"
    SPEEDS = (0.5, 1.0, 2.0)

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self._current_seq = 0
        self._speed_index = 1
        self._syncing = False
        self._node_labels: dict[str, QLabel] = {}
        self._event_buttons: list[QPushButton] = []
        self._route_rows: list[QFrame] = []
        self._route_row_labels: list[list[QLabel]] = []
        self._route_progress = 0
        self._timer = QTimer(self)
        self._timer.setInterval(self._interval_ms())
        self._timer.timeout.connect(self._on_tick)
        self._route_timer = QTimer(self)
        self._route_timer.setInterval(120)
        self._route_timer.timeout.connect(self._advance_route_match)
        self._build_ui()
        self._set_seq(0)

    # ------------------------------------------------------------------ UI
    def _build_ui(self) -> None:
        root = QVBoxLayout(self)
        root.setContentsMargins(30, 22, 30, 16)
        root.setSpacing(12)
        root.addWidget(
            WorkspaceHeader(
                "A06 / 时间线与回放",
                "事件时间线 · 沿着证据回放",
                "把候选路由、报文变化与每一步依据放在同一条时间线上；回放只移动查看游标。",
                data.OFFLINE_LABEL,
                accent=self.ACCENT,
                tint=self.TINT,
            )
        )
        middle = QHBoxLayout()
        middle.setSpacing(14)
        left = QVBoxLayout()
        left.setSpacing(11)
        left.addWidget(self._build_route_card())
        left.addWidget(self._build_timeline_card(), 1)
        middle.addLayout(left, 1)
        self.detail = EventDetailPanel()
        self.detail.setFixedWidth(352)
        middle.addWidget(self.detail)
        root.addLayout(middle, 1)
        root.addWidget(self._build_playback_bar())

    def _build_route_card(self) -> QFrame:
        card = surface_card()
        layout = QVBoxLayout(card)
        layout.setContentsMargins(17, 13, 17, 13)
        layout.setSpacing(8)
        top = QHBoxLayout()
        top.setSpacing(8)
        self.route_title = label("最长前缀匹配 · 候选对照", 16.0, "#162D45", QFont.Weight.Bold)
        top.addWidget(self.route_title)
        destination = pill(f"目的 IP  {data.ROUTE_DESTINATION}", "#1D4ED8", "#EAF2FF", px=11.0, padding="4px 9px")
        destination.setToolTip(data.ROUTE_SAMPLE_NOTE)
        top.addWidget(destination)
        top.addStretch(1)
        self.route_progress_badge = pill("等待到达 seq 05", "#61788F", "#F1F5F9", px=10.4, padding="4px 8px")
        self.route_progress_badge.setToolTip("到达 R1 查表事件后逐条展开候选；仅界面演示，不执行算法")
        top.addWidget(self.route_progress_badge)
        layout.addLayout(top)

        header = QFrame()
        header.setObjectName("RouteHeader")
        header.setStyleSheet("QFrame#RouteHeader { background: #10263D; border-radius: 8px; }")
        grid = QGridLayout(header)
        grid.setContentsMargins(12, 6, 10, 6)
        grid.setHorizontalSpacing(7)
        headings = ("候选路由条目", "掩码匹配", "匹配位数", "判定", "下一跳")
        for col, title in enumerate(headings):
            item = label(title, 10.8, "#E7F1FA", QFont.Weight.DemiBold)
            if col in (1, 2, 4):
                item.setAlignment(Qt.AlignmentFlag.AlignCenter)
            grid.addWidget(item, 0, col)
        grid.setColumnStretch(0, 26)
        grid.setColumnStretch(1, 10)
        grid.setColumnStretch(2, 10)
        grid.setColumnStretch(3, 27)
        grid.setColumnStretch(4, 8)
        layout.addWidget(header)
        for i, row in enumerate(data.ROUTE_CANDIDATES):
            item = QFrame()
            item.setObjectName("RouteRow")
            row_layout = QGridLayout(item)
            row_layout.setContentsMargins(12, 4, 10, 4)
            row_layout.setHorizontalSpacing(7)
            labels: list[QLabel] = []
            for col in range(5):
                text = label("", 11.6, "#27445F", QFont.Weight.Medium)
                if col in (1, 2, 4):
                    text.setAlignment(Qt.AlignmentFlag.AlignCenter)
                if col == 0:
                    text.setFont(_mono(11.5, False))
                labels.append(text)
                row_layout.addWidget(text, 0, col)
            for col, stretch in enumerate((26, 10, 10, 27, 8)):
                row_layout.setColumnStretch(col, stretch)
            self._route_rows.append(item)
            self._route_row_labels.append(labels)
            layout.addWidget(item)
        return card

    def _build_timeline_card(self) -> QFrame:
        card = surface_card()
        layout = QVBoxLayout(card)
        layout.setContentsMargins(17, 13, 17, 14)
        layout.setSpacing(9)
        top = QHBoxLayout()
        top.setSpacing(8)
        top.addWidget(label("事件时间线", 16.0, "#162D45", QFont.Weight.Bold))
        self.seq_counter = pill("SEQ 01 / 10", "#1D4ED8", "#EAF2FF", px=10.9, padding="4px 9px")
        top.addWidget(self.seq_counter)
        top.addStretch(1)
        top.addWidget(label("点击事件查看前后状态与依据", 10.9, "#7D91A6"))
        layout.addLayout(top)
        grid = QGridLayout()
        grid.setContentsMargins(0, 0, 0, 0)
        grid.setHorizontalSpacing(7)
        grid.setVerticalSpacing(7)
        self._chip_group = QButtonGroup(self)
        self._chip_group.setExclusive(True)
        for i, event in enumerate(data.TIMELINE_EVENTS):
            chip = QPushButton(f"{event['seq']:02d}   {event['short']}")
            chip.setCheckable(True)
            chip.setCursor(Qt.CursorShape.PointingHandCursor)
            chip_font = QFont("Microsoft YaHei UI")
            chip_font.setPixelSize(12)
            chip_font.setWeight(QFont.Weight.DemiBold)
            chip.setFont(chip_font)
            chip.setMinimumHeight(36)
            chip.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
            chip.setAccessibleName(f"事件 {event['seq']:02d}：{event['title']}")
            chip.clicked.connect(lambda checked=False, index=i: self.select_event(index, by_user=True))
            self._chip_group.addButton(chip)
            self._event_buttons.append(chip)
            grid.addWidget(chip, i // 5, i % 5)
        for col in range(5):
            grid.setColumnStretch(col, 1)
        layout.addLayout(grid)
        hint = QHBoxLayout()
        hint.setSpacing(7)
        hint.addWidget(label("回放说明", 10.9, "#0C7880", QFont.Weight.Bold))
        hint_text = label("PC1 发出的同一报文，经两台路由器逐跳变化；每个事件都绑定固定序号，回放不重排事件。", 11.1, "#637D94", wrap=True)
        hint_text.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)
        hint.addWidget(hint_text, 1)
        layout.addLayout(hint)
        layout.addStretch(1)
        return card

    def _build_playback_bar(self) -> QFrame:
        bar = QFrame()
        bar.setObjectName("PlaybackBar")
        bar.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        bar.setStyleSheet(
            "QFrame#PlaybackBar { background: #FFFFFF; border: 1px solid #DFE7F0; border-radius: 14px; }"
        )
        layout = QHBoxLayout(bar)
        layout.setContentsMargins(16, 9, 18, 9)
        layout.setSpacing(8)
        self.play_button = QPushButton("▶")
        self.play_button.setFixedSize(39, 39)
        self.play_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self.play_button.setToolTip("开始或暂停样式回放")
        self.play_button.setAccessibleName("播放或暂停事件时间线")
        self.play_button.setStyleSheet(
            """
            QPushButton { background:#2563EB; color:#FFFFFF; border:none; border-radius:19px; font-size:14px; font-weight:700; }
            QPushButton:hover { background:#1D4ED8; }
            QPushButton:pressed { background:#1E40AF; }
            """
        )
        self.play_button.clicked.connect(self.toggle_playback)
        layout.addWidget(self.play_button)
        self.next_button = button("下一事件  ›", accent=self.ACCENT, tint=self.TINT)
        self.next_button.setToolTip("暂停自动播放并前进一个事件")
        self.next_button.clicked.connect(self.step_next)
        layout.addWidget(self.next_button)
        self.reset_button = button("↺  重置", accent=self.ACCENT, tint=self.TINT)
        self.reset_button.setToolTip("停止回放并回到 seq 01")
        self.reset_button.clicked.connect(self.reset_playback)
        layout.addWidget(self.reset_button)
        self.speed_button = button("1×", accent=self.ACCENT, tint=self.TINT)
        self.speed_button.setFixedWidth(54)
        self.speed_button.setToolTip("回放倍速：0.5× / 1× / 2×；只影响界面计时")
        self.speed_button.clicked.connect(self.cycle_speed)
        layout.addWidget(self.speed_button)
        self.export_button = button("导出路径与判定", accent="#0D9488", tint="#E8F8F5")
        self.export_button.setToolTip("把当前固定样例的路径、关键事件与查表判定记录导出为 JSON（离线样例）")
        self.export_button.clicked.connect(self._on_export_clicked)
        layout.addWidget(self.export_button)
        layout.addSpacing(8)
        self.slider = QSlider(Qt.Orientation.Horizontal)
        self.slider.setRange(0, len(data.TIMELINE_EVENTS) - 1)
        self.slider.setSingleStep(1)
        self.slider.setPageStep(1)
        self.slider.setCursor(Qt.CursorShape.PointingHandCursor)
        self.slider.setStyleSheet(
            """
            QSlider::groove:horizontal { height: 6px; background: #E4ECF5; border-radius: 3px; }
            QSlider::sub-page:horizontal { background: #4C90F0; border-radius: 3px; }
            QSlider::handle:horizontal {
                background: #2563EB; border: 2px solid #FFFFFF; width: 16px; height: 16px;
                margin: -6px 0; border-radius: 10px;
            }
            QSlider::handle:horizontal:hover { background: #1D4ED8; }
            """
        )
        self.slider.valueChanged.connect(self._on_slider)
        layout.addWidget(self.slider, 1)
        self.seq_label = label("seq 01 / 10", 11.8, "#29445E", QFont.Weight.DemiBold)
        self.seq_label.setMinimumWidth(98)
        self.seq_label.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        layout.addWidget(self.seq_label)
        return bar

    # -------------------------------------------------------------- playback
    @property
    def current_seq(self) -> int:
        return self._current_seq

    @property
    def current_event(self) -> dict:
        return data.TIMELINE_EVENTS[self._current_seq]

    @property
    def is_playing(self) -> bool:
        return self._timer.isActive()

    @property
    def speed_multiplier(self) -> float:
        return self.SPEEDS[self._speed_index]

    @property
    def route_progress(self) -> int:
        """Number of fixed route candidates currently revealed (0..5)."""

        return self._route_progress

    def _set_route_progress(self, count: int) -> None:
        total = len(data.ROUTE_CANDIDATES)
        self._route_progress = max(0, min(total, int(count)))
        self._apply_route_rows()

    def _advance_route_match(self) -> None:
        if self._route_progress >= len(data.ROUTE_CANDIDATES):
            self._route_timer.stop()
            return
        self._set_route_progress(self._route_progress + 1)
        if self._route_progress >= len(data.ROUTE_CANDIDATES):
            self._route_timer.stop()

    def _apply_route_rows(self) -> None:
        """Render the current reveal stage without computing a route decision."""

        total = len(data.ROUTE_CANDIDATES)
        progress = self._route_progress
        final = progress >= total
        if progress == 0:
            badge_text = "等待到达 seq 05"
            badge_style = "color:#61788F; background:#F1F5F9; border:1px solid transparent;"
        elif not final:
            badge_text = f"逐条比较中 {progress} / {total}"
            badge_style = "color:#1D4ED8; background:#EAF2FF; border:1px solid #BFDBFE;"
        else:
            badge_text = "逐条比较 · 5 / 5 完成"
            badge_style = "color:#08735C; background:#EAF9F4; border:1px solid #A7E3D4;"
        self.route_progress_badge.setText(badge_text)
        self.route_progress_badge.setStyleSheet(
            badge_style + " border-radius:8px; padding:4px 8px; font-weight:600;"
        )
        for i, (frame, labels, row) in enumerate(
            zip(self._route_rows, self._route_row_labels, data.ROUTE_CANDIDATES)
        ):
            revealed = i < progress
            winner_final = bool(row["winner"]) and final
            if not revealed:
                frame.setStyleSheet(
                    "QFrame#RouteRow { background:#FBFCFE; border:1px solid #EDF2F7; border-radius:7px; }"
                )
                texts = ("· 等待比较" if i == 0 and progress == 0 else "· 待比较", "—", "—", "待比较", "—")
                for text_label, value in zip(labels, texts):
                    text_label.setText(value)
                    text_label.setStyleSheet("color:#9BACBD; background:transparent;")
                labels[0].setFont(_mono(10.8, False))
                for col in (1, 2, 3, 4):
                    labels[col].setFont(_ui(10.8, False))
                continue
            leader_interim = bool(row["winner"]) and not final
            bg = "#EAF9F4" if winner_final else ("#F7F9FC" if i % 2 == 0 else "#FFFFFF")
            if leader_interim:
                bg = "#EFF6FF"
            border = "#7AD9C2" if winner_final else ("#BFDBFE" if leader_interim else "transparent")
            frame.setStyleSheet(
                f"QFrame#RouteRow {{ background:{bg}; border:1px solid {border}; border-radius:7px; }}"
            )
            verdict = "暂列最长 · 待比较" if leader_interim else row["verdict"]
            next_hop = "待定" if leader_interim else row["next"]
            values = (row["network"], row["mask"], row["bits"], verdict, next_hop)
            main_color = "#086A59" if winner_final else ("#1D4ED8" if leader_interim else "#27445F")
            for col, (text_label, value) in enumerate(zip(labels, values)):
                text_label.setText(str(value))
                color = main_color if col != 1 else ("#059669" if row["mask"] == "✓" else "#B45309")
                text_label.setStyleSheet(f"color:{color}; background:transparent;")
            labels[0].setFont(_mono(11.5, winner_final))
            for col in (1, 2, 3, 4):
                labels[col].setFont(_ui(11.6, winner_final))

    def export_evidence(self, path: str | Path) -> Path:
        """Write the visible offline path/decision record, never an engine result."""

        target = Path(path).expanduser()
        if target.suffix.lower() != ".json":
            target = target.with_suffix(".json")
        target.parent.mkdir(parents=True, exist_ok=True)
        payload = {
            "export_type": "a06_offline_path_decision_sample",
            "is_real_engine_output": False,
            "is_capture": False,
            "backend": "B05/D05/D06 尚未接入；本记录不是真实引擎或抓包数据",
            "notice": "A06 离线路径与判定记录；所有路由、TTL 与事件均为固定教学样例。",
            "exported_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "selected_event_seq": self.current_seq + 1,
            "selected_event": dict(self.current_event),
            "path": list(data.PATH_NODES),
            "route_decision": {
                "device": "R1",
                "destination_ip": data.ROUTE_DESTINATION,
                "lookup_event_seq": 5,
                "winner": "192.168.3.0/24",
                "next_hop": "R2",
                "next_hop_ip": "10.0.0.2",
                "policy": "固定样例：最长前缀匹配；不执行算法",
                "candidates": [dict(row) for row in data.ROUTE_CANDIDATES],
            },
            "events": [
                {**event, "key_evidence": event["seq"] in {4, 5, 7, 8}}
                for event in data.TIMELINE_EVENTS
            ],
        }
        target.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
        return target

    def _on_export_clicked(self) -> None:
        default_dir = Path.home() / "Documents"
        default_name = str(default_dir / "A06_离线路径与判定记录.json")
        filename, _ = QFileDialog.getSaveFileName(
            self, "导出路径与判定记录（离线样例）", default_name, "JSON 文件 (*.json)"
        )
        if not filename:
            return
        try:
            target = self.export_evidence(filename)
        except OSError as exc:
            self.statusMessage.emit("●  路径与判定记录导出失败  ·  请检查目录写入权限")
            QMessageBox.critical(self, "导出失败", f"无法写入所选位置：\n{exc}")
            return
        self.statusMessage.emit(f"●  已导出离线路径与判定记录  ·  {target.name}  ·  非真实引擎或抓包结果")
        QMessageBox.information(
            self,
            "离线记录已导出",
            f"已保存到：\n{target}\n\n内容包括：转发路径、5 条示例候选、10 个固定事件及关键查表/TTL 判定。\n这些是离线教学样例，不是真实引擎或抓包结果。",
        )

    def _interval_ms(self) -> int:
        return int(round(900 / self.speed_multiplier))

    def select_event(self, index: int, *, by_user: bool = False) -> None:
        if not (0 <= index < len(data.TIMELINE_EVENTS)):
            return
        if by_user:
            self._pause()
        self._set_seq(index)
        if by_user:
            self.statusMessage.emit(
                f"●  回放游标：seq {index + 1:02d} {self.current_event['title']}  ·  静态样例，不改变后台状态"
            )

    def toggle_playback(self) -> None:
        if self._timer.isActive():
            self._pause()
            self.statusMessage.emit("●  样式回放已暂停  ·  游标停留在当前事件")
            return
        if self._current_seq == len(data.TIMELINE_EVENTS) - 1:
            self._set_seq(0)
        self._timer.start(self._interval_ms())
        self.play_button.setText("Ⅱ")
        self.play_button.setToolTip("暂停样式回放")
        self.statusMessage.emit("●  正在播放离线样式样例  ·  只移动界面游标，不发送控制请求")

    def _pause(self) -> None:
        if self._timer.isActive():
            self._timer.stop()
        self.play_button.setText("▶")
        self.play_button.setToolTip("开始或暂停样式回放")

    def _on_tick(self) -> None:
        if self._current_seq >= len(data.TIMELINE_EVENTS) - 1:
            self._pause()
            return
        self._set_seq(self._current_seq + 1)
        if self._current_seq == len(data.TIMELINE_EVENTS) - 1:
            self._pause()

    def step_next(self) -> None:
        self._pause()
        if self._current_seq < len(data.TIMELINE_EVENTS) - 1:
            self._set_seq(self._current_seq + 1)
            self.statusMessage.emit(f"●  单步查看：seq {self._current_seq + 1:02d} {self.current_event['short']}")
        else:
            self.statusMessage.emit("●  已到达最后一个样式事件  ·  可重置或播放重看")

    def reset_playback(self) -> None:
        self._pause()
        self._set_seq(0)
        self.statusMessage.emit("●  已重置回放游标到 seq 01  ·  未重启任何引擎会话")

    def cycle_speed(self) -> None:
        self._speed_index = (self._speed_index + 1) % len(self.SPEEDS)
        speed = self.speed_multiplier
        self.speed_button.setText(f"{speed:g}×")
        if self._timer.isActive():
            self._timer.setInterval(self._interval_ms())
        self.statusMessage.emit(f"●  回放倍速 {speed:g}×  ·  仅影响界面播放节奏，不改变样例事件")

    def _on_slider(self, value: int) -> None:
        if self._syncing:
            return
        self._pause()
        self._set_seq(value)
        self.statusMessage.emit(f"●  拖动游标至 seq {value + 1:02d}  ·  仅改变当前查看事件")

    def _set_seq(self, seq: int) -> None:
        index = max(0, min(len(data.TIMELINE_EVENTS) - 1, int(seq)))
        self._current_seq = index
        event = self.current_event
        self._syncing = True
        self.slider.setValue(index)
        self._syncing = False
        self.seq_label.setText(f"seq {index + 1:02d} / {len(data.TIMELINE_EVENTS)}")
        self.seq_counter.setText(f"SEQ {index + 1:02d} / {len(data.TIMELINE_EVENTS)}")
        for i, chip in enumerate(self._event_buttons):
            event_tone = data.TIMELINE_EVENTS[i]["tone"]
            if i == index:
                chip.setChecked(True)
                bg, fg, border, weight = event_tone, "#FFFFFF", event_tone, "700"
            elif i < index:
                bg, fg, border, weight = "#EEF4FB", "#3E5D79", "#D8E4F0", "500"
                chip.setChecked(False)
            else:
                bg, fg, border, weight = "#F7F9FC", "#7A8FA4", "#E4EAF2", "500"
                chip.setChecked(False)
            chip.setStyleSheet(
                f"""
                QPushButton {{
                    background: {bg}; color: {fg}; border: 1px solid {border}; border-radius: 8px;
                    padding: 5px 4px; font-weight: {weight};
                }}
                QPushButton:hover {{ border-color: {event_tone}; color: {event_tone}; }}
                QPushButton:checked {{ background: {event_tone}; color: #FFFFFF; border-color: {event_tone}; }}
                """
            )
        self.detail.show_event(event)
        self.next_button.setEnabled(index < len(data.TIMELINE_EVENTS) - 1)
        if index == 4:
            self._route_timer.stop()
            self._set_route_progress(1)
            self._route_timer.start(120)
        elif index > 4:
            self._route_timer.stop()
            self._set_route_progress(len(data.ROUTE_CANDIDATES))
        else:
            self._route_timer.stop()
            self._set_route_progress(0)

    def hideEvent(self, event) -> None:  # noqa: N802
        self._pause()
        if self._route_timer.isActive():
            self._route_timer.stop()
        if self._current_seq == 4:
            self._set_route_progress(len(data.ROUTE_CANDIDATES))
        super().hideEvent(event)


class EventDetailPanel(QFrame):
    """Dark evidence card that updates with the selected fixture event."""

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.setObjectName("EventDetail")
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        self.setStyleSheet(
            "QFrame#EventDetail { background: #0E2238; border: 1px solid #1E3B55; border-radius: 15px; }"
        )
        layout = QVBoxLayout(self)
        layout.setContentsMargins(21, 17, 21, 16)
        layout.setSpacing(0)
        head = QHBoxLayout()
        head.setContentsMargins(0, 0, 0, 0)
        head.addWidget(label("当前事件", 11.4, "#8FC7FF", QFont.Weight.Bold))
        head.addStretch(1)
        self.seq_badge = label("SEQ 01 / 10", 10.8, "#D5E7FA", QFont.Weight.DemiBold)
        self.seq_badge.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.seq_badge.setStyleSheet(
            "color:#D5E7FA; background:rgba(255,255,255,0.10); border:1px solid rgba(255,255,255,0.13);"
            " border-radius:8px; padding:4px 9px;"
        )
        head.addWidget(self.seq_badge)
        layout.addLayout(head)
        layout.addSpacing(12)

        path = QHBoxLayout()
        path.setContentsMargins(0, 0, 0, 0)
        path.setSpacing(4)
        self._node_labels: dict[str, QLabel] = {}
        for i, node in enumerate(data.PATH_NODES):
            item = QLabel(node)
            item.setAlignment(Qt.AlignmentFlag.AlignCenter)
            item.setFont(_ui(10.2, True))
            self._node_labels[node] = item
            path.addWidget(item)
            if i < len(data.PATH_NODES) - 1:
                arrow = label("→", 10.8, "#607F9A", QFont.Weight.DemiBold)
                arrow.setAlignment(Qt.AlignmentFlag.AlignCenter)
                path.addWidget(arrow)
        path.addStretch(1)
        layout.addLayout(path)
        layout.addSpacing(15)

        self.title_label = label("", 20.0, "#FFFFFF", QFont.Weight.Bold, wrap=True)
        self.title_label.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)
        layout.addWidget(self.title_label)
        layout.addSpacing(8)
        self.desc_label = label("", 12.3, "#B8CDE1", wrap=True)
        self.desc_label.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)
        layout.addWidget(self.desc_label)
        layout.addSpacing(15)

        state_row = QHBoxLayout()
        state_row.setContentsMargins(0, 0, 0, 0)
        state_row.setSpacing(8)
        before_box, self.before_label = self._state_box("改变前", "#8EBDD9")
        after_box, self.after_label = self._state_box("改变后", "#82E6D2")
        state_row.addWidget(before_box, 1)
        arrow_mid = label("→", 15.0, "#7795B0", QFont.Weight.Bold)
        arrow_mid.setAlignment(Qt.AlignmentFlag.AlignCenter)
        state_row.addWidget(arrow_mid)
        state_row.addWidget(after_box, 1)
        layout.addLayout(state_row)
        layout.addSpacing(15)

        self.evidence_kicker = label("判定依据 / 静态说明", 11.0, "#8FC7FF", QFont.Weight.Bold)
        layout.addWidget(self.evidence_kicker)
        layout.addSpacing(6)
        self.evidence_box = QFrame()
        self.evidence_box.setObjectName("EvidenceBox")
        evidence_layout = QHBoxLayout(self.evidence_box)
        evidence_layout.setContentsMargins(11, 9, 11, 9)
        self.evidence_bar = QFrame()
        self.evidence_bar.setFixedWidth(3)
        evidence_layout.addWidget(self.evidence_bar)
        self.evidence_label = label("", 12.0, "#C6D8E9", wrap=True)
        self.evidence_label.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)
        evidence_layout.addWidget(self.evidence_label, 1)
        layout.addWidget(self.evidence_box)
        layout.addStretch(1)
        layout.addSpacing(10)
        note = QHBoxLayout()
        note.setContentsMargins(0, 0, 0, 0)
        note.setSpacing(6)
        note.addWidget(label("●", 8.5, "#F3B45A"))
        note.addWidget(label("离线样式回放 · 不读取会话、不发送控制请求", 10.5, "#91ADC5"), 1)
        layout.addLayout(note)

    @staticmethod
    def _state_box(caption: str, caption_color: str) -> tuple[QFrame, QLabel]:
        box = QFrame()
        box.setObjectName("StateBox")
        box.setStyleSheet(
            "QFrame#StateBox { background: rgba(255,255,255,0.06); border: 1px solid rgba(255,255,255,0.10);"
            " border-radius: 10px; }"
        )
        box_layout = QVBoxLayout(box)
        box_layout.setContentsMargins(10, 8, 10, 9)
        box_layout.setSpacing(4)
        box_layout.addWidget(label(caption, 10.3, caption_color, QFont.Weight.DemiBold))
        value = label("", 13.0, "#F2F8FD", QFont.Weight.Bold, wrap=True)
        value.setMinimumHeight(36)
        value.setAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignTop)
        box_layout.addWidget(value)
        return box, value

    def show_event(self, event: dict) -> None:
        tone = event["tone"]
        self.seq_badge.setText(f"SEQ {event['seq']:02d} / {len(data.TIMELINE_EVENTS)}")
        self.title_label.setText(event["title"])
        self.desc_label.setText(event["detail"])
        self.before_label.setText(event["before"])
        self.after_label.setText(event["after"])
        self.evidence_label.setText(event["evidence"])
        self.evidence_kicker.setStyleSheet(f"color:{tone}; background:transparent;")
        self.evidence_bar.setStyleSheet(f"background:{tone}; border-radius:1px;")
        self.evidence_box.setStyleSheet(
            "QFrame#EvidenceBox { background: rgba(255,255,255,0.055); border-radius:9px; }"
        )
        for node, item in self._node_labels.items():
            if node == event["node"]:
                item.setStyleSheet(
                    f"color:#FFFFFF; background:{tone}; border-radius:7px; padding:3px 6px; font-weight:700;"
                )
            else:
                item.setStyleSheet("color:#9EBBD3; background:transparent; padding:3px 6px;")
        # Keep the main title readable even for bright event accents on navy.
        self.title_label.setStyleSheet("color:#FFFFFF; background:transparent;")


def _ui(px: float, bold: bool = False) -> QFont:
    font = QFont("Microsoft YaHei UI")
    font.setPixelSize(int(round(px)))
    font.setWeight(QFont.Weight.Bold if bold else QFont.Weight.Normal)
    return font


def _mono(px: float, bold: bool = False) -> QFont:
    font = QFont("Cascadia Mono")
    font.setStyleHint(QFont.StyleHint.Monospace)
    font.setPixelSize(int(round(px)))
    font.setWeight(QFont.Weight.Bold if bold else QFont.Weight.Medium)
    return font
