"""Graphics-view topology canvas: device nodes, physical links and interactions."""

from __future__ import annotations

from PySide6.QtCore import QByteArray, QPointF, QRectF, QSize, Qt, Signal
from PySide6.QtGui import (
    QColor,
    QDragEnterEvent,
    QDropEvent,
    QFont,
    QFontMetricsF,
    QKeyEvent,
    QPainter,
    QPainterPath,
    QPainterPathStroker,
    QPen,
    QTransform,
    QWheelEvent,
)
from PySide6.QtWidgets import (
    QGraphicsItem,
    QGraphicsObject,
    QGraphicsScene,
    QGraphicsView,
    QStyleOptionGraphicsItem,
    QWidget,
)

from ..icons import device_pixmap
from ..theme import FONT_FAMILY
from .model import Device, Link, Project


MIME_DEVICE_TYPE = "application/x-iprouter-device-type"

DEVICE_VISUALS: dict[str, dict[str, str]] = {
    "pc": {"accent": "#0D9488", "tint": "#E7F7F4", "icon": "monitor"},
    "router": {"accent": "#2563EB", "tint": "#EAF1FF", "icon": "router"},
    "switch": {"accent": "#D97706", "tint": "#FFF3E2", "icon": "switch"},
    "server": {"accent": "#7C3AED", "tint": "#F1EAFF", "icon": "server"},
    "firewall": {"accent": "#DC4C3E", "tint": "#FDECE9", "icon": "firewall"},
}


def _font(px: float, weight: QFont.Weight = QFont.Weight.Normal) -> QFont:
    font = QFont(FONT_FAMILY)
    font.setPixelSize(int(round(px)))
    font.setWeight(weight)
    return font


def _node_summary(device: Device) -> str:
    if device.type == "switch":
        return f"{len(device.interfaces)} 个二层接口"
    configured = next((item.ip_text() for item in device.interfaces if item.ip), "")
    if configured:
        return configured
    return f"{len(device.interfaces)} 个接口 · 未编址"


