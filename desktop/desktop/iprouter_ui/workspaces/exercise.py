"""A07 exercise experience: interactive, explicitly-offline answer samples.

Only UI flow is implemented here: choosing, submitting, resetting, seeing a
static explanation and exporting the local sample record.  No D07 grading or
storage service is called; scores are fixture feedback, never real grades.
"""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

from PySide6.QtCore import QTimer, Qt, Signal
from PySide6.QtGui import QFont
from PySide6.QtWidgets import (
    QButtonGroup,
    QFileDialog,
    QFrame,
    QHBoxLayout,
    QLabel,
    QMessageBox,
    QPushButton,
    QScrollArea,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)

from . import sample_data as data
from .kit import WorkspaceHeader, button, divider, label, pill, surface_card


class ExercisePage(QWidget):
    statusMessage = Signal(str)

    ACCENT = "#7C3AED"
    TINT = "#F1EBFF"
    LETTERS = "ABCD"

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self._current = 0
        self._answers: dict[str, int | None] = {q["id"]: None for q in data.QUESTION_BANK}
        self._submitted: set[str] = set()
        self._records: list[dict] = []
        self._anomaly_shown: str | None = None
        self._build_ui()
        self._sync_question_buttons()
        self._update_question_view()
        self._update_feedback(None)
        self._update_records_summary()

    # ------------------------------------------------------------------ UI
    def _build_ui(self) -> None:
        root = QVBoxLayout(self)
        root.setContentsMargins(30, 22, 30, 16)
        root.setSpacing(12)
        root.addWidget(
            WorkspaceHeader(
                "A07 / 习题与导出",
                "习题模式 · 先作答，再核对依据",
                "用固定题样验证选择、提交、反馈与记录导出流程；真实判分与成绩库由 D07 接入。",
                "离线样式样例 · D07 未接入",
                accent=self.ACCENT,
                tint=self.TINT,
            )
        )
        body = QHBoxLayout()
        body.setSpacing(14)
        self.question_panel = self._build_question_panel()
        self.question_panel.setFixedWidth(239)
        body.addWidget(self.question_panel)
        right = QVBoxLayout()
        right.setSpacing(11)
        right.addWidget(self._build_question_card(), 1)
        self.feedback_card = self._build_feedback_card()
        right.addWidget(self.feedback_card)
        body.addLayout(right, 1)
        root.addLayout(body, 1)

    def _build_question_panel(self) -> QFrame:
        card = surface_card()
        layout = QVBoxLayout(card)
        layout.setContentsMargins(15, 16, 15, 15)
        layout.setSpacing(0)
        head = QHBoxLayout()
        head.setSpacing(6)
        head.addWidget(label("题目列表", 16.0, "#162D45", QFont.Weight.Bold))
        head.addStretch(1)
        head.addWidget(pill(f"{len(data.QUESTION_BANK)} 题", "#6D28D9", "#F1EBFF", px=10.6, padding="4px 8px"))
        layout.addLayout(head)
        layout.addSpacing(5)
        layout.addWidget(label("一组离线练习题，覆盖分片、TTL、ICMP 与 NAT 回程。", 11.0, "#74899E", wrap=True))
        layout.addSpacing(12)
        self._question_group = QButtonGroup(self)
        self._question_group.setExclusive(True)
        self.question_buttons: list[QPushButton] = []
        for i, q in enumerate(data.QUESTION_BANK):
            btn = QPushButton()
            btn.setCheckable(True)
            btn.setCursor(Qt.CursorShape.PointingHandCursor)
            btn.setFixedHeight(59)
            btn.setFont(_ui(12.1))
            btn.setAccessibleName(f"切换到题目 {q['id']}，{q['topic']}")
            btn.clicked.connect(lambda checked=False, index=i: self.select_question(index))
            self._question_group.addButton(btn)
            self.question_buttons.append(btn)
            layout.addWidget(btn)
            layout.addSpacing(7)
        layout.addStretch(1)
        layout.addWidget(divider())
        layout.addSpacing(11)
        self.progress_label = label("尚无练习记录", 10.8, "#607C94", QFont.Weight.DemiBold)
        layout.addWidget(self.progress_label)
        layout.addSpacing(4)
        self.last_label = label("提交后才生成记录；不会写入真实成绩。", 10.5, "#8194A8", wrap=True)
        layout.addWidget(self.last_label)
        layout.addSpacing(10)
        self.export_button = button("⇩  导出练习记录", accent=self.ACCENT, tint=self.TINT)
        self.export_button.setEnabled(False)
        self.export_button.setToolTip("提交任一题后，可将本次离线样式记录导出为 JSON")
        self.export_button.clicked.connect(self._on_export_clicked)
        layout.addWidget(self.export_button)
        return card

    def _build_question_card(self) -> QFrame:
        card = surface_card()
        layout = QVBoxLayout(card)
        layout.setContentsMargins(23, 18, 23, 17)
        layout.setSpacing(0)
        meta = QHBoxLayout()
        meta.setSpacing(7)
        self.qid_badge = label("Q01", 11.4, "#FFFFFF", QFont.Weight.Bold)
        self.qid_badge.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.qid_badge.setMinimumWidth(42)
        meta.addWidget(self.qid_badge)
        self.topic_badge = pill("IP 分片", "#0D9488", "#E8F8F5", px=10.8, padding="4px 9px")
        meta.addWidget(self.topic_badge)
        self.difficulty_badge = pill("难度 · 中等", "#586E84", "#F2F6FA", px=10.8, padding="4px 9px")
        meta.addWidget(self.difficulty_badge)
        meta.addStretch(1)
        self.position_label = label(f"QUESTION 01 / {len(data.QUESTION_BANK):02d}", 10.6, "#7C91A6", QFont.Weight.DemiBold)
        meta.addWidget(self.position_label)
        layout.addLayout(meta)
        layout.addSpacing(12)
        self.stem_label = label("", 17.4, "#152C43", QFont.Weight.Bold, wrap=True)
        self.stem_label.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)
        layout.addWidget(self.stem_label)
        layout.addSpacing(4)
        layout.addWidget(label("选择一个选项；提交前不展示正确项与解析。", 11.2, "#7B8FA3"))
        layout.addSpacing(8)
        self._option_group = QButtonGroup(self)
        self._option_group.setExclusive(True)
        self.option_buttons: list[QPushButton] = []
        for i in range(4):
            opt = QPushButton()
            opt.setObjectName("OptionButton")
            opt.setCheckable(True)
            opt.setCursor(Qt.CursorShape.PointingHandCursor)
            opt.setMinimumHeight(42)
            opt.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
            opt.clicked.connect(lambda checked=False, index=i: self._on_option(index))
            self._option_group.addButton(opt)
            self.option_buttons.append(opt)
            layout.addWidget(opt)
            if i < 3:
                layout.addSpacing(7)
        layout.addSpacing(10)
        self.anomaly_card = self._build_anomaly_card()
        layout.addWidget(self.anomaly_card)
        layout.addSpacing(11)
        footer = QHBoxLayout()
        footer.setSpacing(8)
        self.answer_state = label("尚未选择", 11.5, "#7B8FA3", QFont.Weight.Medium)
        footer.addWidget(self.answer_state)
        footer.addStretch(1)
        self.reset_button = button("重置本题", accent=self.ACCENT, tint=self.TINT)
        self.reset_button.clicked.connect(self.reset_current)
        footer.addWidget(self.reset_button)
        self.submit_button = button("提交并核对  →", accent=self.ACCENT, tint=self.TINT, kind="primary")
        self.submit_button.setEnabled(False)
        self.submit_button.clicked.connect(self.submit_answer)
        footer.addWidget(self.submit_button)
        layout.addStretch(1)
        layout.addLayout(footer)
        return card

    def _build_anomaly_card(self) -> QFrame:
        """Compact event spotlight; values stay hidden until this item is submitted."""

        card = QFrame()
        card.setObjectName("AnomalyCard")
        card.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        card.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)
        layout = QVBoxLayout(card)
        layout.setContentsMargins(13, 8, 13, 9)
        layout.setSpacing(5)
        head = QHBoxLayout()
        head.setSpacing(7)
        self.anomaly_eyebrow = label("关联异常事件", 10.6, "#53677B", QFont.Weight.Bold)
        head.addWidget(self.anomaly_eyebrow)
        self.anomaly_badge = pill("ICMP 差错", "#9A4B07", "#FFFFFF", px=10.4, padding="3px 8px")
        head.addWidget(self.anomaly_badge)
        head.addStretch(1)
        self.anomaly_state = label("提交后展开", 10.4, "#6B7E91", QFont.Weight.DemiBold)
        head.addWidget(self.anomaly_state)
        layout.addLayout(head)

        self.anomaly_flow = QWidget()
        self.anomaly_flow.setStyleSheet("background: transparent;")
        flow = QHBoxLayout(self.anomaly_flow)
        flow.setContentsMargins(0, 1, 0, 0)
        flow.setSpacing(11)
        before_col = QVBoxLayout()
        before_col.setSpacing(1)
        self.anomaly_before_caption = label("命中条件", 10.0, "#6A7D8F", QFont.Weight.DemiBold)
        self.anomaly_before = label("", 11.5, "#435D75", QFont.Weight.Bold, wrap=True)
        before_col.addWidget(self.anomaly_before_caption)
        before_col.addWidget(self.anomaly_before)
        flow.addLayout(before_col, 1)
        self.anomaly_arrow = label("→", 20.0, "#D97706", QFont.Weight.Bold)
        self.anomaly_arrow.setAlignment(Qt.AlignmentFlag.AlignCenter)
        flow.addWidget(self.anomaly_arrow, 0, Qt.AlignmentFlag.AlignVCenter)
        after_col = QVBoxLayout()
        after_col.setSpacing(1)
        self.anomaly_after_caption = label("标准处置", 10.0, "#6A7D8F", QFont.Weight.DemiBold)
        self.anomaly_after = label("", 11.5, "#9A4B07", QFont.Weight.Bold, wrap=True)
        after_col.addWidget(self.anomaly_after_caption)
        after_col.addWidget(self.anomaly_after)
        flow.addLayout(after_col, 1)
        layout.addWidget(self.anomaly_flow)

        self.anomaly_note = label("", 10.7, "#5E5547", wrap=True)
        self.anomaly_note.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)
        layout.addWidget(self.anomaly_note)
        return card

    def _build_feedback_card(self) -> QFrame:
        card = QFrame()
        card.setObjectName("FeedbackCard")
        card.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        card.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)
        layout = QVBoxLayout(card)
        layout.setContentsMargins(19, 13, 19, 12)
        layout.setSpacing(0)
        head = QHBoxLayout()
        head.setSpacing(10)
        self.feedback_icon = QLabel("?")
        self.feedback_icon.setFixedSize(34, 34)
        self.feedback_icon.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.feedback_icon.setFont(_ui(17, True))
        head.addWidget(self.feedback_icon)
        title_col = QVBoxLayout()
        title_col.setSpacing(0)
        self.feedback_title = label("等待作答", 15.0, "#35536E", QFont.Weight.Bold)
        self.feedback_subtitle = label("提交后在这里查看样例反馈与判定依据", 10.9, "#7F94A8")
        title_col.addWidget(self.feedback_title)
        title_col.addWidget(self.feedback_subtitle)
        head.addLayout(title_col)
        head.addStretch(1)
        self.feedback_score = label("等待提交", 11.0, "#5F768C", QFont.Weight.DemiBold)
        self.feedback_score.setAlignment(Qt.AlignmentFlag.AlignCenter)
        head.addWidget(self.feedback_score, 0, Qt.AlignmentFlag.AlignTop)
        layout.addLayout(head)
        layout.addSpacing(7)
        self.feedback_text = label("", 12.2, "#4E687F", QFont.Weight.Medium, wrap=True)
        self.feedback_text.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)
        layout.addWidget(self.feedback_text)
        self.feedback_explain = label("", 11.8, "#405A72", wrap=True)
        self.feedback_explain.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)
        layout.addSpacing(5)
        layout.addWidget(self.feedback_explain)
        self.tag_container = QWidget()
        self.tag_container.setStyleSheet("background: transparent;")
        self._tags_layout = QHBoxLayout(self.tag_container)
        self._tags_layout.setContentsMargins(0, 7, 0, 0)
        self._tags_layout.setSpacing(7)
        layout.addWidget(self.tag_container)
        layout.addSpacing(6)
        self.disclaimer_label = label(data.EXERCISE_DISCLAIMER, 10.3, "#8697A8")
        layout.addWidget(self.disclaimer_label)
        return card

    # --------------------------------------------------------------- helpers
    @property
    def current_question(self) -> dict:
        return data.QUESTION_BANK[self._current]

    @property
    def records(self) -> list[dict]:
        return list(self._records)

    @property
    def anomaly_event_id(self) -> str | None:
        """Q03/Q04 only while its static event spotlight is unlocked."""

        return self._anomaly_shown

    def _current_choice(self) -> int | None:
        return self._answers[self.current_question["id"]]

    def _ui_tone(self, q: dict) -> tuple[str, str]:
        return q["tone"], q["tint"]

    def _sync_question_buttons(self) -> None:
        for i, btn in enumerate(self.question_buttons):
            q = data.QUESTION_BANK[i]
            done = q["id"] in self._submitted
            state = "✓  " if done else "    "
            btn.setText(f"{state}{q['id']}   {q['topic']}\n      {q['difficulty']} · {q['points']} 分 / 样式题")
            btn.setChecked(i == self._current)
            accent = self.ACCENT
            tone, tint = self._ui_tone(q)
            if i == self._current:
                btn.setStyleSheet(
                    f"""
                    QPushButton {{
                        text-align:left; padding:8px 11px; border-radius:10px;
                        background:{tint}; color:#2E185E; border:2px solid {accent}; font-weight:700;
                    }}
                    """
                )
            else:
                btn.setStyleSheet(
                    f"""
                    QPushButton {{
                        text-align:left; padding:8px 11px; border-radius:10px;
                        background:#FFFFFF; color:#36516B; border:1px solid #E0E9F1; font-weight:500;
                    }}
                    QPushButton:hover {{ background:{tint}; border-color:{tone}; color:#253D55; }}
                    QPushButton:checked {{ background:{tint}; border:2px solid {accent}; color:#2E185E; font-weight:700; }}
                    """
                )

    def _sync_options(self) -> None:
        q = self.current_question
        choice = self._answers[q["id"]]
        self._option_group.setExclusive(False)
        for i, btn in enumerate(self.option_buttons):
            btn.setChecked(i == choice)
        self._option_group.setExclusive(True)
        for i, btn in enumerate(self.option_buttons):
            btn.setText(f"{self.LETTERS[i]}      {q['options'][i]}")
            btn.setAccessibleName(f"选项 {self.LETTERS[i]}：{q['options'][i]}")
            btn.setFont(_ui(12.6))
            btn.setStyleSheet(
                f"""
                QPushButton#OptionButton {{
                    text-align:left; padding:9px 15px; border-radius:10px;
                    background:#FFFFFF; color:#294158; border:1px solid #DDE7F0; font-weight:500;
                }}
                QPushButton#OptionButton:hover {{ border-color:{q['tone']}; background:{q['tint']}; }}
                QPushButton#OptionButton:checked {{
                    background:{q['tint']}; color:#241B5C; border:2px solid {self.ACCENT}; font-weight:700;
                }}
                QPushButton#OptionButton:focus {{ border-color:{self.ACCENT}; }}
                """
            )
            btn.setCursor(Qt.CursorShape.PointingHandCursor)
        submitted = q["id"] in self._submitted
        if submitted:
            self.answer_state.setText("已提交 · 查看下方样例反馈")
            self.answer_state.setStyleSheet("color:#0B7A67; background:transparent;")
        elif choice is None:
            self.answer_state.setText("尚未选择")
            self.answer_state.setStyleSheet("color:#7B8FA3; background:transparent;")
        else:
            self.answer_state.setText(f"已选择 {self.LETTERS[choice]}")
            self.answer_state.setStyleSheet(f"color:{q['tone']}; background:transparent;")
        self.submit_button.setEnabled(choice is not None and not submitted)
        self.submit_button.setText("已提交 · 查看反馈" if submitted else "提交并核对  →")

    def _update_question_view(self) -> None:
        q = self.current_question
        tone, tint = self._ui_tone(q)
        self.qid_badge.setText(q["id"])
        self.qid_badge.setStyleSheet(
            f"color:#FFFFFF; background:{tone}; border-radius:8px; padding:5px 9px; font-weight:700;"
        )
        self.topic_badge.setText(q["topic"])
        self.topic_badge.setStyleSheet(
            f"color:{tone}; background:{tint}; border:1px solid transparent; border-radius:9px; padding:5px 9px;"
        )
        self.difficulty_badge.setText(f"难度 · {q['difficulty']}   |   {q['points']} 分（样例）")
        self.position_label.setText(f"QUESTION {self._current + 1:02d} / {len(data.QUESTION_BANK):02d}")
        self.stem_label.setText(q["stem"])
        self._sync_options()
        submitted = q["id"] in self._submitted
        choice = self._answers[q["id"]]
        if submitted:
            correct = choice == q["answer"]
            self._update_feedback(correct)
        else:
            self._update_feedback(None)

    # --------------------------------------------------------------- actions
    def select_question(self, index: int) -> None:
        if not (0 <= index < len(data.QUESTION_BANK)):
            return
        self._current = index
        self._sync_question_buttons()
        self._update_question_view()
        host = self._scroll_host()
        if host is not None:
            host.verticalScrollBar().setValue(0)
        self.statusMessage.emit(
            f"●  习题样式 · 已切换至 {self.current_question['id']} {self.current_question['topic']}  ·  离线题样"
        )

    def _on_option(self, index: int) -> None:
        q = self.current_question
        if q["id"] in self._submitted:
            self._sync_options()
            self.statusMessage.emit("●  本题已提交  ·  可先重置本题，再重新作答")
            return
        self._answers[q["id"]] = index
        self._sync_options()
        self.statusMessage.emit(f"●  已选择 {self.LETTERS[index]}  ·  点击“提交并核对”查看样例反馈")

    def submit_answer(self) -> None:
        q = self.current_question
        choice = self._answers[q["id"]]
        if choice is None or q["id"] in self._submitted:
            return
        correct = choice == q["answer"]
        self._submitted.add(q["id"])
        stamp = datetime.now(timezone.utc).isoformat(timespec="seconds")
        self._records.append(
            {
                "question_id": q["id"],
                "topic": q["topic"],
                "selected": self.LETTERS[choice],
                "selected_text": q["options"][choice],
                "correct_answer": self.LETTERS[q["answer"]],
                "correct": correct,
                "points_awarded_sample": q["points"] if correct else 0,
                "points_possible": q["points"],
                "submitted_at": stamp,
                "real_grade": False,
                "backend": "D07 not connected",
            }
        )
        self._sync_question_buttons()
        self._sync_options()
        self._update_feedback(correct)
        self._update_records_summary()
        self._reveal_feedback()
        verdict = "回答正确" if correct else "需要再想一想"
        self.statusMessage.emit(f"●  {q['id']} 离线样例反馈：{verdict}  ·  不是后端真实判分")

    def _scroll_host(self) -> QScrollArea | None:
        parent = self.parentWidget()
        while parent is not None and not isinstance(parent, QScrollArea):
            parent = parent.parentWidget()
        return parent

    def _reveal_feedback(self) -> None:
        """Bring the feedback/evidence card into view after an explicit submit."""

        parent = self._scroll_host()
        if parent is None:
            return
        QTimer.singleShot(0, lambda: parent.ensureWidgetVisible(self.feedback_card, 0, 18))

    def reset_current(self) -> None:
        q = self.current_question
        self._answers[q["id"]] = None
        self._submitted.discard(q["id"])
        self._sync_question_buttons()
        self._sync_options()
        self._update_feedback(None)
        self.statusMessage.emit(f"●  已重置 {q['id']} 的作答与反馈  ·  历史导出记录保留")

    def _update_feedback(self, correct: bool | None) -> None:
        q = self.current_question
        choice = self._answers[q["id"]]
        self._sync_anomaly_event()
        self._clear_tags()
        self.tag_container.setVisible(False)
        self.feedback_explain.setVisible(False)
        if correct is None:
            bg, border = "#F8FAFD", "#E1E8F1"
            icon_bg, icon_fg, icon = "#E8EFF6", "#7089A0", "?"
            title, title_color, subtitle = "等待作答", "#35536E", "提交后在这里查看样例反馈与判定依据"
            score, score_fg, score_bg = "等待提交", "#5F768C", "#E8EFF6"
            text = "先独立选择，再点击「提交并核对」；提交前不显示答案、得分或判定依据。"
        elif correct:
            bg, border = "#ECFDF5", "#A7F3D0"
            icon_bg, icon_fg, icon = "#059669", "#FFFFFF", "✓"
            title, title_color, subtitle = "样例反馈 · 回答正确", "#08735C", "你的选择与固定样例题解一致"
            score, score_fg, score_bg = f"+{q['points']} 分（样例）", "#047857", "#D1FAE5"
            text = f"回答正确：{self.LETTERS[q['answer']]} 项「{q['options'][q['answer']]}」与样例判分一致。"
            self.feedback_explain.setText("解析｜" + q["explain"])
            self.feedback_explain.setVisible(True)
            self._fill_tags(q)
        else:
            bg, border = "#FFF7ED", "#FED7AA"
            icon_bg, icon_fg, icon = "#EA580C", "#FFFFFF", "!"
            title, title_color, subtitle = "样例反馈 · 再想一想", "#9A4B07", "这次选择与固定样例题解不一致，可重置后重试"
            score, score_fg, score_bg = "0 分（样例）", "#9A4B07", "#FFEDD5"
            text = f"本次选择 {self.LETTERS[choice] if choice is not None else '—'} 不正确。正确选项是 {self.LETTERS[q['answer']]}：{q['options'][q['answer']]}。"
            self.feedback_explain.setText("解析｜" + q["explain"])
            self.feedback_explain.setVisible(True)
            self._fill_tags(q)
        self.feedback_card.setStyleSheet(
            f"QFrame#FeedbackCard {{ background:{bg}; border:1px solid {border}; border-radius:13px; }}"
        )
        self.feedback_icon.setText(icon)
        self.feedback_icon.setStyleSheet(
            f"color:{icon_fg}; background:{icon_bg}; border-radius:10px; font-weight:700;"
        )
        self.feedback_title.setText(title)
        self.feedback_title.setStyleSheet(f"color:{title_color}; background:transparent;")
        self.feedback_subtitle.setText(subtitle)
        self.feedback_score.setText(score)
        self.feedback_score.setStyleSheet(
            f"color:{score_fg}; background:{score_bg}; border-radius:8px; padding:5px 9px; font-weight:700;"
        )
        self.feedback_text.setText(text)
        self.feedback_text.setStyleSheet(
            f"color:{'#095C49' if correct else ('#5A4A37' if correct is not None else '#4E687F')}; background:transparent;"
        )
        self.feedback_explain.setStyleSheet("color:#38546B; background:transparent;")
        self.disclaimer_label.setStyleSheet("color:#7E91A4; background:transparent;")

    def _sync_anomaly_event(self) -> None:
        """Show ICMP/NAT event values only after the matching answer is submitted."""

        event = data.ANOMALY_EVENTS.get(self.current_question["id"])
        if event is None:
            self._anomaly_shown = None
            self.anomaly_card.setVisible(False)
            return
        self.anomaly_card.setVisible(True)
        tone, tint, border = event["tone"], event["tint"], event["border"]
        unlocked = self.current_question["id"] in self._submitted
        self._anomaly_shown = self.current_question["id"] if unlocked else None
        self.anomaly_card.setStyleSheet(
            f"QFrame#AnomalyCard {{ background:{tint}; border:1px solid {border}; border-radius:11px; }}"
        )
        self.anomaly_eyebrow.setStyleSheet(f"color:{tone}; background:transparent;")
        self.anomaly_badge.setText(event["badge"])
        self.anomaly_badge.setStyleSheet(
            f"color:{tone}; background:#FFFFFF; border:1px solid {border}; border-radius:8px;"
            " padding:3px 8px; font-weight:700;"
        )
        self.anomaly_state.setStyleSheet(
            f"color:{tone if unlocked else '#6B7E91'}; background:transparent;"
        )
        if unlocked:
            self.anomaly_state.setText("已展开 · 静态样例")
            self.anomaly_before_caption.setText(event["before_label"])
            self.anomaly_after_caption.setText(event["after_label"])
            self.anomaly_before.setText(event["before"])
            self.anomaly_after.setText(event["after"])
            self.anomaly_before.setStyleSheet("color:#435D75; background:transparent;")
            self.anomaly_after.setStyleSheet(
                f"color:{tone}; background:transparent; font-weight:700;"
            )
            self.anomaly_arrow.setStyleSheet(
                f"color:{tone}; background:transparent; font-weight:700;"
            )
            self.anomaly_note.setText(event["note"])
            self.anomaly_note.setStyleSheet(f"color:{tone}; background:transparent;")
            self.anomaly_flow.setVisible(True)
        else:
            self.anomaly_state.setText("提交后展开")
            self.anomaly_before.setText("")
            self.anomaly_after.setText("")
            self.anomaly_before_caption.setText("命中条件")
            self.anomaly_after_caption.setText("标准处置")
            self.anomaly_note.setText(
                "先独立作答；提交后再展开本题对应的固定事件对照，提交前不显示处置结论。"
            )
            self.anomaly_note.setStyleSheet("color:#5D6F82; background:transparent;")
            self.anomaly_flow.setVisible(False)

    def _clear_tags(self) -> None:
        while self._tags_layout.count():
            item = self._tags_layout.takeAt(0)
            widget = item.widget()
            if widget is not None:
                widget.hide()
                widget.setParent(None)
                widget.deleteLater()

    def _fill_tags(self, q: dict) -> None:
        self.tag_container.setVisible(True)
        self._tags_layout.addWidget(
            pill(f"关联事件 · {q['tags'][0]}", q["tag_tone"], q["tag_tint"], border=q["tag_border"] if "tag_border" in q else q["tag_tone"], px=10.5, padding="4px 8px")
        )
        self._tags_layout.addWidget(
            pill(q["tags"][1], q["tag_tone"], "#FFFFFF", border=q["tag_tone"], px=10.5, padding="4px 8px")
        )
        self._tags_layout.addStretch(1)

    def _update_records_summary(self) -> None:
        count = len(self._records)
        correct = sum(1 for record in self._records if record["correct"])
        if count == 0:
            self.progress_label.setText("尚无练习记录")
            self.last_label.setText("提交后才生成记录；不会写入真实成绩。")
        else:
            self.progress_label.setText(f"样例记录 {count} 条 · 答对 {correct} 条")
            last = self._records[-1]
            self.last_label.setText(
                f"最近：{last['question_id']} · {'正确' if last['correct'] else '需订正'} · +{last['points_awarded_sample']} 分享例"
            )
        self.export_button.setEnabled(count > 0)

    def export_records(self, path: str | Path) -> Path:
        """Write the session's sample record as a JSON file, without D07."""

        target = Path(path)
        if target.suffix.lower() != ".json":
            target = target.with_suffix(".json")
        payload = {
            "export_type": "a07_offline_exercise_sample",
            "is_real_grade": False,
            "backend": "D07 not connected",
            "notice": data.EXERCISE_DISCLAIMER,
            "exported_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "records": self.records,
        }
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
        return target

    def _on_export_clicked(self) -> None:
        if not self._records:
            return
        folder = Path.home() / "Documents"
        if not folder.is_dir():
            folder = Path.cwd()
        filename, _ = QFileDialog.getSaveFileName(
            self,
            "导出离线样式练习记录",
            str(folder / "A07_离线样式练习记录.json"),
            "JSON 文件 (*.json)",
        )
        if not filename:
            return
        try:
            target = self.export_records(filename)
        except OSError as exc:
            QMessageBox.critical(self, "导出失败", f"无法写入样例练习记录：\n{exc}")
            self.statusMessage.emit("●  导出失败  ·  请检查文件路径与权限；本次记录仍保留在界面内")
            return
        self.statusMessage.emit(f"●  样例练习记录已导出：{target.name}  ·  非真实成绩文件")
        QMessageBox.information(
            self,
            "已导出样例练习记录",
            f"已保存到：\n{target}\n\n文件只包含本次离线样式作答，不含真实成绩或 D07 数据。",
        )


def _ui(px: float, bold: bool = False) -> QFont:
    font = QFont("Microsoft YaHei UI")
    font.setPixelSize(int(round(px)))
    font.setWeight(QFont.Weight.Bold if bold else QFont.Weight.Normal)
    return font
