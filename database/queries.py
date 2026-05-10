"""
database/queries.py
Alle SQL-Abfragen als Funktionen.
Jede Funktion öffnet ihre eigene Verbindung via get_connection().
"""
from database.db_manager import get_connection


# ── Mitarbeiter ────────────────────────────────────────────────────────────────

def get_alle_mitarbeiter(nur_aktive: bool = True) -> list[dict]:
    with get_connection() as conn:
        sql = "SELECT * FROM mitarbeiter"
        if nur_aktive:
            sql += " WHERE aktiv = 1"
        sql += " ORDER BY nachname, vorname"
        return [dict(row) for row in conn.execute(sql).fetchall()]


def get_mitarbeiter_by_id(ma_id: int) -> dict | None:
    with get_connection() as conn:
        row = conn.execute(
            "SELECT * FROM mitarbeiter WHERE id = ?", (ma_id,)
        ).fetchone()
        return dict(row) if row else None


def insert_mitarbeiter(vorname: str, nachname: str,
                       personal_nr: str = "", kuerzel: str = "") -> int:
    with get_connection() as conn:
        cur = conn.execute(
            """INSERT INTO mitarbeiter (vorname, nachname, personal_nr, kuerzel)
               VALUES (?, ?, ?, ?)""",
            (vorname, nachname, personal_nr or None, kuerzel or None)
        )
        return cur.lastrowid


def update_mitarbeiter(ma_id: int, vorname: str, nachname: str,
                       personal_nr: str = "", kuerzel: str = "",
                       aktiv: bool = True) -> None:
    with get_connection() as conn:
        conn.execute(
            """UPDATE mitarbeiter
               SET vorname=?, nachname=?, personal_nr=?, kuerzel=?,
                   aktiv=?, geaendert_am=datetime('now')
               WHERE id=?""",
            (vorname, nachname, personal_nr or None, kuerzel or None,
             1 if aktiv else 0, ma_id)
        )


def set_mitarbeiter_aktiv(ma_id: int, aktiv: bool) -> None:
    with get_connection() as conn:
        conn.execute(
            "UPDATE mitarbeiter SET aktiv=?, geaendert_am=datetime('now') WHERE id=?",
            (1 if aktiv else 0, ma_id)
        )


# ── Bögen ──────────────────────────────────────────────────────────────────────

def get_alle_boegen(mitarbeiter_id: int = None,
                    monat: int = None,
                    jahr: int = None) -> list[dict]:
    params: list = []
    where:  list = []
    if mitarbeiter_id is not None:
        where.append("b.mitarbeiter_id = ?")
        params.append(mitarbeiter_id)
    if monat is not None:
        where.append("b.monat = ?")
        params.append(monat)
    if jahr is not None:
        where.append("b.jahr = ?")
        params.append(jahr)

    sql = """
        SELECT b.*,
               m.vorname, m.nachname,
               COALESCE(SUM(e.stunden), 0) AS gesamt_stunden
        FROM zeiterfassungs_bogen b
        JOIN mitarbeiter m ON b.mitarbeiter_id = m.id
        LEFT JOIN zeiterfassung_eintrag e ON e.bogen_id = b.id
    """
    if where:
        sql += " WHERE " + " AND ".join(where)
    sql += " GROUP BY b.id ORDER BY b.jahr DESC, b.monat DESC, m.nachname"

    with get_connection() as conn:
        return [dict(row) for row in conn.execute(sql, params).fetchall()]


def get_bogen_by_id(bogen_id: int) -> dict | None:
    with get_connection() as conn:
        row = conn.execute(
            """SELECT b.*, m.vorname, m.nachname
               FROM zeiterfassungs_bogen b
               JOIN mitarbeiter m ON b.mitarbeiter_id = m.id
               WHERE b.id = ?""",
            (bogen_id,)
        ).fetchone()
        return dict(row) if row else None


def set_bogen_status(bogen_id: int, status: str) -> None:
    """status: 'offen' | 'geprueft' | 'freigegeben'"""
    with get_connection() as conn:
        conn.execute(
            "UPDATE zeiterfassungs_bogen SET status=? WHERE id=?",
            (status, bogen_id)
        )