class NodeItem(QGraphicsObject):
    """A movable topology device drawn with its own component pictogram."""

    moved = Signal(str)
    NODE_W = 134.0
    NODE_H = 110.0
    ICON_SIZE = 64.0
    LINK_ANCHOR = QPointF(0.0, -9.0)

    def __init__(self, device: Device, device_id: str) -> None:
        super().__init__()
        self.device = device
        self.device_id = device_id
        self._pending = False
        self.setFlags(
            QGraphicsItem.GraphicsItemFlag.ItemIsMovable
            | QGraphicsItem.GraphicsItemFlag.ItemIsSelectable
            | QGraphicsItem.GraphicsItemFlag.ItemSendsGeometryChanges
        )
        self.setZValue(10.0)
        self.setCursor(Qt.CursorShape.OpenHandCursor)
        self.setToolTip(
            f"{device.name} · {device.type}\n拖动调整布局；选中后在右侧编辑属性。"
        )

    def boundingRect(self) -> QRectF:  # noqa: N802
        return QRectF(-self.NODE_W / 2, -50, self.NODE_W, self.NODE_H)

    def set_pending(self, value: bool) -> None:
        if self._pending != value:
            self._pending = value
            self.update()

    def paint(self, painter: QPainter, option: QStyleOptionGraphicsItem, widget: QWidget | None = None) -> None:
        del option, widget
        visual = DEVICE_VISUALS.get(self.device.type, DEVICE_VISUALS["pc"])
        accent = QColor(visual["accent"])
        selected = self.isSelected()
        enabled = self.device.enabled
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform, True)

        focus_rect = QRectF(-38, -46, 76, 74)
        if self._pending:
            painter.setBrush(Qt.BrushStyle.NoBrush)
            painter.setPen(QPen(QColor(37, 99, 235, 145), 1.6, Qt.PenStyle.DashLine))
            painter.drawRoundedRect(focus_rect.adjusted(-3, -3, 3, 3), 24, 24)
        if selected:
            painter.setPen(QPen(accent, 2.1))
            painter.setBrush(QColor(accent.red(), accent.green(), accent.blue(), 14))
            painter.drawRoundedRect(focus_rect, 22, 22)

        # A white identification label sits below the pictogram; colour stays on the icon.
        label = QRectF(-61, 24, 122, 32)
        for index, alpha in enumerate((16, 9)):
            shadow = label.translated(0, 1.4 + index).adjusted(-index, 0, index, 1)
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(QColor(31, 56, 82, alpha))
            painter.drawRoundedRect(shadow, 11 + index, 11 + index)
        border = accent if selected else (QColor("#DCE6F0") if enabled else QColor("#D6DEE8"))
        painter.setPen(QPen(border, 1.8 if selected else 1.0))
        painter.setBrush(QColor("#FFFFFF") if enabled else QColor("#EEF2F6"))
        painter.drawRoundedRect(label, 10, 10)

        # Full-colour standalone SVG: monitor, router, switch, server or firewall.
        pixmap = device_pixmap(self.device.type, int(self.ICON_SIZE), 2)
        painter.save()
        if not enabled:
            painter.setOpacity(0.34)
        painter.drawPixmap(QPointF(-self.ICON_SIZE / 2, -41), pixmap)
        painter.restore()

        # Status LED remains a secondary cue; the icon carries device identity.
        painter.setPen(QPen(QColor("#FFFFFF"), 1.5))
        painter.setBrush(QColor("#22A06B") if enabled else QColor("#94A3B8"))
        painter.drawEllipse(QPointF(27.0, -37.0), 3.4, 3.4)

        # Device instance name and a one-line interface/IP summary.
        name_rect = QRectF(-55, 25.5, 110, 15)
        painter.setFont(_font(11.2, QFont.Weight.Bold))
        painter.setPen(QColor("#8A99AA") if not enabled else QColor("#132B43"))
        metrics = QFontMetricsF(painter.font())
        name = metrics.elidedText(self.device.name, Qt.TextElideMode.ElideRight, name_rect.width())
        painter.drawText(name_rect, int(Qt.AlignmentFlag.AlignHCenter | Qt.AlignmentFlag.AlignVCenter), name)

        summary_rect = QRectF(-55, 39.5, 110, 13)
        painter.setFont(_font(8.4, QFont.Weight.DemiBold))
        painter.setPen(QColor("#94A3B8") if not enabled else accent.darker(122))
        metrics = QFontMetricsF(painter.font())
        summary_text = "已停用" if not enabled else _node_summary(self.device)
        summary = metrics.elidedText(summary_text, Qt.TextElideMode.ElideRight, summary_rect.width())
        painter.drawText(summary_rect, int(Qt.AlignmentFlag.AlignHCenter | Qt.AlignmentFlag.AlignVCenter), summary)

    def itemChange(self, change: QGraphicsItem.GraphicsItemChange, value):  # noqa: N802
        if change == QGraphicsItem.GraphicsItemChange.ItemPositionHasChanged:
            self.moved.emit(self.device_id)
        elif change == QGraphicsItem.GraphicsItemChange.ItemSelectedHasChanged:
            self.setCursor(Qt.CursorShape.OpenHandCursor if self.isSelected() else Qt.CursorShape.PointingHandCursor)
            self.update()
        return super().itemChange(change, value)

    def mouseReleaseEvent(self, event) -> None:  # noqa: N802
        super().mouseReleaseEvent(event)
        self.moved.emit(self.device_id)


