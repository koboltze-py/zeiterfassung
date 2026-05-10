"""
gui/main_window.py
Hauptfenster mit Sidebar-Navigation.
Struktur und Design analog zu Nesk3/gui/main_window.py.
"""
import sys
import os
import time
import math

from PySide6.QtWidgets import (
    QMainWindow, QWidget, QHBoxLayout, QVBoxLayout,
    QPushButton, QLabel, QStackedWidget, QFrame,
    QScrollArea, QSizePolicy,
)
from PySide6.QtCore import Qt, QSize, QTimer, QRectF, QPointF
from PySide6.QtGui import (
    QFont, QColor, QBrush, QPainter, QPen,
    QRadialGradient, QLinearGradient, QFontMetricsF,
)

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from config import (
    APP_NAME, APP_VERSION, ORGANISATION,
    FIORI_SIDEBAR_BG, FIORI_BLUE, FIORI_WHITE, FIORI_TEXT,
)
import cd

# ── Animiertes App-Logo (Stil wie Nesk3) ───────────────────────────────────────

class _ZeitAppLogoWidget(QWidget):
    """Animiertes Logo mit 'Z' und DRK-Schriftzug für die Sidebar."""
    W, H = 200, 160

    _RING1  = QColor("#0a6ed1")   # Blau
    _RING2  = QColor("#e9730c")   # Orange (DRK-Warn-Farbe)
    _ACCENT = QColor("#5B8AAA")

    def __init__(self, parent=None):
        super().__init__(parent)
        self._t0 = time.monotonic()
        self.setFixedSize(self.W, self.H)

        self._timer = QTimer(self)
        self._timer.timeout.connect(self.update)
        self._timer.start(40)   # ~25 FPS (schonend)

    def paintEvent(self, event):
        t = time.monotonic() - self._t0
        W, H = float(self.W), float(self.H)

        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setRenderHint(QPainter.RenderHint.TextAntialiasing)

        # Hintergrund (Sidebar-Farbe)
        p.fillRect(0, 0, int(W), int(H), QBrush(QColor(FIORI_SIDEBAR_BG)))

        cx, cy = W / 2, H * 0.40

        # Pulsierender Glow
        glow_alpha = int(20 + 12 * math.sin(t * 1.8))
        glow_r = 30.0
        glow_grad = QRadialGradient(cx, cy, glow_r + 16)
        glow_grad.setColorAt(0.0, QColor(10, 110, 209, glow_alpha * 2))
        glow_grad.setColorAt(0.5, QColor(10, 110, 209, glow_alpha))
        glow_grad.setColorAt(1.0, QColor(10, 110, 209, 0))
        p.setBrush(QBrush(glow_grad))
        p.setPen(Qt.PenStyle.NoPen)
        p.drawEllipse(QRectF(cx - glow_r - 16, cy - glow_r - 16,
                             (glow_r + 16) * 2, (glow_r + 16) * 2))

        # Innerer Kreis
        inner_r = 22.0
        p.setBrush(QBrush(QColor("#2d4155")))
        p.setPen(Qt.PenStyle.NoPen)
        p.drawEllipse(QRectF(cx - inner_r, cy - inner_r,
                             inner_r * 2, inner_r * 2))

        # "Z" in der Mitte
        font_z = QFont("Segoe UI", 13, QFont.Weight.Bold)
        p.setFont(font_z)
        fm_z = QFontMetricsF(font_z)
        zw = fm_z.horizontalAdvance("Z")
        p.setPen(QPen(self._RING1))
        p.drawText(QPointF(cx - zw / 2, cy + fm_z.ascent() / 2 - 2), "Z")

        # Ring 1 (Blau, vorwärts)
        ang1 = (t * 90.0) % 360.0
        r1 = 29.0
        p.setPen(QPen(self._RING1, 2.0, Qt.PenStyle.SolidLine,
                      Qt.PenCapStyle.RoundCap))
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.drawArc(QRectF(cx - r1, cy - r1, r1 * 2, r1 * 2),
                  int(-ang1 * 16), 240 * 16)

        # Ring 2 (Orange, rückwärts)
        ang2 = (180.0 - t * 60.0) % 360.0
        r2 = 35.0
        p.setPen(QPen(self._RING2, 1.4, Qt.PenStyle.SolidLine,
                      Qt.PenCapStyle.RoundCap))
        p.drawArc(QRectF(cx - r2, cy - r2, r2 * 2, r2 * 2),
                  int(-ang2 * 16), 120 * 16)

        # "ZeitApp"-Schriftzug
        ty = cy + 48.0
        font_t = QFont("Segoe UI", 18, QFont.Weight.Light)
        p.setFont(font_t)
        fm_t = QFontMetricsF(font_t)
        text = "ZeitApp"
        tw = fm_t.horizontalAdvance(text)
        tx = cx - tw / 2

        # Basis
        p.setPen(QPen(QColor(180, 210, 235, 130)))
        p.drawText(QPointF(tx, ty), text)

        # Shimmer
        sh_prog = ((t * 0.5) % 1.8) - 0.4
        sh_cx   = tx + sh_prog * (tw + 50) - 10
        sh_w    = tw * 0.28
        sh_grad = QLinearGradient(sh_cx - sh_w, ty - 26, sh_cx + sh_w, ty)
        sh_grad.setColorAt(0.0, QColor(255, 255, 255, 0))
        sh_grad.setColorAt(0.5, QColor(255, 255, 255, 190))
        sh_grad.setColorAt(1.0, QColor(255, 255, 255, 0))
        p.setPen(QPen(QBrush(sh_grad), 0))
        p.drawText(QPointF(tx, ty), text)

        # Untertitel
        font_sub = QFont("Segoe UI", 7)
        p.setFont(font_sub)
        fm_s = QFontMetricsF(font_sub)
        sub = "DRK Kreisverband Köln"
        sw = fm_s.horizontalAdvance(sub)
        p.setPen(QPen(self._ACCENT))
        p.drawText(QPointF(cx - sw / 2, ty + 16), sub)

        p.end()


