"""
ocr/checkbox_detector.py
OpenCV-basierte Checkbox-Erkennung für Zeiterfassungsbögen.

WICHTIG: Die Koordinaten-Konstanten hier MÜSSEN mit
pdf_gen/bogen_generator.py übereinstimmen!
Beide Dateien zusammen öffnen, wenn Koordinaten geändert werden.
"""
import cv2
import numpy as np
from dataclasses import dataclass


@dataclass
class CheckboxResult:
    woche_nr:   int
    wochentag:  str           # 'Mo'..'So'
    dienst_typ: str | None    # 'T','T10','T8','N','N10','A','F' oder None
    confidence: float         # 0.0–1.0 (Füllgrad des angekreuzten Feldes)


# ── Gitter-Konstanten ─────────────────────────────────────────────────────────
# MÜSSEN mit bogen_generator.py übereinstimmen!
CHECKBOX_COLS_MM: list[float] = [72, 83, 94, 105, 116, 127, 138]
DIENST_LABELS:    list[str]   = ["T", "T10", "T8", "N", "N10", "A", "F"]
ROW_HEIGHT_MM:    float       = 5.0
CHECKBOX_SIZE_MM: float       = 3.8
HEADER_Y_MM:      float       = 48.5     # mm ab Seitenoberrand bis OBERKANTE erster Datenzeile
BLOCK_HEIGHT_MM:  float       = 4.5 + 7 * ROW_HEIGHT_MM + 1.0   # Kopf + 7 Zeilen + Gap
WEEKDAYS:         list[str]   = ["Mo", "Di", "Mi", "Do", "Fr", "Sa", "So"]

# Schwellwerte für den Kreisfüll-Score (lokaler Außenring-Kontrast)
# Ausgefüllter Kreis: 0.25–0.90, leerer Kreisumriss: 0.00–0.08
# Gradient-bedingte Hintergrundschwankungen liegen bei 0.09–0.20 (F-Spalte).
FILL_THRESHOLD_ABS  = 0.12   # Absolutes Minimum (Background ≤0.12 nach Rauschmodell)
FILL_THRESHOLD_REL  = 1.70   # Sieger muss 1.7× Mittelwert der übrigen Spalten sein
FILL_THRESHOLD_SURE = 0.25   # Über 25%: sicher ausgefüllt (kein Relativvergleich nötig)

# ── Registrierungsmarken-Positionen in mm (ab Seite oben-links) ───────────────
# Abgeleitet aus bogen_generator.draw_registration_marks():
#   x = MARGIN_L - 2mm = 10mm
#   y = MARGIN_B = 10mm (von Seitenunterkante)
#   w = content_w + 4mm = 194mm
#   h = MARGIN_T - MARGIN_B - 8mm = 269mm
#   REG_MARK_SIZE = 5mm
#   → Oberkante oben-Marken: 297 - (10+269) = 18mm ab Seitenoberrand
#   → Unterkante unten-Marken: 297 - 10 = 287mm ab Seitenoberrand
#   → Linke Kante: 10mm / Rechte Kante: 10+194 = 204mm ab Seitenlinksrand
LEFT_MARK_MM   = 10.0
RIGHT_MARK_MM  = 204.0
TOP_MARK_MM    = 18.0
BOTTOM_MARK_MM = 287.0


def mm_to_px(mm_val: float, dpi: int = 300) -> int:
    return int(mm_val / 25.4 * dpi)