class LinkItem(QGraphicsItem):
    """A selectable physical link; geometry follows its two node cards."""

    def __init__(self, link: Link, node_a: NodeItem, node_b: NodeItem) -> None:
        super().__init__()
        self.link = link
        self.node_a = node_a
        self.node_b = node_b
        self.setFlag(QGraphicsItem.GraphicsItemFlag.ItemIsSelectable, True)
        self.setZValue(1.0)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setToolTip("单击选中链路，可在右侧修改启停、代价与两端 MTU。")
        self._path = QPainterPath()
        self.update_path()

    def update_path(self) -> None:
        self.prepareGeometryChange()
        self._path = QPainterPath(self.node_a.pos() + self.node_a.LINK_ANCHOR)
        self._path.lineTo(self.node_b.pos() + self.node_b.LINK_ANCHOR)
        self.update()

    def boundingRect(self) -> QRectF:  # noqa: N802
        return self._path.boundingRect().adjusted(-10, -10, 10, 10)

    def shape(self) -> QPainterPath:
        stroker = QPainterPathStroker()
        stroker.setWidth(16.0)
        return stroker.createStroke(self._path)

    def paint(self, painter: QPainter, option: QStyleOptionGraphicsItem, widget: QWidget | None = None) -> None:
        del option, widget
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        selected = self.isSelected()
        enabled = self.link.enabled
        if selected:
            halo = QPen(QColor(37, 99, 235, 42), 9.0, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap)
            painter.setPen(halo)
            painter.drawPath(self._path)
        color = QColor("#2563EB") if selected else (QColor("#6D95BD") if enabled else QColor("#B3C0CE"))
        pen = QPen(color, 3.2 if selected else 2.4)
        pen.setCapStyle(Qt.PenCapStyle.RoundCap)
        if not enabled:
            pen.setStyle(Qt.PenStyle.DashLine)
            pen.setDashPattern([5.0, 4.0])
        painter.setPen(pen)
        painter.drawPath(self._path)

        # Small midpoint node makes links visibly clickable without adding labels.
        mid = self._path.pointAtPercent(0.5)
        painter.setPen(QPen(QColor("#FFFFFF"), 1.4))
        painter.setBrush(color)
        radius = 3.4 if selected else 2.7
        painter.drawEllipse(mid, radius, radius)


