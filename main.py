"""
main.py – Einstiegspunkt für ZeitApp
DRK Kreisverband Köln – Digitale Zeiterfassung
"""
import sys
import os

# Projektstamm in sys.path aufnehmen (für direkte Script-Ausführung)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from PySide6.QtWidgets import QApplication, QSplashScreen, QLabel
from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QPixmap, QFont, QColor

from config import APP_NAME, APP_VERSION, ORGANISATION
from database.db_manager import initialize_db
import cd


def main():
    # ── App initialisieren ────────────────────────────────────────────────────
    app = QApplication(sys.argv)
    app.setApplicationName(APP_NAME)
    app.setApplicationVersion(APP_VERSION)
    app.setOrganizationName(ORGANISATION)

    # Globales Stylesheet (Corporate Design aus cd.py)
    app.setStyleSheet(cd.get_stylesheet())

    # ── Datenbank initialisieren ──────────────────────────────────────────────
    try:
        initialize_db()
    except Exception as exc:
        from PySide6.QtWidgets import QMessageBox
        QMessageBox.critical(
            None, "Datenbankfehler",
            f"Datenbank konnte nicht initialisiert werden:\n{exc}"
        )
        sys.exit(1)

    # ── Hauptfenster ──────────────────────────────────────────────────────────
    from gui.main_window import MainWindow
    window = MainWindow()
    window.show()

    sys.exit(app.exec())


if __name__ == "__main__":
    main()