def find_registration_marks(gray: np.ndarray,
                             dpi: int = 300) -> tuple[float, float, float, float]:
    """
    Findet die 4 Ecken-Registrierungsmarken (schwarze Quadrate, ~5mm).
    Gibt (x_left, y_top, x_right, y_bottom) in Pixeln zurueck.

    Strategie:
    - Suche nur in den aeusseren 30mm jeder Ecke (Checkboxen im Inhalt werden ausgeschlossen).
    - Marken muessen nahezu vollstaendig schwarz gefuellt sein (fill >= 0.4).
    - Untere Marken als primaere Kalibrierungsquelle; y_top extrapoliert falls noetig.
    """
    px_per_mm  = dpi / 25.4
    mark_px    = mm_to_px(5, dpi)       # ~59px bei 300 DPI
    search_px  = int(30 * px_per_mm)    # 30mm Suchradius in jeder Ecke
    img_h, img_w = gray.shape

    _, binary = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)
    kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (3, 3))
    binary = cv2.morphologyEx(binary, cv2.MORPH_OPEN, kernel)

    min_sz = mark_px * 0.45   # ~26px: nicht zu streng (Scanverzerrung)
    max_sz = mark_px * 1.65   # ~97px

    # Suchregionen pro Ecke (ry1,ry2,rx1,rx2) im Gesamt-Bild
    regions = {
        "TL": (0,           search_px, 0,                search_px),
        "TR": (0,           search_px, img_w - search_px, img_w),
        "BL": (img_h - search_px, img_h, 0,              search_px),
        "BR": (img_h - search_px, img_h, img_w - search_px, img_w),
    }

    quadrants: dict = {}
    for q, (ry1, ry2, rx1, rx2) in regions.items():
        roi_bin = binary[ry1:ry2, rx1:rx2]
        cnts, _ = cv2.findContours(roi_bin, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        best      = None
        best_dist = float("inf")

        for cnt in cnts:
            x, y, w, h = cv2.boundingRect(cnt)
            if h == 0:
                continue
            aspect = w / h
            if not (0.50 < aspect < 1.70 and min_sz < w < max_sz and min_sz < h < max_sz):
                continue
            # Fuellgrad pruefen: Registrierungsmarken sind vollstaendig schwarz
            roi_m = roi_bin[y:y+h, x:x+w]
            fill = int(np.count_nonzero(roi_m)) / roi_m.size if roi_m.size > 0 else 0
            if fill < 0.40:   # Gedruckte Checkboxen haben nur ~15-20% Fuellgrad
                continue
            cx, cy = x + w // 2, y + h // 2
            # Abstand zur naechstliegenden Bildecke (in Bildkoordinaten)
            if   q == "TL": dist = float(cx**2 + cy**2)**0.5
            elif q == "TR": dist = float((rx2-rx1-cx)**2 + cy**2)**0.5
            elif q == "BL": dist = float(cx**2 + (ry2-ry1-cy)**2)**0.5
            else:            dist = float((rx2-rx1-cx)**2 + (ry2-ry1-cy)**2)**0.5
            if dist < best_dist:
                best_dist = dist
                quadrants[q] = (rx1+x, ry1+y, rx1+x+w, ry1+y+h)

    found_bot = [quadrants[q] for q in ("BL", "BR") if q in quadrants]
    found_top = [quadrants[q] for q in ("TL", "TR") if q in quadrants]
    found_all = list(quadrants.values())

    if found_bot:
        x_left   = float(min([v[0] for v in found_bot] + [v[0] for v in found_top]))
        x_right  = float(max([v[2] for v in found_bot] + [v[2] for v in found_top]))
        y_bottom = float(max(v[3] for v in found_bot))
        span_px  = x_right - x_left
        scale    = (span_px / (RIGHT_MARK_MM - LEFT_MARK_MM)
                    if span_px > 100 else px_per_mm)
        y_top    = (float(min(v[1] for v in found_top))
                    if found_top
                    else y_bottom - (BOTTOM_MARK_MM - TOP_MARK_MM) * scale)
        return float(x_left), float(y_top), float(x_right), float(y_bottom)

    if len(found_all) >= 2:
        return (float(min(v[0] for v in found_all)),
                float(min(v[1] for v in found_all)),
                float(max(v[2] for v in found_all)),
                float(max(v[3] for v in found_all)))

    # Letzter Fallback: DPI-basiert
    return (float(int(LEFT_MARK_MM   * px_per_mm)),
            float(int(TOP_MARK_MM    * px_per_mm)),
            float(int(RIGHT_MARK_MM  * px_per_mm)),
            float(int(BOTTOM_MARK_MM * px_per_mm)))

def measure_fill_ratio(roi_gray: np.ndarray,
                       cx: int | None = None,
                       cy: int | None = None,
                       r: int | None = None) -> float:
    """
    Misst den Füllgrad einer runden Checkbox via lokalem Kontrast.

    Strategie:
    - Innere Messzone: Kreisinneres (Radius r-3, ohne den gedruckten Ring)
    - Äußere Referenzzone: Ringbereich r+3 bis r+8 (reines Papier außerhalb)
    - Füllgrad = (Papier-Mittelwert - Innen-Mittelwert) / (Papier - Tinte_Min)

    Vorteile: Vollständig lokal kalibriert → robust gegen Helligkeitsgradienten,
    verschiedene Papierhelligkeit und Scanner-Inhomogenität.

    Leerer Kreis:      Score ~0.00–0.05  (Innen ≈ Außen)
    Ausgefüllter Kreis: Score ~0.40–0.90  (Innen deutlich dunkler als Außen)

    WICHTIG: Das ROI muss groß genug sein um den Außenring einzuschließen.
    Mindest-MARGIN im Aufrufer: r + 8 + Reserve. Mit MARGIN=10 und r=22 → 64px ROI.
    """
    if roi_gray.size == 0:
        return 0.0
    h, w = roi_gray.shape[:2]

    cx_: int = cx if cx is not None else w // 2
    cy_: int = cy if cy is not None else h // 2
    r_: int  = r  if r  is not None else min(cx_, cy_, w - cx_, h - cy_)

    blurred = cv2.GaussianBlur(roi_gray, (3, 3), 0)

    # Innere Messzone: Kreisinneres ohne gedruckten Ring
    r_inner: int = max(1, r_ - 3)
    inner_mask = np.zeros((h, w), dtype=np.uint8)
    cv2.circle(inner_mask, (cx_, cy_), r_inner, 255, -1)
    inner_pixels = blurred[inner_mask > 0]
    if len(inner_pixels) == 0:
        return 0.0
    inner_mean = float(np.mean(inner_pixels))

    # Äußere Referenzzone: Papier direkt außerhalb des gedruckten Rings
    r_ref_inner = r_ + 3          # soeben außerhalb der Tintenkante
    r_ref_outer = min(r_ + 8, min(cx_, cy_, w - cx_ - 1, h - cy_ - 1))
    ref_mask = np.zeros((h, w), dtype=np.uint8)
    if r_ref_outer > r_ref_inner:
        cv2.circle(ref_mask, (cx_, cy_), r_ref_outer, 255, -1)
        cv2.circle(ref_mask, (cx_, cy_), r_ref_inner, 0, -1)
    ref_pixels = blurred[ref_mask > 0]

    if len(ref_pixels) < 10:
        # Fallback: Ecken des ROI als Papierreferenz
        cs = max(3, min(5, w // 8, h // 8))
        corner_vals: list[float] = []
        for y_sl, x_sl in [
            (slice(0, cs), slice(0, cs)),
            (slice(0, cs), slice(w - cs, w)),
            (slice(h - cs, h), slice(0, cs)),
            (slice(h - cs, h), slice(w - cs, w)),
        ]:
            region = blurred[y_sl, x_sl]
            if region.size > 0:
                corner_vals.extend(region.flatten().tolist())
        paper_mean = float(np.percentile(corner_vals, 90)) if corner_vals else 240.0
    else:
        # 90. Perzentil: robust gegen einzelne Artefakte im Referenzring
        paper_mean = float(np.percentile(ref_pixels, 90))

    # Normierter Kontrast: (Papier - Innen) / (Papier - max_Tinte)
    # max_Tinte = 30 (fast schwarz bei Laserscanner)
    denominator = max(paper_mean - 30.0, 1.0)
    fill = (paper_mean - inner_mean) / denominator
    return max(0.0, fill)


def detect_checkboxes(cv_image: np.ndarray,
                      dpi: int = 300) -> list[CheckboxResult]:
    """
    Hauptfunktion: Liest alle Checkboxen aus einem Bogen-Bild.
    Gibt eine Liste von CheckboxResult-Objekten zurück (5 Wochen × 7 Tage).
    """
    gray_raw = cv2.cvtColor(cv_image, cv2.COLOR_BGR2GRAY)
    x_left, y_top, x_right, y_bottom = find_registration_marks(gray_raw, dpi)

    # CLAHE nur für die Registrierungsmarken-Suche (bessere Kantenerkennung).
    # Für die Füllgrad-Messung wird gray_raw verwendet – CLAHE verstärkt
    # Scanner-Rauschen in kleinen ROIs und verfälscht den mittleren Grauwert.
    clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(16, 16))
    gray  = clahe.apply(gray_raw)  # nur für HoughCircles / find_registration_marks

    area_w = x_right - x_left
    area_h = y_bottom - y_top

    results: list[CheckboxResult] = []
    box_px  = mm_to_px(CHECKBOX_SIZE_MM, dpi)
    mark_span_x = RIGHT_MARK_MM  - LEFT_MARK_MM    # 194mm
    mark_span_y = BOTTOM_MARK_MM - TOP_MARK_MM      # 269mm

    for woche_idx in range(5):
        for row_idx, wtag in enumerate(WEEKDAYS):
            # Oberkante der Zeile in mm ab Seitenoberrand
            row_top_mm = (HEADER_Y_MM
                          + woche_idx * BLOCK_HEIGHT_MM
                          + row_idx   * ROW_HEIGHT_MM)

            # Checkbox-Mitte in mm ab Seitenoberrand
            row_y_mm = row_top_mm + ROW_HEIGHT_MM / 2.0

            # Pixel-Y: kalibriert gegen Registrierungsmarken
            row_y_px = y_top + int(
                (row_y_mm - TOP_MARK_MM) / mark_span_y * area_h
            )

            # Alle Füllgrade der Zeile sammeln
            row_fills: list[float] = []

            for label, col_x_mm in zip(DIENST_LABELS, CHECKBOX_COLS_MM):
                cb_center_x_mm = col_x_mm + CHECKBOX_SIZE_MM / 2.0
                # Kreiszentrum aus bekannten Bogen-Koordinaten (kalibriert)
                cx_exp = int(x_left + (cb_center_x_mm - LEFT_MARK_MM) / mark_span_x * area_w)
                cy_exp = int(row_y_px)
                exp_r  = box_px // 2

                # ROI: Kreisfläche + 10px Rand (Platz für Außenring-Referenz in measure_fill_ratio)
                # Außenring liegt bei r+3..r+8 vom Zentrum; MARGIN=10 stellt sicher,
                # dass der Ring vollständig im ROI liegt (r+8 < exp_r+MARGIN).
                MARGIN = 10
                x1 = int(max(0, cx_exp - exp_r - MARGIN))
                y1 = int(max(0, cy_exp - exp_r - MARGIN))
                x2 = int(min(gray_raw.shape[1], cx_exp + exp_r + MARGIN))
                y2 = int(min(gray_raw.shape[0], cy_exp + exp_r + MARGIN))

                if x2 <= x1 or y2 <= y1:
                    row_fills.append(0.0)
                    continue

                # gray_raw: unkomprimierte Graustufen ohne CLAHE-Kontrastverstärkung
                roi = gray_raw[y1:y2, x1:x2]
                if roi.size == 0:
                    row_fills.append(0.0)
                    continue

                cx_roi = cx_exp - x1
                cy_roi = cy_exp - y1
                row_fills.append(measure_fill_ratio(roi, cx_roi, cy_roi, exp_r))

            # Gewinner mit relativem Schwellwert bestimmen
            best_fill  = 0.0
            best_label = None

            if row_fills:
                max_fill = max(row_fills)
                max_idx  = row_fills.index(max_fill)

                # Mittelwert der übrigen Spalten (ohne Sieger)
                others = [f for i, f in enumerate(row_fills) if i != max_idx]
                mean_others = sum(others) / len(others) if others else 0.0

                # Sieger annehmen wenn: absolutes Minimum UND
                # deutlich höher als Umgebungsrauschen (relativ) ODER sehr sicher (absolut)
                is_winner = (
                    max_fill >= FILL_THRESHOLD_ABS
                    and (
                        max_fill >= FILL_THRESHOLD_SURE
                        or (mean_others > 0 and max_fill >= FILL_THRESHOLD_REL * mean_others)
                    )
                )

                if is_winner:
                    best_fill  = max_fill
                    best_label = DIENST_LABELS[max_idx]

            results.append(CheckboxResult(
                woche_nr   = woche_idx + 1,
                wochentag  = wtag,
                dienst_typ = best_label,
                confidence = best_fill,
            ))

    return results


def debug_annotate(cv_image: np.ndarray, dpi: int = 300) -> np.ndarray:
    """
    Gibt ein Bild zurück, auf dem alle erkannten Checkbox-Positionen
    und die Registrierungsmarken eingezeichnet sind.
    Zum Debugging: speichere das Ergebnis mit cv2.imwrite('debug.png', img).
    """
    out = cv_image.copy()
    gray = cv2.cvtColor(cv_image, cv2.COLOR_BGR2GRAY)
    x_left, y_top, x_right, y_bottom = find_registration_marks(gray, dpi)
    area_w = x_right - x_left
    area_h = y_bottom - y_top
    mark_span_x = RIGHT_MARK_MM - LEFT_MARK_MM
    mark_span_y = BOTTOM_MARK_MM - TOP_MARK_MM
    box_px = mm_to_px(CHECKBOX_SIZE_MM, dpi)

    # Registrierungsmarken-Bereich
    cv2.rectangle(out, (int(x_left), int(y_top)),
                  (int(x_right), int(y_bottom)), (0, 0, 255), 2)

    for woche_idx in range(5):
        for row_idx, wtag in enumerate(WEEKDAYS):
            row_top_mm = (HEADER_Y_MM
                          + woche_idx * BLOCK_HEIGHT_MM
                          + row_idx   * ROW_HEIGHT_MM)
            row_y_mm = row_top_mm + ROW_HEIGHT_MM / 2.0
            row_y_px = y_top + int(
                (row_y_mm - TOP_MARK_MM) / mark_span_y * area_h
            )

            for col_x_mm in CHECKBOX_COLS_MM:
                cb_center_x_mm = col_x_mm + CHECKBOX_SIZE_MM / 2.0
                col_x_px = x_left + int(
                    (cb_center_x_mm - LEFT_MARK_MM) / mark_span_x * area_w
                    - box_px / 2
                )
                pad = max(1, box_px // 10)
                x1 = int(col_x_px + pad)
                y1 = int(row_y_px - box_px // 2 + pad)
                x2 = x1 + box_px - 2 * pad
                y2 = y1 + box_px - 2 * pad
                cv2.rectangle(out, (x1, y1), (x2, y2), (0, 200, 0), 1)

    return out
