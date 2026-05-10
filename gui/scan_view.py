"""
gui/scan_view.py
Scan-Import, OCR-Trigger und manuelle Nachbearbeitung.
OCR läuft in QThread damit die UI reaktionsfähig bleibt.
"""
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QPushButton, QLabel,
    QFileDialog, QComboBox, QTableWidget, QTableWidgetItem,
    QMessageBox, QProgressBar, QFrame, QHeaderView, QSizePolicy,
)
from PySide6.QtCore import QThread, Signal, Qt
from PySide6.QtGui import QColor

import cd
from gui.widgets.warning_banner import WarningBanner
from utils.date_utils import MONATSNAMEN


# ── OCR-Hintergrundthread ─────────────────────────────────────────────────────

class OcrThread(QThread):
    """
    Führt den OCR-Scan im Hintergrundthread durch.
    EasyOCR blockiert sonst die UI.
    """
    fertig = Signal(int, int, int)   # bogen_id, monat, jahr
    fehler = Signal(str)             # Fehlermeldung

    def __init__(self, pdf_path: str, mitarbeiter_id: int,
                 monat: int, jahr: int):
        super().__init__()
        self.pdf_path       = pdf_path
        self.mitarbeiter_id = mitarbeiter_id
        self.monat          = monat
        self.jahr           = jahr

    def run(self):
        try:
            from ocr.pdf_processor import process_scan
            bogen_id, monat, jahr = process_scan(
                self.pdf_path, self.mitarbeiter_id, self.monat, self.jahr
            )
            self.fertig.emit(bogen_id, monat, jahr)
        except Exception as exc:
            self.fehler.emit(str(exc))


# ── ScanView ──────────────────────────────────────────────────────────────────

