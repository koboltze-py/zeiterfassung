"""
utils/date_utils.py
Monatskalender, Wochentag-Logik, Hilfsfunktionen für ZeitApp.
"""
import calendar
from datetime import date

MONATSNAMEN: list[str] = [
    "Januar", "Februar", "März", "April", "Mai", "Juni",
    "Juli", "August", "September", "Oktober", "November", "Dezember",
]

WOCHENTAGE: list[str] = ["Mo", "Di", "Mi", "Do", "Fr", "Sa", "So"]


def get_month_calendar(year: int, month: int) -> list[list[date | None]]:
    """
    Gibt 5 Wochen zurück (Mo–So), aufgefüllt mit None für
    Tage außerhalb des Monats. Identisch mit bogen_generator.get_month_weeks().
    """
    cal = calendar.monthcalendar(year, month)
    result: list[list[date | None]] = []
    for week in cal[:5]:
        days: list[date | None] = []
        for day in week:
            days.append(date(year, month, day) if day != 0 else None)
        result.append(days)
    while len(result) < 5:
        result.append([None] * 7)
    return result[:5]


def get_current_month_dates() -> tuple[int, int]:
    """Gibt (monat, jahr) für heute zurück."""
    today = date.today()
    return today.month, today.year


def monat_name(monat: int) -> str:
    """Gibt den deutschen Monatsnamen zurück (1–12)."""
    return MONATSNAMEN[monat - 1] if 1 <= monat <= 12 else str(monat)


def datum_aus_bogen(year: int, month: int,
                    woche_nr: int, wochentag: str) -> date | None:
    """
    Berechnet das Datum für einen Wochentag in einem Wochenblock.
    Gibt None zurück wenn der Tag außerhalb des Monats liegt.
    """
    weeks = get_month_calendar(year, month)
    if woche_nr < 1 or woche_nr > len(weeks):
        return None
    week = weeks[woche_nr - 1]
    try:
        idx = WOCHENTAGE.index(wochentag)
        return week[idx]
    except (ValueError, IndexError):
        return None
