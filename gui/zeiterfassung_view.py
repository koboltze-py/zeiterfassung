"""
gui/zeiterfassung_view.py
Übersicht und manuelle Bearbeitung der Zeiterfassungsbögen.
"""
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QPushButton, QLabel,
    QTableWidget, QTableWidgetItem, QComboBox, QHeaderView,
    QMessageBox, QDialog, QFormLayout, QLineEdit, QDialogButtonBox,
    QSplitter, QFrame, QGroupBox,
)
from PySide6.QtCore import Qt
from PySide6.QtGui import QColor, QFont

import cd
from utils.date_utils import MONATSNAMEN, monat_name


class ZeiterfassungView(QWidget):
    def __init__(self):
        super().__init__()
        self._current_bogen_id: int | None = None
        self._build_ui()
        self._load_filter_data()

    def _build_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 24, 24, 24)
        layout.setSpacing(12)

        # Titel
        title = QLabel("📋  Zeiterfassungsübersicht")
        title.setObjectName("pageTitle")
        layout.addWidget(title)

        # ── Filterleiste ──────────────────────────────────────────────────────
        filter_row = QHBoxLayout()

        filter_row.addWidget(QLabel("Mitarbeiter:"))
        self.cmb_ma = QComboBox()
        self.cmb_ma.setMinimumWidth(200)
        self.cmb_ma.addItem("Alle", None)
        filter_row.addWidget(self.cmb_ma)

        filter_row.addWidget(QLabel("Monat:"))
        self.cmb_monat = QComboBox()
        self.cmb_monat.addItem("Alle", None)
        for i, m in enumerate(MONATSNAMEN, 1):
            self.cmb_monat.addItem(m, i)
        filter_row.addWidget(self.cmb_monat)

        filter_row.addWidget(QLabel("Jahr:"))
        self.cmb_jahr = QComboBox()
        self.cmb_jahr.addItem("Alle", None)
        from datetime import date
        year = date.today().year
        for y in range(year - 3, year + 2):
            self.cmb_jahr.addItem(str(y), y)
        self.cmb_jahr.setCurrentText(str(year))
        filter_row.addWidget(self.cmb_jahr)

        btn_laden = QPushButton("🔍  Laden")
        btn_laden.setObjectName("primaryButton")
        btn_laden.clicked.connect(self._load_boegen)
        filter_row.addWidget(btn_laden)

        filter_row.addStretch()
        layout.addLayout(filter_row)

        # ── Splitter: Bogen-Liste | Einträge ──────────────────────────────────
        splitter = QSplitter(Qt.Orientation.Horizontal)

        # Bögen-Tabelle
        bogen_frame = QFrame()
        bogen_layout = QVBoxLayout(bogen_frame)
        bogen_layout.setContentsMargins(0, 0, 0, 0)
        bogen_lbl = QLabel("Bögen")
        bogen_lbl.setObjectName("sectionTitle")
        bogen_layout.addWidget(bogen_lbl)

        cols_b = ["MA", "Monat", "Jahr", "Status", "Fehler", "Stunden"]
        self.tbl_boegen = QTableWidget(0, len(cols_b))
        self.tbl_boegen.setHorizontalHeaderLabels(cols_b)
        self.tbl_boegen.setAlternatingRowColors(True)
        self.tbl_boegen.setEditTriggers(
            QTableWidget.EditTrigger.NoEditTriggers)
        self.tbl_boegen.setSelectionBehavior(
            QTableWidget.SelectionBehavior.SelectRows)
        self.tbl_boegen.horizontalHeader().setSectionResizeMode(
            0, QHeaderView.ResizeMode.Stretch)
        self.tbl_boegen.verticalHeader().setVisible(False)
        self.tbl_boegen.itemSelectionChanged.connect(self._on_bogen_selected)
        bogen_layout.addWidget(self.tbl_boegen)

        # Status-Buttons
        status_row = QHBoxLayout()
        for status, label in [("geprueft", "✅ Geprüft"), ("freigegeben", "🔒 Freigeben")]:
            btn = QPushButton(label)
            btn.setObjectName("secondaryButton")
            btn.clicked.connect(lambda _, s=status: self._set_status(s))
            status_row.addWidget(btn)
        status_row.addStretch()
        bogen_layout.addLayout(status_row)

        splitter.addWidget(bogen_frame)

        # Einträge-Tabelle
        eintr_frame = QFrame()
        eintr_layout = QVBoxLayout(eintr_frame)
        eintr_layout.setContentsMargins(0, 0, 0, 0)
        eintr_lbl = QLabel("Tageseinträge")
        eintr_lbl.setObjectName("sectionTitle")
        eintr_layout.addWidget(eintr_lbl)

        cols_e = ["Woche", "Tag", "Datum", "Dienst", "Von", "Bis",
                  "Std.", "Abw.", "Notiz"]
        self.tbl_eintraege = QTableWidget(0, len(cols_e))
        self.tbl_eintraege.setHorizontalHeaderLabels(cols_e)
        self.tbl_eintraege.setAlternatingRowColors(True)
        self.tbl_eintraege.setEditTriggers(
            QTableWidget.EditTrigger.NoEditTriggers)
        self.tbl_eintraege.horizontalHeader().setSectionResizeMode(
            8, QHeaderView.ResizeMode.Stretch)
        self.tbl_eintraege.verticalHeader().setVisible(False)
        self.tbl_eintraege.doubleClicked.connect(self._on_eintrag_edit)
        eintr_layout.addWidget(self.tbl_eintraege)

        # Gesamt-Stunden
        self.lbl_gesamt = QLabel("Gesamt: 0 Std.")
        self.lbl_gesamt.setStyleSheet(
            f"font-weight:bold; color:{cd.FIORI_BLUE}; font-size:13px;")
        eintr_layout.addWidget(self.lbl_gesamt)

        splitter.addWidget(eintr_frame)
        splitter.setSizes([400, 600])

        layout.addWidget(splitter, stretch=1)

    def _load_filter_data(self):
        from database.queries import get_alle_mitarbeiter
        self.cmb_ma.clear()
        self.cmb_ma.addItem("Alle", None)
        for ma in get_alle_mitarbeiter():
            self.cmb_ma.addItem(
                f"{ma['nachname']}, {ma['vorname']}", ma["id"])

    def _load_boegen(self):
        from database.queries import get_alle_boegen
        ma_id = self.cmb_ma.currentData()
        monat = self.cmb_monat.currentData()
        jahr  = self.cmb_jahr.currentData()

        boegen = get_alle_boegen(ma_id, monat, jahr)
        self.tbl_boegen.setRowCount(0)
        self._boegen_daten: list[dict] = boegen

        for b in boegen:
            row = self.tbl_boegen.rowCount()
            self.tbl_boegen.insertRow(row)
            name = f"{b.get('nachname','')}, {b.get('vorname','')}"
            self.tbl_boegen.setItem(row, 0, QTableWidgetItem(name))
            self.tbl_boegen.setItem(row, 1,
                QTableWidgetItem(monat_name(b["monat"])))
            self.tbl_boegen.setItem(row, 2,
                QTableWidgetItem(str(b["jahr"])))
            status_map = {
                "offen":       "Offen",
                "geprueft":    "Geprüft",
                "freigegeben": "Freigegeben",
            }
            self.tbl_boegen.setItem(row, 3,
                QTableWidgetItem(status_map.get(b.get("status",""), b.get("status",""))))
            fehler_item = QTableWidgetItem("⚠️" if b.get("hat_fehler") else "")
            if b.get("hat_fehler"):
                fehler_item.setForeground(QColor("#bb0000"))
            self.tbl_boegen.setItem(row, 4, fehler_item)
            self.tbl_boegen.setItem(row, 5,
                QTableWidgetItem(f"{b.get('gesamt_stunden', 0):.1f}"))

    def _on_bogen_selected(self):
        row = self.tbl_boegen.currentRow()
        if row < 0 or not hasattr(self, "_boegen_daten"):
            return
        if row >= len(self._boegen_daten):
            return
        self._current_bogen_id = self._boegen_daten[row]["id"]
        self._load_eintraege(self._current_bogen_id)

    def _load_eintraege(self, bogen_id: int):
        from database.queries import get_bogen_eintraege, get_gesamt_stunden
        eintraege = get_bogen_eintraege(bogen_id)
        self.tbl_eintraege.setRowCount(0)

        for e in eintraege:
            row = self.tbl_eintraege.rowCount()
            self.tbl_eintraege.insertRow(row)
            self.tbl_eintraege.setItem(row, 0,
                QTableWidgetItem(str(e["woche_nr"])))
            self.tbl_eintraege.setItem(row, 1,
                QTableWidgetItem(e["wochentag"]))
            self.tbl_eintraege.setItem(row, 2,
                QTableWidgetItem(e.get("datum") or ""))
            typ = e.get("dienst_typ") or ""
            dienst_item = QTableWidgetItem(typ)
            if typ in ("A", "F"):
                dienst_item.setForeground(QColor("#bb0000"))
                dienst_item.setFont(QFont("Segoe UI", -1, QFont.Weight.Bold))
            self.tbl_eintraege.setItem(row, 3, dienst_item)
            self.tbl_eintraege.setItem(row, 4,
                QTableWidgetItem(e.get("zeit_von") or ""))
            self.tbl_eintraege.setItem(row, 5,
                QTableWidgetItem(e.get("zeit_bis") or ""))
            self.tbl_eintraege.setItem(row, 6,
                QTableWidgetItem(
                    f"{e['stunden']:.1f}" if e.get("stunden") is not None else "–"))
            self.tbl_eintraege.setItem(row, 7,
                QTableWidgetItem(
                    str(e["abweichung_std"]) if e.get("abweichung_std") else ""))
            self.tbl_eintraege.setItem(row, 8,
                QTableWidgetItem(e.get("fehler_notiz") or ""))

            if e.get("hat_fehler"):
                for col in range(self.tbl_eintraege.columnCount()):
                    item = self.tbl_eintraege.item(row, col)
                    if item:
                        item.setBackground(cd.COLOR_ERROR_BG)

        stunden = get_gesamt_stunden(bogen_id)
        self.lbl_gesamt.setText(f"Gesamt: {stunden:.1f} Std.")

    def _on_eintrag_edit(self, index):
        """Doppelklick öffnet Bearbeitungs-Dialog."""
        if self._current_bogen_id is None:
            return
        from database.queries import get_bogen_eintraege
        eintraege = get_bogen_eintraege(self._current_bogen_id)
        row = index.row()
        if row >= len(eintraege):
            return
        e = eintraege[row]

        dlg = _EintragDialog(self, eintrag=e)
        if dlg.exec() == QDialog.DialogCode.Accepted:
            from database.queries import update_eintrag
            d = dlg.get_daten()
            update_eintrag(
                e["id"],
                d["dienst_typ"], d["stunden"],
                d["abweichung_std"], d["abweichung_notiz"],
                d["fehler_notiz"],
                d.get("zeit_von"), d.get("zeit_bis"),
            )
            self._load_eintraege(self._current_bogen_id)

    def _set_status(self, status: str):
        if self._current_bogen_id is None:
            QMessageBox.information(self, "Hinweis", "Bitte einen Bogen auswählen.")
            return
        from database.queries import set_bogen_status
        set_bogen_status(self._current_bogen_id, status)
        self._load_boegen()


