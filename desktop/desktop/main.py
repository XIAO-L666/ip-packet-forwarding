"""Launch the PySide6 desktop shell."""

from __future__ import annotations

import sys

from PySide6.QtCore import QCoreApplication
from PySide6.QtCore import QTimer
from PySide6.QtGui import QFont
from PySide6.QtWidgets import QApplication

from iprouter_ui.main_window import MainWindow
from iprouter_ui.theme import APP_STYLESHEET, FONT_FAMILY


def create_application(argv: list[str] | None = None) -> QApplication:
    QCoreApplication.setOrganizationName("GUET-NETLAB")
    QCoreApplication.setApplicationName("IP 分组转发演示组件")
    QCoreApplication.setApplicationVersion("0.1.0")
    app = QApplication.instance() or QApplication(argv if argv is not None else sys.argv)
    app.setStyle("Fusion")
    app.setFont(QFont(FONT_FAMILY, 10))
    app.setStyleSheet(APP_STYLESHEET)
    return app


def main() -> int:
    app = create_application()
    window = MainWindow()
    window.show()
    if "--smoke-test" in sys.argv:
        # Open the real window, let it paint once, then exit for launch checks.
        QTimer.singleShot(400, app.quit)
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