class ScanView(QWidget):
    def __init__(self):
        super().__init__()
        self._current_bogen_id: int | None = None
        self._ocr_thread: OcrThread | None = None
        self._build_ui()
        self._load_mitarbeiter()

    def _build_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 24, 24, 24)
        layout.setSpacing(12)

        # Titel
        title = QLabel("📷  Scan / OCR-Import")
        title.setObjectName("pageTitle")
        layout.addWidget(title)

        # Warnungs-Banner (initial verborgen)
        self.warning_banner = WarningBanner()
        self.warning_banner.hide()
        layout.addWidget(self.warning_banner)

        # ── Auswahl-Leiste ────────────────────────────────────────────────────
        form = QFrame()
        form.setObjectName("contentCard")
        form_layout = QHBoxLayout(form)
        form_layout.setContentsMargins(16, 12, 16, 12)

        form_layout.addWidget(QLabel("Mitarbeiter:"))
        self.cmb_mitarbeiter = QComboBox()
        self.cmb_mitarbeiter.setMinimumWidth(220)
        form_layout.addWidget(self.cmb_mitarbeiter)

        form_layout.addWidget(QLabel("Monat:"))
        self.cmb_monat = QComboBox()
        for i, m in enumerate(MONATSNAMEN, 1):
            self.cmb_monat.addItem(m, i)
        from datetime import date
        today = date.today()
        self.cmb_monat.setCurrentIndex(today.month - 1)
        form_layout.addWidget(self.cmb_monat)

        form_layout.addWidget(QLabel("Jahr:"))
        self.cmb_jahr = QComboBox()
        year = today.year
        for y in range(year - 2, year + 2):
            self.cmb_jahr.addItem(str(y), y)
        self.cmb_jahr.setCurrentText(str(year))
        form_layout.addWidget(self.cmb_jahr)

        self.btn_monat_uebernehmen = QPushButton("Übernehmen")
        self.btn_monat_uebernehmen.setToolTip(
            "Monat/Jahr des geladenen Bogens in der Datenbank aktualisieren")
        self.btn_monat_uebernehmen.setEnabled(False)
        self.btn_monat_uebernehmen.clicked.connect(self._update_bogen_monat)
        form_layout.addWidget(self.btn_monat_uebernehmen)

        form_layout.addStretch()
        layout.addWidget(form)

        # Scan-Button
        btn_scan = QPushButton("📷  PDF importieren & OCR starten")
        btn_scan.setObjectName("primaryButton")
        btn_scan.clicked.connect(self._start_scan)
        layout.addWidget(btn_scan)

        # Fortschrittsbalken (indeterminate, während OCR läuft)
        self.progress = QProgressBar()
        self.progress.setRange(0, 0)
        self.progress.hide()
        layout.addWidget(self.progress)

        # Hinweis-Label
        self.lbl_status = QLabel("Kein Scan geladen.")
        self.lbl_status.setStyleSheet("color: #666; font-size: 12px;")
        layout.addWidget(self.lbl_status)

        # ── Ergebnis-Tabelle ──────────────────────────────────────────────────
        cols = ["Woche", "Tag", "Datum", "Dienst", "Von", "Bis",
                "Std.", "Abweichung", "Notiz"]
        self.table = QTableWidget(0, len(cols))
        self.table.setHorizontalHeaderLabels(cols)
        self.table.setAlternatingRowColors(True)
        self.table.setSelectionBehavior(
            QTableWidget.SelectionBehavior.SelectRows)
        self.table.horizontalHeader().setSectionResizeMode(
            8, QHeaderView.ResizeMode.Stretch)
        self.table.verticalHeader().setVisible(False)
        self.table.cellDoubleClicked.connect(self._on_cell_double_clicked)
        layout.addWidget(self.table, stretch=1)

        # Speichern-Button
        btn_save = QPushButton("💾  Änderungen speichern")
        btn_save.setObjectName("primaryButton")
        btn_save.clicked.connect(self._save_changes)
        layout.addWidget(btn_save)

    def _load_mitarbeiter(self):
        from database.queries import get_alle_mitarbeiter
        self.cmb_mitarbeiter.clear()
        for ma in get_alle_mitarbeiter():
            self.cmb_mitarbeiter.addItem(
                f"{ma['nachname']}, {ma['vorname']}", ma["id"])

    def _start_scan(self):
        path, _ = QFileDialog.getOpenFileName(
            self, "PDF auswählen", "", "PDF-Dateien (*.pdf)")
        if not path:
            return

        ma_id = self.cmb_mitarbeiter.currentData()
        monat = self.cmb_monat.currentData()
        jahr  = self.cmb_jahr.currentData()

        if ma_id is None:
            QMessageBox.warning(self, "Hinweis",
                                "Bitte einen Mitarbeiter auswählen.")
            return

        self.lbl_status.setText(f"OCR wird verarbeitet: {path}")
        self.progress.show()

        self._ocr_thread = OcrThread(path, ma_id, monat, jahr)
        self._ocr_thread.fertig.connect(self._on_ocr_done)
        self._ocr_thread.fehler.connect(self._on_ocr_error)
        self._ocr_thread.start()

    def _on_ocr_done(self, bogen_id: int, monat: int, jahr: int):
        self.progress.hide()
        self._current_bogen_id = bogen_id
        # ComboBoxen auf erkannten Monat/Jahr setzen
        monat_idx = self.cmb_monat.findData(monat)
        if monat_idx >= 0:
            self.cmb_monat.setCurrentIndex(monat_idx)
        jahr_idx = self.cmb_jahr.findData(jahr)
        if jahr_idx >= 0:
            self.cmb_jahr.setCurrentIndex(jahr_idx)
        self.btn_monat_uebernehmen.setEnabled(True)
        self.lbl_status.setText(
            f"OCR abgeschlossen. Bogen-ID: {bogen_id} – Ergebnisse prüfen.")
        self._load_eintraege(bogen_id)

    def _update_bogen_monat(self):
        if self._current_bogen_id is None:
            return
        monat = self.cmb_monat.currentData()
        jahr  = self.cmb_jahr.currentData()
        from database.queries import update_bogen_monat_jahr
        update_bogen_monat_jahr(self._current_bogen_id, monat, jahr)
        self.lbl_status.setText(
            f"Monat/Jahr aktualisiert: {self.cmb_monat.currentText()} {jahr}")

    def _on_ocr_error(self, msg: str):
        self.progress.hide()
        self.lbl_status.setText("Fehler beim OCR-Vorgang.")
        QMessageBox.critical(
            self, "OCR-Fehler",
            f"Fehler bei der Verarbeitung:\n{msg}")

    def _load_eintraege(self, bogen_id: int):
        from database.queries import get_bogen_eintraege
        eintraege = get_bogen_eintraege(bogen_id)
        self.table.setRowCount(0)
        self.warning_banner.hide()
        has_error = False
        af_rows: list[tuple[int, str]] = []   # (row_index, dienst_typ)

        for e in eintraege:
            row = self.table.rowCount()
            self.table.insertRow(row)
            self.table.setItem(row, 0, QTableWidgetItem(str(e["woche_nr"])))
            self.table.setItem(row, 1, QTableWidgetItem(e["wochentag"]))
            self.table.setItem(row, 2, QTableWidgetItem(e.get("datum") or ""))
            self.table.setItem(row, 3,
                QTableWidgetItem(e.get("dienst_typ") or ""))
            self.table.setItem(row, 4,
                QTableWidgetItem(e.get("zeit_von") or ""))
            self.table.setItem(row, 5,
                QTableWidgetItem(e.get("zeit_bis") or ""))
            self.table.setItem(row, 6,
                QTableWidgetItem(
                    f"{e['stunden']:.1f}" if e.get("stunden") is not None else "–"))
            self.table.setItem(row, 7,
                QTableWidgetItem(
                    str(e["abweichung_std"]) if e.get("abweichung_std") else ""))
            self.table.setItem(row, 8,
                QTableWidgetItem(e.get("fehler_notiz") or ""))

            typ = e.get("dienst_typ")
            if typ in ("A", "F"):
                af_rows.append((row, typ))
                has_error = True

            if e.get("hat_fehler"):
                has_error = True
                for col in range(self.table.columnCount()):
                    item = self.table.item(row, col)
                    if item:
                        item.setBackground(cd.COLOR_ERROR_BG)

        if af_rows:
            typen = [t for _, t in af_rows]
            has_a = "A" in typen
            has_f = "F" in typen
            has_both = has_a and has_f

            parts = []
            if has_a:
                parts.append(f"A-Einträge ({typen.count('A')}x) – Stunden manuell prüfen/eintragen")
            if has_f:
                parts.append(f"F-Einträge ({typen.count('F')}x) – Pflichüberprüfung erforderlich")
            if has_both:
                parts.append("⚠️ Kombination A + F gefunden – bitte jeden Eintrag einzeln prüfen!")

            ma_name = self.cmb_mitarbeiter.currentText()
            self.warning_banner.set_message(
                f"⚠️  Prüfbedarf für {ma_name}: " + "  |  ".join(parts) +
                "\n→ Doppelklick auf Zeile zum Bearbeiten")
            self.warning_banner.show()
        elif has_error:
            ma_name = self.cmb_mitarbeiter.currentText()
            self.warning_banner.set_message(
                f"⚠️  Fehler-Einträge erkannt für: {ma_name} – "
                "Bitte Zeilen prüfen und Notiz ergänzen.")
            self.warning_banner.show()

    def _on_cell_double_clicked(self, row: int, col: int):
        """
        Doppelklick auf eine Zeile öffnet Bearbeitungs-Dialog.
        A → Stunden + Notiz manuell eintragen.
        F → Fehler-Notiz eintragen (Pflicht).
        Beliebige Zeile → Von/Bis-Zeiten nachtragen.
        """
        if self._current_bogen_id is None:
            return
        from database.queries import get_bogen_eintraege
        eintraege = get_bogen_eintraege(self._current_bogen_id)
        if row >= len(eintraege):
            return
        e = eintraege[row]
        typ = e.get("dienst_typ")

        from gui.zeiterfassung_view import _EintragDialog
        from PySide6.QtWidgets import QDialog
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

    def _save_changes(self):
        """Schreibt manuelle Änderungen aus der Tabelle in die DB zurück."""
        if self._current_bogen_id is None:
            QMessageBox.information(
                self, "Hinweis", "Es wurde noch kein Bogen geladen.")
            return

        from database.queries import get_bogen_eintraege
        from database.db_manager import get_connection

        eintraege = get_bogen_eintraege(self._current_bogen_id)
        with get_connection() as conn:
            for row_i, e in enumerate(eintraege):
                von_item   = self.table.item(row_i, 4)
                bis_item   = self.table.item(row_i, 5)
                abw_item   = self.table.item(row_i, 7)
                notiz_item = self.table.item(row_i, 8)
                von_val   = von_item.text().strip()   if von_item  else None
                bis_val   = bis_item.text().strip()   if bis_item  else None
                abw_val   = (float(abw_item.text())
                             if abw_item and abw_item.text() else None)
                notiz_val = notiz_item.text() if notiz_item else None

                conn.execute(
                    """UPDATE zeiterfassung_eintrag
                       SET zeit_von=?, zeit_bis=?,
                           abweichung_std=?, fehler_notiz=?,
                           manuell_bearbeitet=1,
                           geaendert_am=datetime('now')
                       WHERE id=?""",
                    (von_val or None, bis_val or None,
                     abw_val, notiz_val, e["id"])
                )

        QMessageBox.information(
            self, "Gespeichert", "Änderungen wurden gespeichert.")