class TopologyCanvas(QGraphicsView):
    selectionChanged = Signal(object)
    deviceDropRequested = Signal(str, QPointF)
    deviceMoved = Signal(str)
    deleteRequested = Signal()
    connectionRequested = Signal(str, str)
    connectModeCancelled = Signal()
    zoomChanged = Signal(float)

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("TopologyCanvas")
        self._scene = QGraphicsScene(self)
        self.setScene(self._scene)
        self.setRenderHints(
            QPainter.RenderHint.Antialiasing
            | QPainter.RenderHint.TextAntialiasing
            | QPainter.RenderHint.SmoothPixmapTransform
        )
        self.setFrameShape(QGraphicsView.Shape.NoFrame)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.setViewportUpdateMode(QGraphicsView.ViewportUpdateMode.BoundingRectViewportUpdate)
        self.setDragMode(QGraphicsView.DragMode.RubberBandDrag)
        self.setTransformationAnchor(QGraphicsView.ViewportAnchor.AnchorViewCenter)
        self.setResizeAnchor(QGraphicsView.ViewportAnchor.AnchorViewCenter)
        self.setAcceptDrops(True)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.setMinimumSize(300, 250)
        self.setStyleSheet("QGraphicsView#TopologyCanvas { background: #F7FAFE; border: none; }")
        self._project: Project | None = None
        self._node_items: dict[str, NodeItem] = {}
        self._link_items: dict[str, LinkItem] = {}
        self._connect_mode = False
        self._pending_source: str | None = None
        self._zoom = 1.0
        self._scene.selectionChanged.connect(self._emit_selection)

    def sizeHint(self) -> QSize:  # noqa: N802
        """Keep the editor's preferred height inside the desktop viewport."""
        return QSize(560, 440)

    # ------------------------------------------------------------ content
    @property
    def node_items(self) -> dict[str, NodeItem]:
        return dict(self._node_items)

    @property
    def link_items(self) -> dict[str, LinkItem]:
        return dict(self._link_items)

    @property
    def connect_mode(self) -> bool:
        return self._connect_mode

    def rebuild(self, project: Project, selected: tuple[str, str] | None = None) -> None:
        self._project = project
        self._scene.blockSignals(True)
        self._scene.clear()
        self._node_items.clear()
        self._link_items.clear()
        self._pending_source = None
        for device in project.devices:
            item = NodeItem(device, device.device_id)
            point = project.layout.get(device.device_id, {"x": 120.0, "y": 140.0})
            item.setPos(float(point["x"]), float(point["y"]))
            item.moved.connect(self._on_node_moved)
            self._scene.addItem(item)
            self._node_items[device.device_id] = item
        for link in project.links:
            first = self._node_items.get(link.device_a)
            second = self._node_items.get(link.device_b)
            if first is None or second is None:
                continue
            item = LinkItem(link, first, second)
            self._scene.addItem(item)
            self._link_items[link.link_id] = item
        self._update_scene_rect()
        if selected is not None:
            kind, object_id = selected
            target = self._node_items.get(object_id) if kind == "device" else self._link_items.get(object_id)
            if target is not None:
                target.setSelected(True)
        self._scene.blockSignals(False)
        self._emit_selection()

    def _update_scene_rect(self) -> None:
        base = QRectF(-80, -70, 1100, 620)
        if self._node_items or self._link_items:
            base = base.united(self._scene.itemsBoundingRect().adjusted(-120, -120, 120, 120))
        self.setSceneRect(base)

    def _on_node_moved(self, device_id: str) -> None:
        item = self._node_items.get(device_id)
        if item is None or self._project is None:
            return
        self._project.layout[device_id] = {
            "x": round(float(item.pos().x()), 2),
            "y": round(float(item.pos().y()), 2),
        }
        for link_item in self._link_items.values():
            if device_id in (link_item.link.device_a, link_item.link.device_b):
                link_item.update_path()
        self.deviceMoved.emit(device_id)

    def _emit_selection(self) -> None:
        selected = self._scene.selectedItems()
        if len(selected) == 1:
            item = selected[0]
            if isinstance(item, NodeItem):
                self.selectionChanged.emit(("device", item.device_id))
                return
            if isinstance(item, LinkItem):
                self.selectionChanged.emit(("link", item.link.link_id))
                return
        self.selectionChanged.emit(None)

    # ------------------------------------------------------------- zooming
    @property
    def zoom(self) -> float:
        return self._zoom

    def set_zoom(self, value: float) -> None:
        value = max(0.45, min(1.8, float(value)))
        self._zoom = value
        self.setTransform(QTransform.fromScale(value, value))
        self.zoomChanged.emit(value)

    def zoom_by(self, factor: float) -> None:
        self.set_zoom(self._zoom * factor)

    def fit_content(self) -> None:
        if self._project is None or not self._node_items:
            self.set_zoom(1.0)
            self.centerOn(300, 170)
            return
        bounds = self._scene.itemsBoundingRect().adjusted(-46, -42, 46, 42)
        viewport = self.viewport().size()
        if bounds.width() <= 0 or bounds.height() <= 0 or viewport.width() <= 0:
            self.set_zoom(1.0)
            self.centerOn(bounds.center())
            return
        zoom = min((viewport.width() - 18) / bounds.width(), (viewport.height() - 18) / bounds.height())
        self.set_zoom(max(0.55, min(1.12, zoom)))
        self.centerOn(bounds.center())

    def drawBackground(self, painter: QPainter, rect: QRectF) -> None:  # noqa: N802
        painter.fillRect(rect, QColor("#F7FAFE"))
        step = 24
        left = int(rect.left()) - (int(rect.left()) % step)
        top = int(rect.top()) - (int(rect.top()) % step)
        minor = QPen(QColor("#E3ECF5"), 1)
        painter.setPen(minor)
        x = left
        while x < rect.right():
            painter.drawLine(x, rect.top(), x, rect.bottom())
            x += step
        y = top
        while y < rect.bottom():
            painter.drawLine(rect.left(), y, rect.right(), y)
            y += step
        major = QPen(QColor("#D8E5F1"), 1)
        painter.setPen(major)
        x = left - (left % (step * 5))
        while x < rect.right():
            painter.drawLine(x, rect.top(), x, rect.bottom())
            x += step * 5
        y = top - (top % (step * 5))
        while y < rect.bottom():
            painter.drawLine(rect.left(), y, rect.right(), y)
            y += step * 5

    # -------------------------------------------------------- connection UX
    def set_connect_mode(self, enabled: bool) -> None:
        self._connect_mode = bool(enabled)
        self.setDragMode(QGraphicsView.DragMode.NoDrag if enabled else QGraphicsView.DragMode.RubberBandDrag)
        self.viewport().setCursor(Qt.CursorShape.CrossCursor if enabled else Qt.CursorShape.ArrowCursor)
        if not enabled:
            self._set_pending(None)

    def _set_pending(self, device_id: str | None) -> None:
        if self._pending_source is not None and self._pending_source in self._node_items:
            self._node_items[self._pending_source].set_pending(False)
        self._pending_source = device_id
        if device_id is not None and device_id in self._node_items:
            self._node_items[device_id].set_pending(True)

    @property
    def pending_source(self) -> str | None:
        return self._pending_source

    def _node_at(self, view_pos) -> NodeItem | None:
        for item in self.items(view_pos):
            if isinstance(item, NodeItem):
                return item
        return None

    def mousePressEvent(self, event) -> None:  # noqa: N802
        if self._connect_mode and event.button() == Qt.MouseButton.LeftButton:
            node = self._node_at(event.position().toPoint())
            if node is not None:
                if self._pending_source is None:
                    self._set_pending(node.device_id)
                elif self._pending_source == node.device_id:
                    self._set_pending(None)
                else:
                    source = self._pending_source
                    self._set_pending(None)
                    self.connectionRequested.emit(source, node.device_id)
                event.accept()
                return
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event) -> None:  # noqa: N802
        if self._connect_mode and self._pending_source is not None:
            self.viewport().setCursor(Qt.CursorShape.CrossCursor)
        super().mouseMoveEvent(event)

    def keyPressEvent(self, event: QKeyEvent) -> None:  # noqa: N802
        if event.key() in (Qt.Key.Key_Delete, Qt.Key.Key_Backspace):
            self.deleteRequested.emit()
            event.accept()
            return
        if event.key() == Qt.Key.Key_Escape:
            if self._pending_source is not None:
                self._set_pending(None)
            elif self._connect_mode:
                self.connectModeCancelled.emit()
            event.accept()
            return
        super().keyPressEvent(event)

    def wheelEvent(self, event: QWheelEvent) -> None:  # noqa: N802
        if event.modifiers() & Qt.KeyboardModifier.ControlModifier:
            delta = event.angleDelta().y()
            if delta:
                self.zoom_by(1.14 if delta > 0 else 1 / 1.14)
            event.accept()
            return
        super().wheelEvent(event)

    # ------------------------------------------------------------- drag/drop
    def dragEnterEvent(self, event: QDragEnterEvent) -> None:  # noqa: N802
        if event.mimeData().hasFormat(MIME_DEVICE_TYPE):
            event.acceptProposedAction()
        else:
            super().dragEnterEvent(event)

    def dragMoveEvent(self, event) -> None:  # noqa: N802
        if event.mimeData().hasFormat(MIME_DEVICE_TYPE):
            event.acceptProposedAction()
        else:
            super().dragMoveEvent(event)

    def dropEvent(self, event: QDropEvent) -> None:  # noqa: N802
        if event.mimeData().hasFormat(MIME_DEVICE_TYPE):
            raw = bytes(event.mimeData().data(MIME_DEVICE_TYPE))
            device_type = raw.decode("utf-8", errors="ignore")
            point = self.mapToScene(event.position().toPoint())
            self.deviceDropRequested.emit(device_type, QPointF(point))
            event.acceptProposedAction()
            return
        super().dropEvent(event)
