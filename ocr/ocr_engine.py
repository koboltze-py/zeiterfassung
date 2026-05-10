"""
ocr/ocr_engine.py
EasyOCR-Wrapper für Text-Erkennung (Name, Personalnummer, Datumsspalte) aus Bogen-Header.

Der Reader wird einmalig initialisiert (~5 Sek. beim ersten Mal).
"""
import re
import numpy as np

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from config import OCR_LANGUAGES, OCR_GPU

# Lazy-Singleton: erst bei Bedarf initialisieren
_reader = None


def get_reader():
    """Gibt den EasyOCR-Reader zurück (einmaliger Init). Thread-sicher per GIL."""
    global _reader
    if _reader is None:
        import easyocr
        _reader = easyocr.Reader(OCR_LANGUAGES, gpu=OCR_GPU)
    return _reader


def _parse_datum(text: str, jahr: int) -> str | None:
    """Parst '01.01.' / '1.1' / '01.01' → 'dd.mm.YYYY'. None wenn nicht parsbar."""
    m = re.search(r'(\d{1,2})[.,](\d{1,2})', text)
    if not m:
        return None
    day, month = int(m.group(1)), int(m.group(2))
    if not (1 <= day <= 31 and 1 <= month <= 12):
        return None
    return f"{day:02d}.{month:02d}.{jahr}"


def extract_row_dates(
    cv_image: np.ndarray,
    x_left: float, y_top_px: float,
    x_right: float, y_bottom_px: float,
    jahr: int,
    dpi: int = 300,
) -> dict[tuple[int, int], str | None]:
    """
    Liest die Datumswerte aus der Datumsspalte des Bogens per EasyOCR.

    Args:
        cv_image:   BGR-Bild der Scan-Seite.
        x_left, y_top_px, x_right, y_bottom_px: Registrierungsmarken in Pixeln.
        jahr:       Jahr des Bogens (z.B. 2026).

    Returns:
        dict (woche_idx, row_idx) → 'dd.mm.YYYY' oder None.
    """
    from ocr.checkbox_detector import (
        HEADER_Y_MM, BLOCK_HEIGHT_MM, ROW_HEIGHT_MM,
        LEFT_MARK_MM, RIGHT_MARK_MM, TOP_MARK_MM, BOTTOM_MARK_MM,
    )

    # Datumsspalte: COL_DATUM_MM=12 bis COL_WTAG_MM=27 (aus bogen_generator)
    COL_DATUM_MM = 12.0
    COL_WTAG_MM  = 27.0

    area_w = x_right - x_left
    area_h = y_bottom_px - y_top_px
    span_x = RIGHT_MARK_MM - LEFT_MARK_MM   # 194mm
    span_y = BOTTOM_MARK_MM - TOP_MARK_MM   # 269mm

    def to_px_x(mm: float) -> float:
        return x_left + (mm - LEFT_MARK_MM) / span_x * area_w

    def to_px_y(mm: float) -> float:
        return y_top_px + (mm - TOP_MARK_MM) / span_y * area_h

    # Pixel-ROI der Datumsspalte (etwas breiter für bessere OCR-Genauigkeit)
    dx1 = int(max(0, to_px_x(COL_DATUM_MM) - 4))
    dx2 = int(min(cv_image.shape[1], to_px_x(COL_WTAG_MM) + 4))

    # Y-Bereich: erste Zeile Woche 1 bis letzte Zeile Woche 5
    first_row_top_mm = HEADER_Y_MM
    last_row_bot_mm  = HEADER_Y_MM + 4 * BLOCK_HEIGHT_MM + 7 * ROW_HEIGHT_MM
    strip_y1 = int(max(0, to_px_y(first_row_top_mm) - 4))
    strip_y2 = int(min(cv_image.shape[0], to_px_y(last_row_bot_mm) + 4))

    datum_strip = cv_image[strip_y1:strip_y2, dx1:dx2]
    if datum_strip.size == 0:
        return {}

    # Zeilen-Mapping: (woche_idx, row_idx) → (y_strip_top, y_strip_bot)
    row_bounds: list[tuple[float, float, int, int]] = []
    for w in range(5):
        for r in range(7):
            rt_mm = HEADER_Y_MM + w * BLOCK_HEIGHT_MM + r * ROW_HEIGHT_MM
            rb_mm = rt_mm + ROW_HEIGHT_MM
            y_t = to_px_y(rt_mm) - strip_y1
            y_b = to_px_y(rb_mm) - strip_y1
            row_bounds.append((y_t, y_b, w, r))

    # EasyOCR: nur Ziffern und Punkte erlauben (Datumsformat "dd.mm.")
    reader = get_reader()
    ocr_results = reader.readtext(
        datum_strip, detail=1, paragraph=False,
        allowlist='0123456789.,'
    )

    result: dict[tuple[int, int], str | None] = {}
    for (bbox, text, conf) in ocr_results:
        if conf < 0.25:
            continue
        # Mittelpunkt-Y der erkannten Textbox im Strip
        mid_y = (bbox[0][1] + bbox[2][1]) / 2.0
        for (y_t, y_b, w, r) in row_bounds:
            # Etwas Toleranz nach oben/unten
            tolerance = (y_b - y_t) * 0.4
            if (y_t - tolerance) <= mid_y <= (y_b + tolerance):
                parsed = _parse_datum(text, jahr)
                if parsed and (w, r) not in result:
                    result[(w, r)] = parsed
                break

    return result


