"""Small reusable primitives shared by the shell widgets."""

from __future__ import annotations

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QFont, QLinearGradient, QPainter, QPen
from PySide6.QtWidgets import QFrame, QLabel, QSizePolicy

from ..theme import FONT_FAMILY


def make_label(
    text: str,
    px: float = 13,
    color: str = "#263B53",
    weight: QFont.Weight = QFont.Weight.Normal,
    *,
    wrap: bool = False,
    selectable: bool = False,
) -> QLabel:
    label = QLabel(text)
    font = QFont(FONT_FAMILY)
    font.setPixelSize(int(round(px)))
    font.setWeight(weight)
    label.setFont(font)
    label.setStyleSheet(f"color: {color}; background: transparent;")
    label.setWordWrap(wrap)
    if selectable:
        label.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
    return label


class HLine(QFrame):
    def __init__(self, color: str = "#263F56", parent=None) -> None:
        super().__init__(parent)
        self.setFixedHeight(1)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self.setStyleSheet(f"background: {color}; border: none;")


class LogoMark(QFrame):
    """Compact painted mark: a small routed network on a rounded gradient tile."""

    def __init__(self, size: int = 42, parent=None) -> None:
        super().__init__(parent)
        self._size = size
        self.setFixedSize(size, size)
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)

    def paintEvent(self, event) -> None:  # noqa: N802 - Qt API
        del event
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        side = float(self._size)
        box = QRectF(0.5, 0.5, side - 1.0, side - 1.0)
        gradient = QLinearGradient(box.topLeft(), box.bottomRight())
        gradient.setColorAt(0.0, QColor("#2D6BF0"))
        gradient.setColorAt(0.55, QColor("#168EC4"))
        gradient.setColorAt(1.0, QColor("#16BFAE"))
        painter.setPen(QPen(QColor(255, 255, 255, 42), 1.0))
        painter.setBrush(gradient)
        radius = side * 0.28
        painter.drawRoundedRect(box, radius, radius)

        # Edges
        pen = QPen(QColor(255, 255, 255, 205), max(1.45, side * 0.045))
        pen.setCapStyle(Qt.PenCapStyle.RoundCap)
        painter.setPen(pen)
        p_left = QPointF(side * 0.28, side * 0.36)
        p_right = QPointF(side * 0.72, side * 0.36)
        p_bottom = QPointF(side * 0.50, side * 0.69)
        painter.drawLine(p_left, p_right)
        painter.drawLine(p_left, p_bottom)
        painter.drawLine(p_right, p_bottom)

        # Nodes
        painter.setPen(Qt.PenStyle.NoPen)
        colors = ["#FFFFFF", "#BFEFFF", "#D6FFF6"]
        for point, color, r in zip(
            (p_left, p_right, p_bottom), colors, (side * 0.105, side * 0.105, side * 0.115)
        ):
            painter.setBrush(QColor(color))
            painter.drawEllipse(point, r, r)
        painter.end()


def apply_shadow(widget, *, blur: int = 28, y_offset: int = 8, alpha: int = 24) -> None:
    """Attach a soft elevation shadow without pulling extra APIs into page code."""
    from PySide6.QtWidgets import QGraphicsDropShadowEffect

    effect = QGraphicsDropShadowEffect(widget)
    effect.setBlurRadius(blur)
    effect.setOffset(0, y_offset)
    effect.setColor(QColor(17, 38, 63, alpha))
    widget.setGraphicsEffect(effect)
