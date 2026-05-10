"""
cd.py – Corporate Design für ZeitApp
Angelehnt an Nesk3 (SAP Fiori Design, Sidebar-Stil).
Farben, Fonts und QSS-Stylesheet.
"""
from PySide6.QtGui import QColor

from config import (
    FIORI_BLUE, FIORI_LIGHT_BLUE, FIORI_TEXT, FIORI_BORDER,
    FIORI_SUCCESS, FIORI_WARNING, FIORI_ERROR, FIORI_WHITE, FIORI_SIDEBAR_BG,
)

# ── Farb-Konstanten (QColor) ──────────────────────────────────────────────────
COLOR_PRIMARY      = QColor(FIORI_BLUE)
COLOR_SIDEBAR_BG   = QColor(FIORI_SIDEBAR_BG)
COLOR_TEXT         = QColor(FIORI_TEXT)
COLOR_SUCCESS      = QColor(FIORI_SUCCESS)
COLOR_WARNING      = QColor(FIORI_WARNING)
COLOR_ERROR        = QColor(FIORI_ERROR)
COLOR_ERROR_BG     = QColor("#ffebee")     # Hintergrund für Fehler-Zeilen in Tabellen
COLOR_BG           = QColor("#f5f6f7")
COLOR_BORDER       = QColor(FIORI_BORDER)