_GERMAN_MONTHS: dict[str, int] = {
    'januar': 1, 'februar': 2, 'maerz': 3, 'märz': 3, 'marz': 3,
    'april': 4, 'mai': 5, 'juni': 6, 'juli': 7, 'august': 8,
    'september': 9, 'oktober': 10, 'november': 11, 'dezember': 12,
}


def extract_header_fields(cv_image: np.ndarray,
                           dpi: int = 300) -> dict:
    """
    Liest Name, Personalnummer, Monat und Jahr aus dem Kopfbereich (obere 15%).

    Returns:
        {"name": str, "personal_nr": str, "confidence": float,
         "monat": int|None, "jahr": int|None}
    """
    h, _ = cv_image.shape[:2]
    header_roi = cv_image[:int(h * 0.15), :]

    reader  = get_reader()
    results = reader.readtext(header_roi, detail=1, paragraph=False)

    name        = ""
    personal_nr = ""
    monat: int | None = None
    jahr:  int | None = None

    texts: list[tuple[str, float]] = [
        (str(text).strip(), float(conf))
        for (_, text, conf) in results
        if float(conf) > 0.3
    ]

    # Alle Texte auf Jahr prüfen (für Kombination mit Monat)
    all_text = " ".join(t for t, _ in texts).lower()
    yr_match = re.search(r'20(\d{2})', all_text)
    if yr_match:
        jahr = int(yr_match.group())

    for text, _ in texts:
        lower = text.lower()
        # Monat: deutschen Monatsnamen suchen
        for mname, mnum in _GERMAN_MONTHS.items():
            if mname in lower:
                monat = mnum
                # Jahr kann auch im selben Token stehen
                if jahr is None:
                    m = re.search(r'20\d{2}', text)
                    if m:
                        jahr = int(m.group())
                break
        # Personalnummer: rein numerisch oder Muster wie "P-1234"
        if re.search(r'\d{4,}', text):
            personal_nr = re.sub(r'[^\d\-]', '', text)
        elif len(text) > 3 and not text.isdigit():
            if len(text) > len(name):
                name = text

    avg_conf = (sum(c for _, c in texts) / len(texts)) if texts else 0.0

    return {
        "name":        name,
        "personal_nr": personal_nr,
        "confidence":  avg_conf,
        "monat":       monat,
        "jahr":        jahr,
    }
