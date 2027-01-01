"""Colour tokens and application-wide styling for the desktop shell."""

FONT_FAMILY = "Microsoft YaHei UI"

NAVY_900 = "#0B1C2F"
NAVY_800 = "#10263D"
NAVY_700 = "#16344E"
NAVY_600 = "#1B4563"
INK = "#14263D"
TEXT = "#263B53"
MUTED = "#64778D"
SUBTLE = "#8799AD"
LINE = "#E1E8F1"
SURFACE = "#FFFFFF"
CANVAS = "#F3F6FB"
BLUE = "#2563EB"
BLUE_DARK = "#1D4ED8"
TEAL = "#0D9488"
TEAL_BRIGHT = "#2DD4BF"
AMBER = "#D97706"
VIOLET = "#7C3AED"
DANGER = "#DC2626"


APP_STYLESHEET = f"""
* {{
    font-family: "{FONT_FAMILY}";
    outline: none;
}}
QMainWindow, QWidget#AppRoot {{
    background: {CANVAS};
    color: {INK};
}}
QMenuBar {{
    background-color: {NAVY_900};
    color: #D9E5F0;
    padding: 5px 12px 5px 14px;
    spacing: 2px;
    border: none;
}}
QMenuBar::item {{
    background: transparent;
    color: #D9E5F0;
    padding: 6px 12px;
    border-radius: 6px;
}}
QMenuBar::item:selected, QMenuBar::item:pressed {{
    background: #183650;
    color: #FFFFFF;
}}
QMenu {{
    background: #10263D;
    color: #E3EDF6;
    border: 1px solid #2A4862;
    padding: 6px;
}}
QMenu::item {{
    padding: 7px 30px 7px 14px;
    border-radius: 5px;
    color: #E3EDF6;
}}
QMenu::item:selected {{
    background: #1B4562;
    color: #FFFFFF;
}}
QMenu::item:disabled {{
    color: #6D849B;
}}
QMenu::separator {{
    height: 1px;
    background: #29425A;
    margin: 6px 9px;
}}
QStatusBar {{
    background: {NAVY_900};
    color: #C8D7E6;
    border: none;
    padding: 0;
    min-height: 30px;
}}
QStatusBar::item {{ border: none; }}
QToolTip {{
    background: {NAVY_800};
    color: #F2F7FC;
    border: 1px solid #365671;
    padding: 6px 8px;
}}
QScrollArea {{ background: transparent; border: none; }}
QScrollBar:vertical {{
    background: transparent; width: 10px; margin: 4px 2px;
}}
QScrollBar::handle:vertical {{
    background: #C8D4E2; min-height: 32px; border-radius: 3px;
}}
QScrollBar::handle:vertical:hover {{ background: #A8B9CD; }}
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{ height: 0; }}
QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical {{ background: transparent; }}
QPushButton {{ outline: none; }}
QMessageBox, QDialog {{ background: #FFFFFF; }}
"""