def get_stylesheet() -> str:
    """Globales QSS-Stylesheet für ZeitApp (analog Nesk3)."""
    return f"""
/* ── Anwendung allgemein ───────────────────────────────────────────────────── */
QMainWindow, QWidget {{
    background-color: #f5f6f7;
    color: {FIORI_TEXT};
    font-family: "Segoe UI", Arial, sans-serif;
    font-size: 13px;
}}

/* ── Sidebar ────────────────────────────────────────────────────────────────── */
QWidget#sidebar {{
    background-color: {FIORI_SIDEBAR_BG};
}}

QLabel#sidebarLogo {{
    color: white;
    font-size: 18px;
    font-weight: bold;
    padding: 20px 10px 10px 10px;
    background-color: {FIORI_SIDEBAR_BG};
}}

QLabel#sidebarSubtitle {{
    color: #90a4b5;
    font-size: 10px;
    padding: 0px 10px 10px 10px;
    background-color: {FIORI_SIDEBAR_BG};
}}

/* Sidebar-Navigationsbuttons */
QPushButton#navButton {{
    background-color: transparent;
    color: #cdd5e0;
    border: none;
    border-radius: 4px;
    padding: 10px 16px;
    text-align: left;
    font-size: 13px;
    min-height: 44px;
}}
QPushButton#navButton:hover {{
    background-color: rgba(255, 255, 255, 25);
    color: white;
}}
QPushButton#navButton:checked {{
    background-color: {FIORI_BLUE};
    color: white;
    font-weight: bold;
}}

/* Hilfe / Version Buttons */
QPushButton#sidebarSecondaryBtn {{
    background-color: rgba(255, 255, 255, 26);
    color: #cdd5e0;
    border: 1px solid rgba(255, 255, 255, 46);
    border-radius: 4px;
    padding: 6px 12px;
    text-align: left;
    font-size: 12px;
    min-height: 36px;
}}
QPushButton#sidebarSecondaryBtn:hover {{
    background-color: rgba(255, 255, 255, 51);
    color: white;
}}

/* ── Inhaltsbereiche ────────────────────────────────────────────────────────── */
QFrame#contentCard {{
    background-color: white;
    border: 1px solid {FIORI_BORDER};
    border-radius: 6px;
}}

QLabel#pageTitle {{
    font-size: 20px;
    font-weight: bold;
    color: {FIORI_TEXT};
    padding-bottom: 4px;
}}

QLabel#sectionTitle {{
    font-size: 14px;
    font-weight: bold;
    color: {FIORI_TEXT};
}}

/* ── Buttons ─────────────────────────────────────────────────────────────────── */
QPushButton#primaryButton {{
    background-color: {FIORI_BLUE};
    color: white;
    border: none;
    border-radius: 4px;
    padding: 8px 20px;
    font-weight: bold;
    min-height: 36px;
}}
QPushButton#primaryButton:hover {{
    background-color: #0854a0;
}}
QPushButton#primaryButton:pressed {{
    background-color: #0a4f90;
}}
QPushButton#primaryButton:disabled {{
    background-color: #a0b8d8;
    color: #e0e8f0;
}}

QPushButton#secondaryButton {{
    background-color: white;
    color: {FIORI_BLUE};
    border: 1px solid {FIORI_BLUE};
    border-radius: 4px;
    padding: 8px 20px;
    min-height: 36px;
}}
QPushButton#secondaryButton:hover {{
    background-color: {FIORI_LIGHT_BLUE};
}}

QPushButton#dangerButton {{
    background-color: {FIORI_ERROR};
    color: white;
    border: none;
    border-radius: 4px;
    padding: 8px 20px;
    min-height: 36px;
}}
QPushButton#dangerButton:hover {{
    background-color: #990000;
}}

/* ── Tabellen ────────────────────────────────────────────────────────────────── */
QTableWidget {{
    background-color: white;
    border: 1px solid {FIORI_BORDER};
    border-radius: 4px;
    gridline-color: #eeeeee;
    selection-background-color: {FIORI_LIGHT_BLUE};
    selection-color: {FIORI_TEXT};
    alternate-background-color: #fafafa;
}}
QTableWidget::item {{
    padding: 4px 8px;
    border: none;
}}
QTableWidget::item:selected {{
    background-color: {FIORI_LIGHT_BLUE};
    color: {FIORI_TEXT};
}}
QHeaderView::section {{
    background-color: #f0f2f4;
    color: {FIORI_TEXT};
    border: none;
    border-bottom: 1px solid {FIORI_BORDER};
    border-right: 1px solid {FIORI_BORDER};
    padding: 6px 8px;
    font-weight: bold;
    font-size: 12px;
}}

/* ── Eingabefelder ───────────────────────────────────────────────────────────── */
QLineEdit, QTextEdit, QComboBox, QSpinBox, QDateEdit {{
    background-color: white;
    border: 1px solid {FIORI_BORDER};
    border-radius: 4px;
    padding: 6px 10px;
    color: {FIORI_TEXT};
    selection-background-color: {FIORI_LIGHT_BLUE};
}}
QLineEdit:focus, QTextEdit:focus, QComboBox:focus {{
    border-color: {FIORI_BLUE};
    outline: none;
}}
QComboBox::drop-down {{
    border: none;
    width: 24px;
}}
QComboBox::down-arrow {{
    image: none;
    border-left: 5px solid transparent;
    border-right: 5px solid transparent;
    border-top: 6px solid {FIORI_TEXT};
    margin-right: 6px;
}}
QComboBox QAbstractItemView {{
    background-color: white;
    border: 1px solid {FIORI_BORDER};
    selection-background-color: {FIORI_LIGHT_BLUE};
}}

/* ── Warnungs-Banner ─────────────────────────────────────────────────────────── */
QFrame#warningBanner {{
    background-color: #8B0000;
    border-radius: 6px;
    padding: 8px;
    margin-bottom: 8px;
}}
QFrame#warningBanner QLabel {{
    color: white;
    font-weight: bold;
    background: transparent;
    border: none;
}}

/* ── Fortschrittsbalken ──────────────────────────────────────────────────────── */
QProgressBar {{
    border: 1px solid {FIORI_BORDER};
    border-radius: 4px;
    background-color: #e8eaed;
    height: 10px;
    text-align: center;
}}
QProgressBar::chunk {{
    background-color: {FIORI_BLUE};
    border-radius: 3px;
}}

/* ── Scrollbars (schlank, wie Nesk3) ─────────────────────────────────────────── */
QScrollBar:vertical {{
    background: transparent;
    width: 6px;
    margin: 0;
}}
QScrollBar::handle:vertical {{
    background: rgba(53, 74, 94, 100);
    border-radius: 3px;
    min-height: 20px;
}}
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{ height: 0; }}
QScrollBar:horizontal {{
    background: transparent;
    height: 6px;
}}
QScrollBar::handle:horizontal {{
    background: rgba(53, 74, 94, 100);
    border-radius: 3px;
    min-width: 20px;
}}
QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal {{ width: 0; }}

/* ── Trennlinien ─────────────────────────────────────────────────────────────── */
QFrame[frameShape="4"], QFrame[frameShape="5"] {{
    color: {FIORI_BORDER};
}}

/* ── Tool-Tipps ──────────────────────────────────────────────────────────────── */
QToolTip {{
    color: #1b3a5c;
    background-color: #fffde7;
    border: 1px solid #90a4ae;
    padding: 4px 8px;
    border-radius: 4px;
}}

/* ── Statusleiste ────────────────────────────────────────────────────────────── */
QStatusBar {{
    background-color: #f0f2f4;
    color: #666;
    border-top: 1px solid {FIORI_BORDER};
    font-size: 11px;
}}

/* ── GroupBox ─────────────────────────────────────────────────────────────────── */
QGroupBox {{
    font-weight: bold;
    border: 1px solid {FIORI_BORDER};
    border-radius: 6px;
    margin-top: 12px;
    padding-top: 8px;
}}
QGroupBox::title {{
    subcontrol-origin: margin;
    subcontrol-position: top left;
    padding: 0 6px;
    color: {FIORI_TEXT};
    background-color: #f5f6f7;
}}
"""