class _EintragDialog(QDialog):
    """Dialog zum Bearbeiten eines einzelnen Zeiteintrags."""
    def __init__(self, parent=None, eintrag: dict = None):
        super().__init__(parent)
        eintrag = eintrag or {}
        self.setWindowTitle(
            f"Eintrag bearbeiten – {eintrag.get('wochentag','')} "
            f"{eintrag.get('datum','')}")
        self.setMinimumWidth(400)
        self._build_ui(eintrag)

    def _build_ui(self, e: dict):
        layout = QVBoxLayout(self)

        typ = e.get("dienst_typ") or ""

        # Warnung wenn A oder F
        if typ in ("A", "F"):
            warn_lbl = QLabel()
            if typ == "A":
                warn_lbl.setText(
                    "⚠️  Dienst-Typ A (Abweichung): Stunden bitte manuell "
                    "eintragen und Sachverhalt in der Notiz beschreiben.")
            else:
                warn_lbl.setText(
                    "⚠️  Dienst-Typ F (Fehltag/Sonstiges): Pflichtüberprüfung! "
                    "Bitte Stunden und Notiz vollständig ausfüllen.")
            warn_lbl.setWordWrap(True)
            warn_lbl.setStyleSheet(
                "background:#fff3cd; color:#856404; border:1px solid #ffc107;"
                " border-radius:4px; padding:6px;")
            layout.addWidget(warn_lbl)

        form = QFormLayout()

        self.cmb_dienst = QComboBox()
        from utils.models import DIENST_LABELS
        self.cmb_dienst.addItem("(kein)", None)
        for lbl in DIENST_LABELS:
            self.cmb_dienst.addItem(lbl, lbl)
        if typ:
            idx = self.cmb_dienst.findData(typ)
            if idx >= 0:
                self.cmb_dienst.setCurrentIndex(idx)
        self.cmb_dienst.currentIndexChanged.connect(self._on_dienst_changed)

        # Stunden-Feld (nur editierbar bei A und F)
        self.edt_stunden = QLineEdit(
            f"{e['stunden']:.1f}" if e.get("stunden") is not None else "")
        self.edt_stunden.setPlaceholderText("z.B. 8.5")
        self._update_stunden_editable(typ)

        # Von / Bis
        self.edt_von = QLineEdit(e.get("zeit_von") or "")
        self.edt_von.setPlaceholderText("HH:MM")
        self.edt_bis = QLineEdit(e.get("zeit_bis") or "")
        self.edt_bis.setPlaceholderText("HH:MM")

        self.edt_abw = QLineEdit(
            str(e["abweichung_std"]) if e.get("abweichung_std") else "")
        self.edt_abw_notiz = QLineEdit(e.get("abweichung_notiz") or "")
        self.edt_fehler    = QLineEdit(e.get("fehler_notiz") or "")

        form.addRow("Dienst-Typ:", self.cmb_dienst)
        form.addRow("Stunden:", self.edt_stunden)
        form.addRow("Von:", self.edt_von)
        form.addRow("Bis:", self.edt_bis)
        form.addRow("Abw.-Stunden:", self.edt_abw)
        form.addRow("Abw.-Notiz:", self.edt_abw_notiz)
        form.addRow("Notiz/Fehler:", self.edt_fehler)
        layout.addLayout(form)

        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok |
            QDialogButtonBox.StandardButton.Cancel
        )
        buttons.accepted.connect(self._on_accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

    def _on_dienst_changed(self):
        self._update_stunden_editable(self.cmb_dienst.currentData())

    def _update_stunden_editable(self, typ: str | None):
        from utils.models import DIENST_STUNDEN
        if typ in ("A", "F"):
            self.edt_stunden.setReadOnly(False)
            self.edt_stunden.setStyleSheet("")
            self.edt_stunden.setPlaceholderText("Manuell eintragen (Pflicht)")
        else:
            # Automatischer Wert – Feld schreibgeschützt anzeigen
            auto = DIENST_STUNDEN.get(typ) if typ else None
            self.edt_stunden.setReadOnly(True)
            self.edt_stunden.setStyleSheet("background:#f0f0f0; color:#666;")
            if auto is not None:
                self.edt_stunden.setText(f"{auto:.1f}")
            else:
                self.edt_stunden.setText("")

    def _on_accept(self):
        typ = self.cmb_dienst.currentData()
        if typ in ("A", "F") and not self.edt_stunden.text().strip():
            from PySide6.QtWidgets import QMessageBox
            QMessageBox.warning(
                self, "Pflichtfeld",
                f"Bei Dienst-Typ {typ} müssen Stunden eingetragen werden.")
            return
        if typ in ("A", "F") and not self.edt_fehler.text().strip():
            from PySide6.QtWidgets import QMessageBox
            QMessageBox.warning(
                self, "Pflichtfeld",
                f"Bei Dienst-Typ {typ} ist eine erklärende Notiz erforderlich.")
            return
        self.accept()

    def get_daten(self) -> dict:
        from utils.models import DIENST_STUNDEN
        typ = self.cmb_dienst.currentData()
        # Stunden: bei A/F manuell, sonst aus DIENST_STUNDEN
        if typ in ("A", "F"):
            try:
                stunden = float(self.edt_stunden.text().strip())
            except ValueError:
                stunden = None
        else:
            stunden = DIENST_STUNDEN.get(typ) if typ else None

        abw_text = self.edt_abw.text().strip()
        abw = float(abw_text) if abw_text else None
        return {
            "dienst_typ":      typ,
            "stunden":         stunden,
            "zeit_von":        self.edt_von.text().strip() or None,
            "zeit_bis":        self.edt_bis.text().strip() or None,
            "abweichung_std":  abw,
            "abweichung_notiz": self.edt_abw_notiz.text().strip() or None,
            "fehler_notiz":    self.edt_fehler.text().strip() or None,
        }
