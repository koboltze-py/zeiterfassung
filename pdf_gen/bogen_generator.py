"""
pdf_gen/bogen_generator.py
Druckfertige Zeiterfassungsboegen fuer DRK Kreisverband Koeln.
Benoetigt: pip install reportlab
"""
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.pdfgen import canvas
from reportlab.lib import colors
import calendar
from datetime import date

# -- Layout-Konstanten --------------------------------------------------------
# ACHTUNG: CHECKBOX_COLS_MM und ROW_HEIGHT muessen mit
#          ocr/checkbox_detector.py uebereinstimmen!
PAGE_W, PAGE_H = A4          # 595.3 x 841.9 pt (210mm x 297mm)

MARGIN_L  = 12 * mm
MARGIN_R  = PAGE_W - 8 * mm
MARGIN_T  = PAGE_H - 10 * mm
MARGIN_B  = 10 * mm

# Checkbox-Spalten: (Label, X-Offset in mm vom linken Seitenrand)
CHECKBOX_COLS: list[tuple[str, float]] = [
    ("T",    72.0),
    ("T10",  83.0),
    ("T8",   94.0),
    ("N",   105.0),
    ("N10", 116.0),
    ("A",   127.0),
    ("F",   138.0),
]
CHECKBOX_SIZE  = 3.8 * mm     # Durchmesser der runden Checkbox
ROW_HEIGHT     = 5.0 * mm     # Zeilenhoehe
WEEK_HEADER_H  = 4.5 * mm     # Hoehe des farbigen Wochenbalken-Headers

COL_DATUM      = 12 * mm
COL_WTAG       = 27 * mm
COL_VON        = 35 * mm      # "Von"-Schreiblinie (Arbeitsbeginn)
COL_BIS        = 52 * mm      # "Bis"-Schreiblinie (Arbeitsende)
COL_BEMERKUNG  = 150 * mm     # Bemerkungsfeld (verkuerzt)

# Registrierungsmarken (fuer OpenCV-Erkennung)
REG_MARK_SIZE = 5 * mm

DIENST_LABELS = [label for label, _ in CHECKBOX_COLS]


# -- Hilfsfunktionen ----------------------------------------------------------

def draw_registration_marks(c: canvas.Canvas,
                             x: float, y: float,
                             w: float, h: float) -> None:
    """4 schwarze Quadrate in den Ecken des Hauptbereichs."""
    c.setFillColor(colors.black)
    c.setStrokeColor(colors.black)
    for rx, ry in [
        (x,             y + h - REG_MARK_SIZE),
        (x + w - REG_MARK_SIZE, y + h - REG_MARK_SIZE),
        (x,             y),
        (x + w - REG_MARK_SIZE, y),
    ]:
        c.rect(rx, ry, REG_MARK_SIZE, REG_MARK_SIZE, fill=1, stroke=0)


def draw_checkbox(c: canvas.Canvas, x: float, y: float) -> None:
    """Zeichnet einen einzelnen leeren Kreis (fuer OMR-Erkennung optimal).
    x, y: untere linke Ecke des gedachten Begrenzungsrechtecks (wie bisher)."""
    r = CHECKBOX_SIZE / 2
    cx = x + r
    cy = y + r
    c.setStrokeColor(colors.black)
    c.setFillColor(colors.white)
    c.setLineWidth(0.7)
    c.circle(cx, cy, r, fill=1, stroke=1)


