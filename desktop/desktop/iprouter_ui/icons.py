"""Small, dependency-free line icons rendered from inline SVG."""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path

from PySide6.QtCore import QByteArray, QRectF, Qt
from PySide6.QtGui import QIcon, QPainter, QPixmap
from PySide6.QtSvg import QSvgRenderer


_PATHS = {
    "dashboard": (
        '<rect x="3" y="3" width="7" height="7" rx="1.6"/>'
        '<rect x="14" y="3" width="7" height="7" rx="1.6"/>'
        '<rect x="3" y="14" width="7" height="7" rx="1.6"/>'
        '<rect x="14" y="14" width="7" height="7" rx="1.6"/>'
    ),
    "topology": (
        '<circle cx="5" cy="6" r="2.2"/><circle cx="19" cy="6" r="2.2"/>'
        '<circle cx="12" cy="18" r="2.2"/><path d="M7.2 6h9.6M6.1 8l4.7 8M17.9 8l-4.7 8"/>'
    ),
    "layers": (
        '<path d="m12 2 9 5-9 5-9-5 9-5Z"/><path d="m3 12 9 5 9-5"/>'
        '<path d="m3 17 9 5 9-5"/>'
    ),
    "play_circle": (
        '<circle cx="12" cy="12" r="9"/><path d="m10 8 6 4-6 4V8Z"/>'
    ),
    "exercise": (
        '<rect x="4" y="3" width="16" height="18" rx="2"/>'
        '<path d="m8 9 2 2 4-4M8 16h8"/>'
    ),
    "settings": (
        '<path d="M4 6h16M4 12h16M4 18h16"/>'
        '<circle cx="9" cy="6" r="2"/><circle cx="15" cy="12" r="2"/>'
        '<circle cx="8" cy="18" r="2"/>'
    ),
    "menu": '<path d="M4 6h16M4 12h16M4 18h16"/>',
    "arrow_right": '<path d="M5 12h14M13 6l6 6-6 6"/>',
    "chevron_right": '<path d="m9 5 7 7-7 7"/>',
    "monitor": (
        '<rect x="3" y="4" width="18" height="12" rx="2"/>'
        '<path d="M8 20h8M12 16v4"/>'
    ),
    "folder": (
        '<path d="M3 7a2 2 0 0 1 2-2h4l2 2h8a2 2 0 0 1 2 2v8a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V7Z"/>'
    ),
    "server": (
        '<rect x="3" y="4" width="18" height="6" rx="2"/>'
        '<rect x="3" y="14" width="18" height="6" rx="2"/>'
        '<path d="M7 7h.01M7 17h.01M11 7h6M11 17h6"/>'
    ),
    "check": '<path d="m5 12 4 4L19 6"/>',
    "info": '<circle cx="12" cy="12" r="9"/><path d="M12 11v5M12 8h.01"/>',
    "close": '<path d="M6 6l12 12M18 6 6 18"/>',
    "spark": '<path d="M13 2 3 14h9l-1 8 10-12h-9l1-8Z"/>',
    "book": (
        '<path d="M4 5a2 2 0 0 1 2-2h13v16H6a2 2 0 0 0-2 2V5Z"/>'
        '<path d="M4 21a2 2 0 0 0 2-2h13v2H6"/>'
    ),
    "mouse": (
        '<rect x="6" y="3" width="12" height="18" rx="6"/>'
        '<path d="M12 7v4"/>'
    ),
    "maximize": '<path d="M8 3H3v5M16 3h5v5M8 21H3v-5M16 21h5v-5"/>',
    "refresh": (
        '<path d="M20 11a8 8 0 0 0-14.9-3M4 4v4h4"/>'
        '<path d="M4 13a8 8 0 0 0 14.9 3M20 20v-4h-4"/>'
    ),
    "router": (
        '<rect x="3" y="6" width="18" height="12" rx="3"/>'
        '<path d="M7 14h3M14 14h3M8 10h.01M12 10h.01M16 10h.01"/>'
        '<path d="M7 3v3M17 3v3"/>'
    ),
    "switch": (
        '<rect x="3" y="7" width="18" height="10" rx="2.5"/>'
        '<path d="M7 10.5h10M7 13.5h10"/>'
        '<path d="m9.5 9-2 1.5 2 1.5M14.5 12.5l2 1.5-2 1.5"/>'
    ),
    "firewall": (
        '<path d="M12 3 4.5 6v5.2c0 4.3 3.1 7.9 7.5 9.8 4.4-1.9 7.5-5.5 7.5-9.8V6L12 3Z"/>'
        '<path d="M8 10h8M8 13h8M11 10v3M14 13v3.5"/>'
    ),
    "cursor": '<path d="m5 3 14 8-6.2 1.7L10 19 5 3Z"/>',
    "link": '<path d="M10 14a4 4 0 0 0 5.7 0l3-3a4 4 0 0 0-5.7-5.7l-1.2 1.2"/><path d="M14 10a4 4 0 0 0-5.7 0l-3 3A4 4 0 0 0 11 18.7l1.2-1.2"/>',
    "trash": '<path d="M4 7h16M9 7V4h6v3M6 7l1 14h10l1-14M10 11v6M14 11v6"/>',
    "save": '<path d="M5 3h12l2 2v16H5V3Z"/><path d="M8 3v6h8V3M8 21v-7h8v7"/>',
    "zoom_in": '<circle cx="11" cy="11" r="7"/><path d="m20 20-4-4M8 11h6M11 8v6"/>',
    "zoom_out": '<circle cx="11" cy="11" r="7"/><path d="m20 20-4-4M8 11h6"/>',
    "fit": '<path d="M4 9V4h5M15 4h5v5M20 15v5h-5M9 20H4v-5"/>',
    "plus": '<path d="M12 5v14M5 12h14"/>',
    "check_circle": '<circle cx="12" cy="12" r="9"/><path d="m8 12 2.7 2.7L16 9"/>',
}

