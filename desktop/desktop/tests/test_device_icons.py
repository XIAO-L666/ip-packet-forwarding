"""Standalone SVG device artwork is present, valid and rendered on the canvas."""

from __future__ import annotations

import os
import sys
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

DESKTOP = Path(__file__).resolve().parents[1]
if str(DESKTOP) not in sys.path:
    sys.path.insert(0, str(DESKTOP))

from PySide6.QtWidgets import QApplication

from iprouter_ui.icons import DEVICE_ICON_TYPES, device_pixmap, device_svg_path
from iprouter_ui.topology import sample_project
from iprouter_ui.topology.canvas import DEVICE_VISUALS, NodeItem
from iprouter_ui.topology.page import DevicePaletteButton


class DeviceIconTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.app = QApplication.instance() or QApplication([])

    def test_each_device_type_has_a_valid_standalone_colour_svg(self) -> None:
        self.assertEqual(set(DEVICE_ICON_TYPES), set(DEVICE_VISUALS))
        for device_type in DEVICE_ICON_TYPES:
            with self.subTest(device_type=device_type):
                path = device_svg_path(device_type)
                self.assertTrue(path.is_file())
                self.assertEqual(path.suffix, ".svg")
                root = ET.parse(path).getroot()
                self.assertTrue(root.tag.endswith("svg"))
                source = path.read_text(encoding="utf-8")
                self.assertIn("<linearGradient", source)
                self.assertIn("stop-color", source)

    def test_each_svg_renders_visible_multicolour_pixels(self) -> None:
        for device_type in DEVICE_ICON_TYPES:
            with self.subTest(device_type=device_type):
                pixmap = device_pixmap(device_type, 64)
                self.assertFalse(pixmap.isNull())
                self.assertEqual((pixmap.width(), pixmap.height()), (128, 128))
                image = pixmap.toImage()
                opaque = set()
                for y in range(0, image.height(), 2):
                    for x in range(0, image.width(), 2):
                        pixel = image.pixelColor(x, y)
                        if pixel.alpha() > 200:
                            opaque.add((pixel.red() // 16, pixel.green() // 16, pixel.blue() // 16))
                self.assertGreater(len(opaque), 4, "icon should be coloured artwork, not a blank tile")

    def test_canvas_nodes_and_palette_use_the_device_artwork(self) -> None:
        project = sample_project()
        for device in project.devices:
            node = NodeItem(device, device.device_id)
            self.assertEqual(node.ICON_SIZE, 64.0)
            self.assertFalse(node.boundingRect().isEmpty())
        for device_type in DEVICE_ICON_TYPES:
            button = DevicePaletteButton(device_type)
            self.assertFalse(button.icon().isNull())


if __name__ == "__main__":
    unittest.main()
