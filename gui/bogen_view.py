"""
gui/bogen_view.py
Druckfertige Zeiterfassungsbögen für einen Monat generieren.
"""
import os
from datetime import date

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QPushButton, QLabel,
    QComboBox, QMessageBox, QCheckBox, QGroupBox, QFormLayout,
    QLineEdit, QFrame,
)
from PySide6.QtCore import Qt

from utils.date_utils import MONATSNAMEN, monat_name
from pdf_gen.bogen_generator import generate_bogen


class BogenView(QWidget):
    def __init__(self):
        super().__init__()
        self._build_ui()
        self._load_mitarbeiter()

    def _build_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 24, 24, 24)
        layout.setSpacing(16)

        # Titel
        title = QLabel("📄  Zeiterfassungsbögen drucken")
        title.setObjectName("pageTitle")
        layout.addWidget(title)

        # ── Einstellungen-Karte ───────────────────────────────────────────────
        card = QFrame()
        card.setObjectName("contentCard")
        card_layout = QVBoxLayout(card)
        card_layout.setContentsMargins(20, 16, 20, 16)
        card_layout.setSpacing(12)

        form_group = QGroupBox("Bogen-Einstellungen")
        form = QFormLayout(form_group)

        # Monat/Jahr
        date_row = QHBoxLayout()
        self.cmb_monat = QComboBox()
        for i, m in enumerate(MONATSNAMEN, 1):
            self.cmb_monat.addItem(m, i)
        today = date.today()
        self.cmb_monat.setCurrentIndex(today.month - 1)
        date_row.addWidget(self.cmb_monat)

        date_row.addWidget(QLabel("Jahr:"))
        self.cmb_jahr = QComboBox()
        for y in range(today.year - 2, today.year + 2):
            self.cmb_jahr.addItem(str(y), y)
        self.cmb_jahr.setCurrentText(str(today.year))
        date_row.addWidget(self.cmb_jahr)
        date_row.addStretch()
        form.addRow("Monat:", date_row)

        # Mitarbeiter-Auswahl
        self.chk_alle_ma = QCheckBox("Alle aktiven Mitarbeiter")
        self.chk_alle_ma.setChecked(True)
        self.chk_alle_ma.stateChanged.connect(self._on_alle_toggle)
        form.addRow("", self.chk_alle_ma)

        self.cmb_mitarbeiter = QComboBox()
        self.cmb_mitarbeiter.setEnabled(False)
        self.cmb_mitarbeiter.setMinimumWidth(250)
        form.addRow("Einzelner MA:", self.cmb_mitarbeiter)

        card_layout.addWidget(form_group)

        # Ausgabepfad (Info)
        from config import OUTPUT_DIR
        self.lbl_output = QLabel(f"Ausgabe: {OUTPUT_DIR}")
        self.lbl_output.setStyleSheet("color: #666; font-size: 11px;")
        card_layout.addWidget(self.lbl_output)

        # Generieren-Button
        btn_gen = QPushButton("🖨️  Bögen generieren & öffnen")
        btn_gen.setObjectName("primaryButton")
        btn_gen.clicked.connect(self._generate)
        card_layout.addWidget(btn_gen, alignment=Qt.AlignmentFlag.AlignLeft)

        layout.addWidget(card)
        layout.addStretch()

        # Status
        self.lbl_status = QLabel("")
        self.lbl_status.setStyleSheet("color: #107e3e; font-size: 12px;")
        layout.addWidget(self.lbl_status)

    def showEvent(self, event):
        super().showEvent(event)
        self._load_mitarbeiter()

    def _load_mitarbeiter(self):
        from database.queries import get_alle_mitarbeiter
        self.cmb_mitarbeiter.clear()
        self._ma_liste = get_alle_mitarbeiter(nur_aktive=True)
        for ma in self._ma_liste:
            self.cmb_mitarbeiter.addItem(
                f"{ma['nachname']}, {ma['vorname']}", ma["id"])

    def _on_alle_toggle(self, state: int):
        self.cmb_mitarbeiter.setEnabled(state == 0)

    def _generate(self):
        from config import OUTPUT_DIR
        monat = self.cmb_monat.currentData()
        jahr  = self.cmb_jahr.currentData()

        if self.chk_alle_ma.isChecked():
            mitarbeiter = self._ma_liste
        else:
            ma_id = self.cmb_mitarbeiter.currentData()
            mitarbeiter = [m for m in self._ma_liste if m["id"] == ma_id]

        if not mitarbeiter:
            QMessageBox.warning(self, "Hinweis", "Keine Mitarbeiter ausgewählt.")
            return

        erzeugte: list[str] = []
        fehler:   list[str] = []

        for ma in mitarbeiter:
            name = f"{ma['nachname']} {ma['vorname']}"
            safe_name = name.replace(" ", "_").replace("/", "-")
            fname = f"Zeiterfassung_{safe_name}_{jahr}_{monat:02d}.pdf"
            out_path = os.path.join(OUTPUT_DIR, fname)
            try:
                generate_bogen(
                    out_path,
                    mitarbeiter_name=name,
                    personal_nr=ma.get("personal_nr") or "",
                    year=jahr,
                    month=monat,
                )
                erzeugte.append(out_path)
            except Exception as exc:
                fehler.append(f"{name}: {exc}")

        if fehler:
            QMessageBox.warning(
                self, "Teilfehler",
                f"{len(erzeugte)} Bögen erstellt, {len(fehler)} Fehler:\n"
                + "\n".join(fehler))

        if erzeugte:
            monat_str = monat_name(monat)
            self.lbl_status.setText(
                f"✅  {len(erzeugte)} Bogen/Bögen für {monat_str} {jahr} "
                f"erstellt in: {OUTPUT_DIR}")
            # Ersten Bogen in Windows öffnen
            try:
                os.startfile(erzeugte[0])
            except Exception:
                pass
