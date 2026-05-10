"""
utils/models.py
Dataclasses und Konstanten für ZeitApp.
"""
from dataclasses import dataclass, field
from typing import Optional

# ── Stundenschlüssel ───────────────────────────────────────────────────────────
DIENST_STUNDEN: dict[str, Optional[float]] = {
    "T":   12.0,   # Tagdienst
    "T10": 10.0,   # Tagdienst 10h
    "T8":  8.0,    # Tagdienst 8h
    "N":   12.0,   # Nachtdienst
    "N10": 10.0,   # Nachtdienst 10h
    "A":   None,   # Abweichung (manuell eingetragen)
    "F":   None,   # Fehler (Warnung auslösen)
}

DIENST_LABELS: list[str] = list(DIENST_STUNDEN.keys())
# ["T", "T10", "T8", "N", "N10", "A", "F"]

BOGEN_STATUS_LABELS: dict[str, str] = {
    "offen":       "Offen",
    "geprueft":    "Geprüft",
    "freigegeben": "Freigegeben",
}


@dataclass
class Mitarbeiter:
    id:          int
    vorname:     str
    nachname:    str
    personal_nr: str = ""
    kuerzel:     str = ""
    aktiv:       bool = True

    @property
    def vollname(self) -> str:
        return f"{self.nachname}, {self.vorname}"

    @classmethod
    def from_dict(cls, d: dict) -> "Mitarbeiter":
        return cls(
            id=d["id"],
            vorname=d["vorname"],
            nachname=d["nachname"],
            personal_nr=d.get("personal_nr") or "",
            kuerzel=d.get("kuerzel") or "",
            aktiv=bool(d.get("aktiv", 1)),
        )


@dataclass
class ZeitEintrag:
    id:                 int
    bogen_id:           int
    woche_nr:           int
    wochentag:          str
    datum:              Optional[str]
    dienst_typ:         Optional[str]
    stunden:            Optional[float]
    zeit_von:           Optional[str]   = None
    zeit_bis:           Optional[str]   = None
    abweichung_std:     Optional[float] = None
    abweichung_notiz:   Optional[str]   = None
    hat_fehler:         bool = False
    fehler_notiz:       Optional[str]   = None
    manuell_bearbeitet: bool = False

    @classmethod
    def from_dict(cls, d: dict) -> "ZeitEintrag":
        return cls(
            id=d["id"],
            bogen_id=d["bogen_id"],
            woche_nr=d["woche_nr"],
            wochentag=d["wochentag"],
            datum=d.get("datum"),
            dienst_typ=d.get("dienst_typ"),
            stunden=d.get("stunden"),
            zeit_von=d.get("zeit_von"),
            zeit_bis=d.get("zeit_bis"),
            abweichung_std=d.get("abweichung_std"),
            abweichung_notiz=d.get("abweichung_notiz"),
            hat_fehler=bool(d.get("hat_fehler", 0)),
            fehler_notiz=d.get("fehler_notiz"),
            manuell_bearbeitet=bool(d.get("manuell_bearbeitet", 0)),
        )


@dataclass
class ZeitBogen:
    id:             int
    mitarbeiter_id: int
    monat:          int
    jahr:           int
    scan_pfad:      Optional[str]
    ocr_timestamp:  Optional[str]
    status:         str = "offen"
    hat_fehler:     bool = False
    vorname:        str = ""
    nachname:       str = ""
    gesamt_stunden: float = 0.0

    @property
    def vollname(self) -> str:
        return f"{self.nachname}, {self.vorname}" if self.nachname else ""

    @classmethod
    def from_dict(cls, d: dict) -> "ZeitBogen":
        return cls(
            id=d["id"],
            mitarbeiter_id=d["mitarbeiter_id"],
            monat=d["monat"],
            jahr=d["jahr"],
            scan_pfad=d.get("scan_pfad"),
            ocr_timestamp=d.get("ocr_timestamp"),
            status=d.get("status", "offen"),
            hat_fehler=bool(d.get("hat_fehler", 0)),
            vorname=d.get("vorname", ""),
            nachname=d.get("nachname", ""),
            gesamt_stunden=float(d.get("gesamt_stunden") or 0),
        )
