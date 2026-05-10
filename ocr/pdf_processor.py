"""
ocr/pdf_processor.py
Vollständige OCR-Pipeline: PDF → DB.

Ablauf:
  1. PDF → Bilder (pdf2image, 300 DPI)
  2. Texterkennung im Header (EasyOCR)
  3. Checkbox-Erkennung (OpenCV)
  4. Ergebnisse in SQLite-Datenbank speichern
"""
import json
import numpy as np
import cv2

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from config import POPPLER_PATH, SCAN_DPI
from database.db_manager import get_connection
from utils.models import DIENST_STUNDEN


def pdf_to_images(pdf_path: str, dpi: int = None) -> list[np.ndarray]:
    """
    Wandelt jede Seite der PDF in ein OpenCV-kompatibles BGR-numpy-Array um.
    DPI-Minimum für zuverlässige OCR ist 300.

    Args:
        pdf_path: Pfad zur PDF-Datei.
        dpi:      Auflösung; defaults to SCAN_DPI aus config.

    Returns:
        Liste von BGR-Arrays (je Seite eine).
    """
    from pdf2image import convert_from_path

    if dpi is None:
        dpi = SCAN_DPI

    pil_images = convert_from_path(
        pdf_path, dpi=dpi, poppler_path=POPPLER_PATH
    )
    cv_images: list[np.ndarray] = []
    for pil_img in pil_images:
        arr = np.array(pil_img.convert("RGB"))
        cv_images.append(cv2.cvtColor(arr, cv2.COLOR_RGB2BGR))
    return cv_images


def process_scan(pdf_path: str,
                 mitarbeiter_id: int,
                 monat: int,
                 jahr: int) -> int:
    """
    Vollständige Pipeline: PDF → Datenbank.

    Ablauf:
      - PDF in Bild umwandeln
      - Header-Felder per EasyOCR lesen
      - Checkboxen per OpenCV erkennen
      - Bogen + Einträge in DB speichern (INSERT OR UPDATE)
      - OCR-Log schreiben

    Returns:
        bogen_id (int)

    Raises:
        ValueError: Wenn PDF leer oder nicht lesbar ist.
    """
    import sys, os
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    from ocr.checkbox_detector import detect_checkboxes, debug_annotate, WEEKDAYS, find_registration_marks
    from ocr.ocr_engine import extract_header_fields, extract_row_dates
    from pdf_gen.bogen_generator import get_month_weeks
    from datetime import date as _date

    images = pdf_to_images(pdf_path)
    if not images:
        raise ValueError("PDF enthält keine Seiten oder konnte nicht geladen werden.")

    img = images[0]     # Bogen = 1 Seite

    # Debug-Bild speichern (hilft bei Diagnose)
    try:
        debug_img = debug_annotate(img)
        cv2.imwrite(os.path.join(
            os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
            'output', 'debug_scan_last.png'
        ), debug_img)
    except Exception:
        pass

    # 1. Texterkennung Header
    header = extract_header_fields(img)

    # Registrierungsmarken bestimmen (einmalig, wird für Datum-OCR und Checkbox-Erkennung genutzt)
    gray_img = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    x_left, y_top_px, x_right, y_bottom_px = find_registration_marks(gray_img)

    # 2. Checkbox-Erkennung
    checkbox_results = detect_checkboxes(img)

    # 3. Datum per OCR lesen; berechnetes Datum als Fallback / Plausibilitätsprüfung
    ocr_dates = extract_row_dates(img, x_left, y_top_px, x_right, y_bottom_px, jahr)

    weeks = get_month_weeks(jahr, monat)
    date_map: dict[tuple[int, int], str | None] = {}
    for w_idx, week_dates in enumerate(weeks):
        for r_idx, day_date in enumerate(week_dates):
            ocr_datum = ocr_dates.get((w_idx, r_idx))
            if ocr_datum and day_date:
                # Plausibilitätsprüfung: OCR-Datum darf max. 2 Tage vom berechneten abweichen
                try:
                    from datetime import datetime as _dt
                    ocr_d = _dt.strptime(ocr_datum, "%d.%m.%Y").date()
                    diff = abs((ocr_d - day_date).days)
                    date_map[(w_idx, r_idx)] = ocr_datum if diff <= 2 else day_date.strftime("%d.%m.%Y")
                except ValueError:
                    date_map[(w_idx, r_idx)] = day_date.strftime("%d.%m.%Y")
            elif ocr_datum:
                date_map[(w_idx, r_idx)] = ocr_datum
            else:
                # Fallback: aus Monat/Jahr berechnen
                date_map[(w_idx, r_idx)] = day_date.strftime("%d.%m.%Y") if day_date else None

    # Wochentag → row_idx
    wtag_to_idx = {wtag: idx for idx, wtag in enumerate(WEEKDAYS)}

    # Monat/Jahr aus OCR ggf. überschreiben
    if header.get("monat") and header.get("jahr"):
        monat = header["monat"]
        jahr  = header["jahr"]

    has_error = any(r.dienst_typ in ("F", "A") for r in checkbox_results)

    with get_connection() as conn:
        # Bogen anlegen oder bei Rescan aktualisieren
        conn.execute(
            """INSERT INTO zeiterfassungs_bogen
                   (mitarbeiter_id, monat, jahr, scan_pfad, ocr_timestamp, hat_fehler)
               VALUES (?, ?, ?, ?, datetime('now'), ?)
               ON CONFLICT(mitarbeiter_id, monat, jahr) DO UPDATE SET
                   scan_pfad      = excluded.scan_pfad,
                   ocr_timestamp  = excluded.ocr_timestamp,
                   hat_fehler     = excluded.hat_fehler""",
            (mitarbeiter_id, monat, jahr, pdf_path, int(has_error))
        )

        bogen_id: int = conn.execute(
            """SELECT id FROM zeiterfassungs_bogen
               WHERE mitarbeiter_id=? AND monat=? AND jahr=?""",
            (mitarbeiter_id, monat, jahr)
        ).fetchone()[0]

        # Alte Einträge löschen (Rescan)
        conn.execute(
            "DELETE FROM zeiterfassung_eintrag WHERE bogen_id=?",
            (bogen_id,)
        )

        # Einträge speichern
        for cb in checkbox_results:
            woche_idx = cb.woche_nr - 1
            row_idx   = wtag_to_idx.get(cb.wochentag, 0)
            datum_str = date_map.get((woche_idx, row_idx))  # bereits String oder None

            stunden   = DIENST_STUNDEN.get(cb.dienst_typ) if cb.dienst_typ else None
            ist_fehler = 1 if cb.dienst_typ in ("F", "A") else 0

            conn.execute(
                """INSERT INTO zeiterfassung_eintrag
                       (bogen_id, woche_nr, wochentag, datum, dienst_typ,
                        stunden, hat_fehler)
                   VALUES (?, ?, ?, ?, ?, ?, ?)""",
                (bogen_id, cb.woche_nr, cb.wochentag, datum_str,
                 cb.dienst_typ, stunden, ist_fehler)
            )

        # OCR-Log
        rohdaten = json.dumps([
            {"woche": r.woche_nr, "tag": r.wochentag,
             "typ": r.dienst_typ, "conf": round(r.confidence, 3)}
            for r in checkbox_results
        ], ensure_ascii=False)

        conn.execute(
            """INSERT INTO ocr_log
                   (bogen_id, datei_pfad, erkannter_name, confidence_name, rohdaten_json)
               VALUES (?, ?, ?, ?, ?)""",
            (bogen_id, pdf_path,
             header["name"], header["confidence"], rohdaten)
        )

    return bogen_id, monat, jahr