def update_bogen_monat_jahr(bogen_id: int, monat: int, jahr: int) -> None:
    """Korrigiert Monat und Jahr eines bereits gespeicherten Bogens."""
    with get_connection() as conn:
        conn.execute(
            "UPDATE zeiterfassungs_bogen SET monat=?, jahr=? WHERE id=?",
            (monat, jahr, bogen_id)
        )


# ── Einträge ───────────────────────────────────────────────────────────────────

def get_bogen_eintraege(bogen_id: int) -> list[dict]:
    with get_connection() as conn:
        rows = conn.execute(
            """SELECT * FROM zeiterfassung_eintrag
               WHERE bogen_id = ?
               ORDER BY woche_nr,
                   CASE wochentag
                       WHEN 'Mo' THEN 1 WHEN 'Di' THEN 2 WHEN 'Mi' THEN 3
                       WHEN 'Do' THEN 4 WHEN 'Fr' THEN 5 WHEN 'Sa' THEN 6
                       WHEN 'So' THEN 7
                   END""",
            (bogen_id,)
        ).fetchall()
        return [dict(row) for row in rows]


def update_eintrag(eintrag_id: int, dienst_typ: str | None,
                   stunden: float | None, abweichung_std: float | None,
                   abweichung_notiz: str | None, fehler_notiz: str | None,
                   zeit_von: str | None = None,
                   zeit_bis: str | None = None) -> None:
    from utils.models import DIENST_STUNDEN
    # Stunden automatisch aus Diensttyp, AUSSER bei A und F (manuell)
    if dienst_typ and dienst_typ in DIENST_STUNDEN:
        auto = DIENST_STUNDEN[dienst_typ]
        if auto is not None:
            stunden = auto   # T, T10, T8, N, N10 → fixer Wert
        # A und F: stunden bleibt, wie uebergeben (manuell eingetragen)
    # A und F erzwingen Prueflauf (hat_fehler = 1)
    hat_fehler = 1 if dienst_typ in ("A", "F") else 0
    with get_connection() as conn:
        conn.execute(
            """UPDATE zeiterfassung_eintrag
               SET dienst_typ=?, stunden=?, abweichung_std=?,
                   abweichung_notiz=?, hat_fehler=?, fehler_notiz=?,
                   zeit_von=?, zeit_bis=?,
                   manuell_bearbeitet=1, geaendert_am=datetime('now')
               WHERE id=?""",
            (dienst_typ, stunden, abweichung_std,
             abweichung_notiz, hat_fehler, fehler_notiz,
             zeit_von, zeit_bis, eintrag_id)
        )
        bogen = conn.execute(
            "SELECT bogen_id FROM zeiterfassung_eintrag WHERE id=?",
            (eintrag_id,)
        ).fetchone()
        if bogen:
            _sync_bogen_fehler(conn, bogen["bogen_id"])


def _sync_bogen_fehler(conn, bogen_id: int) -> None:
    """Synchronisiert hat_fehler-Flag am Bogen mit den Einträgen."""
    count = conn.execute(
        "SELECT COUNT(*) FROM zeiterfassung_eintrag WHERE bogen_id=? AND hat_fehler=1",
        (bogen_id,)
    ).fetchone()[0]
    conn.execute(
        "UPDATE zeiterfassungs_bogen SET hat_fehler=? WHERE id=?",
        (1 if count > 0 else 0, bogen_id)
    )


# ── Gesamt-Stunden pro Bogen ───────────────────────────────────────────────────

def get_gesamt_stunden(bogen_id: int) -> float:
    """Summiert alle Stunden (T/T10/T8/N/N10 automatisch + A/F manuell)."""
    with get_connection() as conn:
        result = conn.execute(
            "SELECT COALESCE(SUM(stunden), 0) FROM zeiterfassung_eintrag WHERE bogen_id=?",
            (bogen_id,)
        ).fetchone()
        return result[0] if result else 0.0


def get_stunden_by_dienst(bogen_id: int) -> dict:
    """Gibt Stunden-Summe pro Diensttyp zurueck (fuer Detailansicht)."""
    with get_connection() as conn:
        rows = conn.execute(
            """SELECT dienst_typ, COALESCE(SUM(stunden), 0) AS summe
               FROM zeiterfassung_eintrag
               WHERE bogen_id=? AND dienst_typ IS NOT NULL
               GROUP BY dienst_typ""",
            (bogen_id,)
        ).fetchall()
        return {row["dienst_typ"]: row["summe"] for row in rows}