DEVICE_ICON_TYPES = ("pc", "router", "switch", "server", "firewall")
_DEVICE_ICON_DIR = Path(__file__).resolve().parent / "assets" / "devices"


def device_svg_path(device_type: str) -> Path:
    """Return the standalone, multicolour SVG asset for a device type."""
    if device_type not in DEVICE_ICON_TYPES:
        raise KeyError(f"Unknown device icon: {device_type}")
    path = _DEVICE_ICON_DIR / f"{device_type}.svg"
    if not path.is_file():
        raise FileNotFoundError(f"Missing device icon: {path}")
    return path


@lru_cache(maxsize=64)
def device_pixmap(device_type: str, size: int = 64, dpr: int = 2) -> QPixmap:
    """Render one of the authored device SVGs using its original colours."""
    svg = device_svg_path(device_type).read_bytes()
    renderer = QSvgRenderer(QByteArray(svg))
    if not renderer.isValid():
        raise ValueError(f"Invalid device SVG: {device_type}.svg")
    pixmap = QPixmap(size * dpr, size * dpr)
    pixmap.fill(Qt.GlobalColor.transparent)
    painter = QPainter(pixmap)
    renderer.render(painter, QRectF(0, 0, size * dpr, size * dpr))
    painter.end()
    pixmap.setDevicePixelRatio(float(dpr))
    return pixmap


@lru_cache(maxsize=256)
def svg_pixmap(name: str, color: str, size: int = 20, stroke: float = 1.8, dpr: int = 2) -> QPixmap:
    """Render a named outline icon as a crisp, colour-tinted pixmap."""
    if name not in _PATHS:
        raise KeyError(f"Unknown icon: {name}")
    svg = (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" '
        f'fill="none" stroke="{color}" stroke-width="{stroke}" '
        f'stroke-linecap="round" stroke-linejoin="round">{_PATHS[name]}</svg>'
    )
    renderer = QSvgRenderer(QByteArray(svg.encode("utf-8")))
    pixmap = QPixmap(size * dpr, size * dpr)
    pixmap.fill(Qt.GlobalColor.transparent)
    painter = QPainter(pixmap)
    renderer.render(painter, QRectF(0, 0, size * dpr, size * dpr))
    painter.end()
    pixmap.setDevicePixelRatio(float(dpr))
    return pixmap


@lru_cache(maxsize=256)
def svg_icon(name: str, color: str, size: int = 20, stroke: float = 1.8) -> QIcon:
    return QIcon(svg_pixmap(name, color, size, stroke))
