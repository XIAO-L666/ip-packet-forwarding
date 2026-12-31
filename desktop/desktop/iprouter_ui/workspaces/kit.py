"""Reusable presentation primitives for the offline workspace samples."""

from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtGui import QColor, QFont
from PySide6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)

from ..widgets.common import apply_shadow, make_label


def label(
    text: str,
    px: float = 13,
    color: str = "#263B53",
    weight: QFont.Weight = QFont.Weight.Normal,
    *,
    wrap: bool = False,
    selectable: bool = False,
) -> QLabel:
    return make_label(text, px, color, weight, wrap=wrap, selectable=selectable)


def pill(
    text: str,
    fg: str,
    bg: str,
    *,
    border: str = "transparent",
    px: float = 11.2,
    bold: bool = True,
    padding: str = "5px 10px",
) -> QLabel:
    item = QLabel(text)
    font = QFont("Microsoft YaHei UI")
    font.setPixelSize(int(round(px)))
    font.setWeight(QFont.Weight.DemiBold if bold else QFont.Weight.Medium)
    item.setFont(font)
    item.setAlignment(Qt.AlignmentFlag.AlignCenter)
    item.setStyleSheet(
        f"QLabel {{ color: {fg}; background: {bg}; border: 1px solid {border};"
        f" border-radius: 9px; padding: {padding}; }}"
    )
    return item


def surface_card(parent=None, *, shadow: bool = True) -> QFrame:
    card = QFrame(parent)
    card.setObjectName("SurfaceCard")
    card.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
    card.setStyleSheet(
        "QFrame#SurfaceCard { background: #FFFFFF; border: 1px solid #DFE7F0; border-radius: 15px; }"
    )
    if shadow:
        apply_shadow(card, blur=23, y_offset=6, alpha=16)
    return card


class WorkspaceHeader(QWidget):
    """Title, subtitle and a loud-honest sample badge."""

    def __init__(
        self,
        eyebrow: str,
        title: str,
        subtitle: str,
        badge: str,
        *,
        accent: str,
        tint: str,
        parent=None,
    ) -> None:
        super().__init__(parent)
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(18)
        col = QVBoxLayout()
        col.setContentsMargins(0, 0, 0, 0)
        col.setSpacing(0)
        eyebrow_row = QHBoxLayout()
        eyebrow_row.setContentsMargins(0, 0, 0, 0)
        eyebrow_row.setSpacing(8)
        bar = QFrame()
        bar.setFixedSize(4, 14)
        bar.setStyleSheet(f"background: {accent}; border-radius: 2px;")
        eyebrow_row.addWidget(bar)
        self.eyebrow_label = label(eyebrow, 10.5, accent, QFont.Weight.Bold)
        eyebrow_row.addWidget(self.eyebrow_label)
        eyebrow_row.addStretch(1)
        col.addLayout(eyebrow_row)
        col.addSpacing(6)
        self.title_label = label(title, 29, "#11283E", QFont.Weight.Bold)
        col.addWidget(self.title_label)
        col.addSpacing(4)
        self.subtitle_label = label(subtitle, 13.0, "#6A8096")
        col.addWidget(self.subtitle_label)
        layout.addLayout(col)
        layout.addStretch(1)
        self.badge = pill(
            f"●  {badge}", accent, tint, border="#DCE7F0", px=11.5, padding="7px 12px"
        )
        layout.addWidget(self.badge, 0, Qt.AlignmentFlag.AlignTop)


def button(
    text: str,
    *,
    accent: str = "#2563EB",
    tint: str = "#EAF1FF",
    kind: str = "secondary",
) -> QPushButton:
    """Return a compact, keyboard-accessible workspace action button."""

    control = QPushButton(text)
    control.setCursor(Qt.CursorShape.PointingHandCursor)
    control.setFont(_button_font())
    control.setMinimumHeight(34)
    control.setSizePolicy(QSizePolicy.Policy.Maximum, QSizePolicy.Policy.Fixed)
    if kind == "primary":
        background, foreground, border = accent, "#FFFFFF", accent
        hover, pressed = QColor(accent).lighter(110).name(), QColor(accent).darker(112).name()
        disabled_bg, disabled_fg, disabled_border = "#D8E0EA", "#8D9CAD", "#D8E0EA"
    elif kind == "danger":
        background, foreground, border = "#FFF5F5", "#B42318", "#FECDCA"
        hover, pressed = "#FEECEC", "#FEE2E2"
        disabled_bg, disabled_fg, disabled_border = "#F7F9FC", "#A0AEBC", "#E2E8F0"
    else:
        background, foreground, border = "#FFFFFF", "#35526D", "#D5DFEA"
        hover, pressed = tint, "#DDEAF6"
        disabled_bg, disabled_fg, disabled_border = "#F7F9FC", "#A0AEBC", "#E2E8F0"
    control.setStyleSheet(
        f"""
        QPushButton {{
            background: {background}; color: {foreground}; border: 1px solid {border};
            border-radius: 9px; padding: 7px 15px; font-weight: 600;
        }}
        QPushButton:hover {{ background: {hover}; border-color: {accent}; }}
        QPushButton:pressed {{ background: {pressed}; }}
        QPushButton:focus {{ border: 2px solid {accent}; }}
        QPushButton:disabled {{
            background: {disabled_bg}; color: {disabled_fg}; border-color: {disabled_border};
        }}
        """
    )
    return control


def _button_font() -> QFont:
    font = QFont("Microsoft YaHei UI")
    font.setPixelSize(12)
    font.setWeight(QFont.Weight.DemiBold)
    return font


def mono_font(px: int = 12, bold: bool = False) -> QFont:
    font = QFont("Cascadia Mono")
    font.setStyleHint(QFont.StyleHint.Monospace)
    font.setPixelSize(px)
    if bold:
        font.setWeight(QFont.Weight.Bold)
    return font


def section_title(text: str, accent: str, *, px: float = 16.0) -> QLabel:
    item = label(text, px, "#162D45", QFont.Weight.Bold)
    return item


def divider(color: str = "#E6ECF3") -> QFrame:
    line = QFrame()
    line.setFixedHeight(1)
    line.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
    line.setStyleSheet(f"background: {color}; border: none;")
    return line