# ── Sidebar-Button (analog SidebarButton in Nesk3) ────────────────────────────

class SidebarButton(QPushButton):
    def __init__(self, icon: str, text: str, parent=None):
        super().__init__(f"  {icon}  {text}", parent)
        self.setObjectName("navButton")
        self.setCheckable(True)
        self.setMinimumHeight(46)
        self.setFont(QFont("Segoe UI", 12))
        self.setCursor(Qt.CursorShape.PointingHandCursor)

    def setActive(self, active: bool) -> None:
        self.setChecked(active)


# ── Navigations-Einträge ──────────────────────────────────────────────────────

NAV_ITEMS = [
    ("👤", "Mitarbeiter",      "mitarbeiter"),
    ("📋", "Zeiterfassungen",  "zeiterfassung"),
    ("📷", "Scan / Import",    "scan"),
    ("📄", "Bogen drucken",    "bogen"),
]

NAV_TOOLTIPS = [
    "Mitarbeiterstammdaten verwalten (Anlegen, Bearbeiten, Deaktivieren)",
    "Zeiterfassungsbögen und Einträge anzeigen und bearbeiten",
    "PDF-Scan importieren und OCR starten",
    "Druckfertige Zeiterfassungsbögen für einen Monat generieren",
]


# ── Hauptfenster ──────────────────────────────────────────────────────────────

class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle(APP_NAME)
        self.resize(1300, 820)
        self.setMinimumSize(960, 640)
        self._nav_buttons: list[SidebarButton] = []
        self._build_ui()
        self._navigate("zeiterfassung")   # Standardseite

    # ── UI aufbauen ────────────────────────────────────────────────────────────
    def _build_ui(self):
        central = QWidget()
        self.setCentralWidget(central)
        root = QHBoxLayout(central)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        root.addWidget(self._build_sidebar())
        root.addWidget(self._build_content(), stretch=1)

    def _build_sidebar(self) -> QWidget:
        outer = QWidget()
        outer.setFixedWidth(220)
        outer.setStyleSheet(f"background-color: {FIORI_SIDEBAR_BG};")
        outer_layout = QVBoxLayout(outer)
        outer_layout.setContentsMargins(0, 0, 0, 0)
        outer_layout.setSpacing(0)

        # Animiertes Logo
        outer_layout.addWidget(_ZeitAppLogoWidget())

        # Trennlinie
        line = QFrame()
        line.setFrameShape(QFrame.Shape.HLine)
        line.setStyleSheet("color: #4a6480;")
        outer_layout.addWidget(line)

        # Scrollbarer Bereich für Nav-Buttons
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(
            Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        scroll.setVerticalScrollBarPolicy(
            Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        scroll.setStyleSheet("""
            QScrollArea { border: none; background: transparent; }
            QScrollBar:vertical {
                background: transparent; width: 4px;
            }
            QScrollBar::handle:vertical {
                background: rgba(255,255,255,64);
                border-radius: 2px; min-height: 20px;
            }
            QScrollBar::add-line:vertical,
            QScrollBar::sub-line:vertical { height: 0; }
        """)

        sidebar_inner = QWidget()
        sidebar_inner.setStyleSheet(
            f"background-color: {FIORI_SIDEBAR_BG};")
        layout = QVBoxLayout(sidebar_inner)
        layout.setContentsMargins(8, 8, 8, 16)
        layout.setSpacing(4)

        # Nav-Buttons
        for (icon, label, name), tooltip in zip(NAV_ITEMS, NAV_TOOLTIPS):
            btn = SidebarButton(icon, label)
            btn.setToolTip(tooltip)
            btn.clicked.connect(lambda checked, n=name: self._navigate(n))
            self._nav_buttons.append(btn)
            layout.addWidget(btn)

        layout.addStretch()

        # Version
        ver_lbl = QLabel(f"v{APP_VERSION}")
        ver_lbl.setStyleSheet("color: #4a6480; font-size: 10px; padding: 0 8px;")
        layout.addWidget(ver_lbl)

        scroll.setWidget(sidebar_inner)
        outer_layout.addWidget(scroll)
        return outer

    def _build_content(self) -> QWidget:
        frame = QWidget()
        frame.setStyleSheet("background-color: #f5f6f7;")
        layout = QVBoxLayout(frame)
        layout.setContentsMargins(0, 0, 0, 0)

        self._stack = QStackedWidget()

        # Views importieren
        from gui.mitarbeiter_view   import MitarbeiterView
        from gui.zeiterfassung_view import ZeiterfassungView
        from gui.scan_view          import ScanView
        from gui.bogen_view         import BogenView

        self._views: dict[str, QWidget] = {
            "mitarbeiter":   MitarbeiterView(),
            "zeiterfassung": ZeiterfassungView(),
            "scan":          ScanView(),
            "bogen":         BogenView(),
        }
        for view in self._views.values():
            self._stack.addWidget(view)

        layout.addWidget(self._stack)
        return frame

    # ── Navigation ─────────────────────────────────────────────────────────────
    def _navigate(self, name: str) -> None:
        view = self._views.get(name)
        if view:
            self._stack.setCurrentWidget(view)

        names = [item[2] for item in NAV_ITEMS]
        for i, btn in enumerate(self._nav_buttons):
            btn.setActive(names[i] == name)

        # Titel in Statusleiste
        labels = {item[2]: item[1] for item in NAV_ITEMS}
        self.setWindowTitle(f"{APP_NAME}  –  {labels.get(name, '')}")
