"""
Konfigurationsdatei für ZeitApp
DRK Kreisverband Köln – Zeiterfassung
"""
import os
import sys

# ── Basispfad ─────────────────────────────────────────────────────────────────
def _find_base_dir() -> str:
    if getattr(sys, "frozen", False):
        return os.path.dirname(sys.executable)
    return os.path.dirname(os.path.abspath(__file__))

BASE_DIR = _find_base_dir()

# ── Datenbank ─────────────────────────────────────────────────────────────────
_DB_DIR  = os.path.join(BASE_DIR, "database", "data")
os.makedirs(_DB_DIR, exist_ok=True)
DB_PATH  = os.path.join(_DB_DIR, "zeitapp.db")

# ── PDF / OCR ─────────────────────────────────────────────────────────────────
# Poppler-Pfad für pdf2image (Windows)
POPPLER_PATH = r"C:\Daten\App Zeiterfassung\ZeitApp\poppler\Library\bin"

# DPI für Scan-Verarbeitung. 300 = Minimum, 400 = besser für Handschrift
SCAN_DPI = 300

# OCR-Engine Sprachen
OCR_LANGUAGES = ["de", "en"]

# GPU für EasyOCR (True wenn CUDA verfügbar)
OCR_GPU = False

# ── Ausgabe-Pfade ─────────────────────────────────────────────────────────────
OUTPUT_DIR = os.path.join(BASE_DIR, "output")
os.makedirs(OUTPUT_DIR, exist_ok=True)

# ── App-Metadaten ─────────────────────────────────────────────────────────────
APP_NAME     = "ZeitApp"
APP_VERSION  = "1.0.0"
ORGANISATION = "DRK Kreisverband Köln e.V."

# ── SAP Fiori Design-Farben (wie Nesk3) ──────────────────────────────────────
FIORI_BLUE        = "#0a6ed1"
FIORI_LIGHT_BLUE  = "#eef4fa"
FIORI_TEXT        = "#32363a"
FIORI_BORDER      = "#d9d9d9"
FIORI_SUCCESS     = "#107e3e"
FIORI_WARNING     = "#e9730c"
FIORI_ERROR       = "#bb0000"
FIORI_WHITE       = "#ffffff"
FIORI_SIDEBAR_BG  = "#354a5e"
