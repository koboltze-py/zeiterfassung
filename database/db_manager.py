"""
database/db_manager.py
Verbindungsmanagement und Datenbankinitialisierung für ZeitApp.

WICHTIG: Niemals Verbindungen als Klassenattribut halten.
Immer `with get_connection() as conn:` verwenden.
"""
import sqlite3
import os
import sys

# config.py liegt im Projektstamm
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from config import DB_PATH

# ── Schema ─────────────────────────────────────────────────────────────────────
SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS mitarbeiter (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    personal_nr     TEXT UNIQUE,
    vorname         TEXT NOT NULL,
    nachname        TEXT NOT NULL,
    kuerzel         TEXT UNIQUE,
    aktiv           INTEGER DEFAULT 1,
    erstellt_am     TEXT DEFAULT (datetime('now')),
    geaendert_am    TEXT
);

CREATE TABLE IF NOT EXISTS zeiterfassungs_bogen (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    mitarbeiter_id  INTEGER NOT NULL REFERENCES mitarbeiter(id),
    monat           INTEGER NOT NULL,
    jahr            INTEGER NOT NULL,
    scan_pfad       TEXT,
    ocr_timestamp   TEXT,
    status          TEXT DEFAULT 'offen',
    hat_fehler      INTEGER DEFAULT 0,
    erstellt_am     TEXT DEFAULT (datetime('now')),
    UNIQUE(mitarbeiter_id, monat, jahr)
);

CREATE TABLE IF NOT EXISTS zeiterfassung_eintrag (
    id                  INTEGER PRIMARY KEY AUTOINCREMENT,
    bogen_id            INTEGER NOT NULL REFERENCES zeiterfassungs_bogen(id)
                        ON DELETE CASCADE,
    woche_nr            INTEGER NOT NULL,
    wochentag           TEXT NOT NULL,
    datum               TEXT,
    dienst_typ          TEXT,
    stunden             REAL,
    abweichung_std      REAL,
    abweichung_notiz    TEXT,
    hat_fehler          INTEGER DEFAULT 0,
    fehler_notiz        TEXT,
    manuell_bearbeitet  INTEGER DEFAULT 0,
    zeit_von            TEXT,
    zeit_bis            TEXT,
    erstellt_am         TEXT DEFAULT (datetime('now')),
    geaendert_am        TEXT
);

CREATE TABLE IF NOT EXISTS ocr_log (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    bogen_id        INTEGER REFERENCES zeiterfassungs_bogen(id),
    datei_pfad      TEXT,
    ocr_engine      TEXT DEFAULT 'easyocr',
    erkannter_name  TEXT,
    confidence_name REAL,
    rohdaten_json   TEXT,
    fehler_meldung  TEXT,
    timestamp       TEXT DEFAULT (datetime('now'))
);
"""


def get_connection() -> sqlite3.Connection:
    """
    Öffnet eine neue SQLite-Verbindung.
    Verwendung: with get_connection() as conn: ...
    Foreign Keys sind aktiviert, row_factory auf sqlite3.Row gesetzt.
    """
    conn = sqlite3.connect(DB_PATH)
    conn.execute("PRAGMA foreign_keys = ON")
    conn.row_factory = sqlite3.Row
    return conn


def initialize_db() -> None:
    """
    Erstellt alle Tabellen falls nicht vorhanden und fuehrt Migrationen durch.
    Beim App-Start aufrufen.
    """
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    with get_connection() as conn:
        conn.executescript(SCHEMA_SQL)
    _migrate_db()


def _migrate_db() -> None:
    """Fuegt fehlende Spalten an bestehenden Tabellen hinzu (idempotent)."""
    with get_connection() as conn:
        existing = {
            row[1]
            for row in conn.execute(
                "PRAGMA table_info(zeiterfassung_eintrag)"
            ).fetchall()
        }
        for col, definition in [
            ("zeit_von", "TEXT"),
            ("zeit_bis", "TEXT"),
        ]:
            if col not in existing:
                conn.execute(
                    f"ALTER TABLE zeiterfassung_eintrag ADD COLUMN {col} {definition}"
                )