def draw_week_block(c: canvas.Canvas, y_top: float,
                    week_dates: list, week_num: int) -> None:
    """
    Zeichnet einen Wochenblock mit farbigem Kopfbalken und 7 Zeilen (Mo-So).
    y_top: obere Kante des Kopfbalkens.
    """
    WEEKDAY_LABELS = ["Mo", "Di", "Mi", "Do", "Fr", "Sa", "So"]
    content_w = MARGIN_R - MARGIN_L

    # Kopfbalken
    hdr_bot = y_top - WEEK_HEADER_H
    c.setFillColor(colors.HexColor("#354a5e"))
    c.rect(MARGIN_L, hdr_bot, content_w, WEEK_HEADER_H, fill=1, stroke=0)
    c.setFont("Helvetica-Bold", 6.5)
    c.setFillColor(colors.white)
    c.drawString(MARGIN_L + 2 * mm, hdr_bot + 1.3 * mm, f"Woche {week_num}")

    # Tageszeilen
    for row_i, (day_date, wtag) in enumerate(zip(week_dates, WEEKDAY_LABELS)):
        row_top = hdr_bot - row_i * ROW_HEIGHT
        row_bot = row_top - ROW_HEIGHT
        is_weekend = wtag in ("Sa", "So")

        if is_weekend:
            c.setFillColor(colors.HexColor("#f0f0f0"))
            c.rect(MARGIN_L, row_bot, content_w, ROW_HEIGHT, fill=1, stroke=0)

        text_y = row_bot + 1.5 * mm

        # Datum
        c.setFont("Helvetica", 7)
        if day_date:
            c.setFillColor(colors.black)
            c.drawString(COL_DATUM, text_y, day_date.strftime("%d.%m."))
        else:
            c.setFillColor(colors.lightgrey)

        # Wochentag
        c.setFont("Helvetica-Bold" if is_weekend else "Helvetica", 7)
        c.setFillColor(colors.black if day_date else colors.lightgrey)
        c.drawString(COL_WTAG, text_y, wtag)

        # Von / Bis  - breite Schreiblinien fuer Uhrzeit-Eintragung
        line_y = row_bot + 1.8 * mm
        c.setFont("Helvetica", 5.5)
        c.setFillColor(colors.HexColor("#555555"))
        c.drawString(COL_VON, text_y, "V")
        c.setStrokeColor(colors.HexColor("#999999"))
        c.setLineWidth(0.4)
        c.line(COL_VON + 2.5 * mm, line_y, COL_VON + 14.0 * mm, line_y)

        c.drawString(COL_BIS, text_y, "B")
        c.line(COL_BIS + 2.5 * mm, line_y, COL_BIS + 14.0 * mm, line_y)

        # Checkboxen (vertikal zentriert in der Zeile)
        cb_y = row_bot + (ROW_HEIGHT - CHECKBOX_SIZE) / 2
        for _label, x_mm in CHECKBOX_COLS:
            draw_checkbox(c, x_mm * mm, cb_y)

        # Bemerkungsfeld
        c.setStrokeColor(colors.HexColor("#bbbbbb"))
        c.setLineWidth(0.3)
        c.line(COL_BEMERKUNG, row_bot + 1.3 * mm,
               MARGIN_R - 2 * mm, row_bot + ROW_HEIGHT - 1.3 * mm)

        # Zeilentrennlinie (deutlicher, damit Zeilen beim Ausfüllen klar erkennbar sind)
        c.setStrokeColor(colors.HexColor("#999999"))
        c.setLineWidth(0.5)
        c.line(MARGIN_L, row_bot, MARGIN_R, row_bot)

    # Aussenrahmen des gesamten Blocks
    block_h = WEEK_HEADER_H + 7 * ROW_HEIGHT
    c.setStrokeColor(colors.HexColor("#354a5e"))
    c.setLineWidth(0.6)
    c.rect(MARGIN_L, y_top - block_h, content_w, block_h, fill=0, stroke=1)


def get_month_weeks(year: int, month: int) -> list:
    """Gibt genau 5 Wochenbloecke zurueck (Mo-So), aufgefuellt mit None."""
    cal = calendar.monthcalendar(year, month)
    weeks = []
    for week in cal[:5]:
        weeks.append([date(year, month, day) if day != 0 else None
                      for day in week])
    while len(weeks) < 5:
        weeks.append([None] * 7)
    return weeks[:5]


# -- Haupt-Generierungsfunktion ------------------------------------------------

def generate_bogen(output_path: str,
                   mitarbeiter_name: str,
                   personal_nr: str,
                   year: int,
                   month: int) -> None:
    """
    Erstellt einen druckfertigen Zeiterfassungsbogen als PDF (A4, Hochformat).
    Alle 5 Wochen + Summenzeile + Unterschriften passen auf eine DIN-A4-Seite.
    """
    c = canvas.Canvas(output_path, pagesize=A4)
    monat_str = date(year, month, 1).strftime("%B %Y")
    content_w = MARGIN_R - MARGIN_L
    lc = colors.HexColor("#354a5e")

    # -- Titelbalken -----------------------------------------------------------
    c.setFillColor(lc)
    c.rect(MARGIN_L, MARGIN_T - 10 * mm, content_w, 10 * mm, fill=1, stroke=0)
    c.setFont("Helvetica-Bold", 12)
    c.setFillColor(colors.white)
    c.drawString(MARGIN_L + 3 * mm, MARGIN_T - 6.8 * mm,
                 "DRK Kreisverband Koeln  -  Zeiterfassung")
    c.setFont("Helvetica-Bold", 10)
    c.setFillColor(colors.HexColor("#a8c8e8"))
    c.drawRightString(MARGIN_R - 3 * mm, MARGIN_T - 6.8 * mm, monat_str)

    # -- Name / Pers.-Nr. ------------------------------------------------------
    c.setFont("Helvetica", 8)
    c.setFillColor(lc)
    c.drawString(MARGIN_L, MARGIN_T - 17 * mm, "Name:")
    c.setFont("Helvetica-Bold", 9)
    c.setFillColor(colors.black)
    c.drawString(MARGIN_L + 14 * mm, MARGIN_T - 17 * mm, mitarbeiter_name or "")
    c.setStrokeColor(colors.HexColor("#9ab0c4"))
    c.setLineWidth(0.4)
    c.line(MARGIN_L + 13 * mm, MARGIN_T - 18.2 * mm,
           MARGIN_L + 95 * mm, MARGIN_T - 18.2 * mm)

    c.setFont("Helvetica", 8)
    c.setFillColor(lc)
    c.drawString(MARGIN_L, MARGIN_T - 24 * mm, "Pers.-Nr.:")
    c.setFont("Helvetica", 9)
    c.setFillColor(colors.black)
    c.drawString(MARGIN_L + 18 * mm, MARGIN_T - 24 * mm, personal_nr or "")
    c.setStrokeColor(colors.HexColor("#9ab0c4"))
    c.setLineWidth(0.4)
    c.line(MARGIN_L + 17 * mm, MARGIN_T - 25.2 * mm,
           MARGIN_L + 70 * mm, MARGIN_T - 25.2 * mm)

    # -- Spaltenkopfe ----------------------------------------------------------
    hdr_y = MARGIN_T - 29 * mm
    HDR_H = 4.5 * mm
    c.setFillColor(colors.HexColor("#eef4fa"))
    c.rect(MARGIN_L, hdr_y - HDR_H, content_w, HDR_H, fill=1, stroke=0)
    c.setStrokeColor(lc)
    c.setLineWidth(0.7)
    c.line(MARGIN_L, hdr_y - HDR_H, MARGIN_R, hdr_y - HDR_H)
    c.line(MARGIN_L, hdr_y,         MARGIN_R, hdr_y)

    c.setFont("Helvetica-Bold", 6.5)
    c.setFillColor(lc)
    c.drawString(COL_DATUM,     hdr_y - 3.2 * mm, "Datum")
    c.drawString(COL_WTAG,      hdr_y - 3.2 * mm, "Tag")
    c.drawString(COL_VON,       hdr_y - 3.2 * mm, "Von")
    c.drawString(COL_BIS,       hdr_y - 3.2 * mm, "Bis")
    for label, x_mm in CHECKBOX_COLS:
        c.drawCentredString(x_mm * mm + CHECKBOX_SIZE / 2,
                            hdr_y - 3.2 * mm, label)
    c.drawString(COL_BEMERKUNG, hdr_y - 3.2 * mm, "Bemerkung")

    # -- Wochenbloecke ---------------------------------------------------------
    BLOCK_H = WEEK_HEADER_H + 7 * ROW_HEIGHT   # 4.5 + 35.0 = 39.5 mm
    GAP     = 1.0 * mm

    y_cursor = MARGIN_T - 34 * mm
    weeks = get_month_weeks(year, month)
    for w_idx, week_dates in enumerate(weeks):
        draw_week_block(c, y_cursor, week_dates, w_idx + 1)
        y_cursor -= BLOCK_H + GAP

    # -- Summenzeile -----------------------------------------------------------
    sum_top = y_cursor - 2 * mm
    c.setStrokeColor(lc)
    c.setLineWidth(0.7)
    c.line(MARGIN_L, sum_top, MARGIN_R, sum_top)

    c.setFont("Helvetica-Bold", 7.5)
    c.setFillColor(lc)
    c.drawString(MARGIN_L, sum_top - 4.0 * mm, "Gesamt-Stunden:")

    # Schreiblinie je Diensttyp
    c.setFont("Helvetica", 5.5)
    c.setLineWidth(0.35)
    for _label, x_mm in CHECKBOX_COLS:
        cx = x_mm * mm + CHECKBOX_SIZE / 2
        c.setFillColor(lc)
        c.drawCentredString(cx, sum_top - 2.2 * mm, _label)
        c.setStrokeColor(colors.HexColor("#888888"))
        c.line(x_mm * mm, sum_top - 5.0 * mm,
               x_mm * mm + 10 * mm, sum_top - 5.0 * mm)

    # Gesamt-Linie
    c.setFont("Helvetica-Bold", 7.5)
    c.setFillColor(colors.black)
    total_x = MARGIN_L + 45 * mm
    c.drawString(total_x, sum_top - 4.0 * mm, "Summe:")
    c.setStrokeColor(colors.HexColor("#333333"))
    c.setLineWidth(0.6)
    c.line(total_x + 14 * mm, sum_top - 4.5 * mm,
           total_x + 30 * mm, sum_top - 4.5 * mm)
    c.setFont("Helvetica", 7.5)
    c.setFillColor(colors.HexColor("#555555"))
    c.drawString(total_x + 31 * mm, sum_top - 4.0 * mm, "Std.")

    # Hinweis A / F
    c.setFont("Helvetica-Oblique", 6)
    c.setFillColor(colors.HexColor("#bb0000"))
    c.drawString(MARGIN_L, sum_top - 8.5 * mm,
                 "* A = Abweichung (Stunden haendisch pruefen)   "
                 "F = Fehltag / Sonstiges (Pflichtueberpruefung)")

    # -- Unterschriften --------------------------------------------------------
    sig_y = MARGIN_B + 16 * mm
    c.setFont("Helvetica", 8)
    c.setFillColor(colors.black)
    c.setStrokeColor(colors.black)
    c.setLineWidth(0.5)
    c.line(MARGIN_L,       sig_y, MARGIN_L + 75 * mm,  sig_y)
    c.drawString(MARGIN_L, sig_y - 4.5 * mm, "Datum, Unterschrift Mitarbeiter")
    c.line(120 * mm,       sig_y, 120 * mm + 68 * mm,  sig_y)
    c.drawString(120 * mm, sig_y - 4.5 * mm, "Datum, Unterschrift Schichtleiter")

    # -- Registrierungsmarken --------------------------------------------------
    draw_registration_marks(
        c,
        MARGIN_L - 2 * mm,
        MARGIN_B,
        content_w + 4 * mm,
        MARGIN_T - MARGIN_B - 8 * mm,
    )

    c.save()