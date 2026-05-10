"""
gui/mitarbeiter_view.py
Mitarbeiterverwaltung: Übersicht, Anlegen, Bearbeiten, Deaktivieren.
Design analog Nesk3.
"""
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QPushButton, QLabel,
    QTableWidget, QTableWidgetItem, QMessageBox, QDialog,
    QFormLayout, QLineEdit, QCheckBox, QHeaderView, QFrame,
    QDialogButtonBox,
)
from PySide6.QtCore import Qt
from PySide6.QtGui import QColor


class _MitarbeiterDialog(QDialog):
    """Dialog zum Anlegen / Bearbeiten eines Mitarbeiters."""

    def __init__(self, parent=None, daten: dict = None):
        super().__init__(parent)
        self.setWindowTitle("Mitarbeiter bearbeiten" if daten else "Neuer Mitarbeiter")
        self.setMinimumWidth(380)
        self._build_ui(daten or {})

    def _build_ui(self, daten: dict):
        layout = QVBoxLayout(self)

        form = QFormLayout()
        self.edt_vorname    = QLineEdit(daten.get("vorname", ""))
        self.edt_nachname   = QLineEdit(daten.get("nachname", ""))
        self.edt_personal   = QLineEdit(daten.get("personal_nr", "") or "")
        self.edt_kuerzel    = QLineEdit(daten.get("kuerzel", "") or "")
        self.chk_aktiv      = QCheckBox()
        self.chk_aktiv.setChecked(bool(daten.get("aktiv", True)))

        form.addRow("Vorname *:", self.edt_vorname)
        form.addRow("Nachname *:", self.edt_nachname)
        form.addRow("Personalnummer:", self.edt_personal)
        form.addRow("Kürzel:", self.edt_kuerzel)
        form.addRow("Aktiv:", self.chk_aktiv)
        layout.addLayout(form)

        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok |
            QDialogButtonBox.StandardButton.Cancel
        )
        buttons.accepted.connect(self._validate_and_accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

    def _validate_and_accept(self):
        if not self.edt_vorname.text().strip():
            QMessageBox.warning(self, "Fehler", "Vorname ist Pflichtfeld.")
            return
        if not self.edt_nachname.text().strip():
            QMessageBox.warning(self, "Fehler", "Nachname ist Pflichtfeld.")
            return
        self.accept()

    def get_daten(self) -> dict:
        return {
            "vorname":    self.edt_vorname.text().strip(),
            "nachname":   self.edt_nachname.text().strip(),
            "personal_nr": self.edt_personal.text().strip(),
            "kuerzel":    self.edt_kuerzel.text().strip(),
            "aktiv":      self.chk_aktiv.isChecked(),
        }


class MitarbeiterView(QWidget):
    def __init__(self):
        super().__init__()
        self._build_ui()
        self._load()

    def _build_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 24, 24, 24)
        layout.setSpacing(16)

        # Titel
        title = QLabel("👤  Mitarbeiterverwaltung")
        title.setObjectName("pageTitle")
        layout.addWidget(title)

        # Toolbar
        toolbar = QHBoxLayout()
        btn_neu = QPushButton("➕  Neu")
        btn_neu.setObjectName("primaryButton")
        btn_neu.clicked.connect(self._on_neu)
        toolbar.addWidget(btn_neu)

        self.btn_bearbeiten = QPushButton("✏️  Bearbeiten")
        self.btn_bearbeiten.setObjectName("secondaryButton")
        self.btn_bearbeiten.clicked.connect(self._on_bearbeiten)
        toolbar.addWidget(self.btn_bearbeiten)

        self.btn_deaktivieren = QPushButton("🚫  Deaktivieren")
        self.btn_deaktivieren.setObjectName("dangerButton")
        self.btn_deaktivieren.clicked.connect(self._on_deaktivieren)
        toolbar.addWidget(self.btn_deaktivieren)

        toolbar.addStretch()

        self.chk_inaktive = QCheckBox("Inaktive anzeigen")
        self.chk_inaktive.stateChanged.connect(self._load)
        toolbar.addWidget(self.chk_inaktive)

        layout.addLayout(toolbar)

        # Tabelle
        cols = ["ID", "Nachname", "Vorname", "Pers.-Nr.", "Kürzel", "Status"]
        self.table = QTableWidget(0, len(cols))
        self.table.setHorizontalHeaderLabels(cols)
        self.table.setAlternatingRowColors(True)
        self.table.setSelectionBehavior(
            QTableWidget.SelectionBehavior.SelectRows)
        self.table.setEditTriggers(
            QTableWidget.EditTrigger.NoEditTriggers)
        self.table.horizontalHeader().setSectionResizeMode(
            1, QHeaderView.ResizeMode.Stretch)
        self.table.horizontalHeader().setSectionResizeMode(
            2, QHeaderView.ResizeMode.Stretch)
        self.table.setColumnWidth(0, 50)
        self.table.verticalHeader().setVisible(False)
        self.table.doubleClicked.connect(self._on_bearbeiten)
        layout.addWidget(self.table, stretch=1)

    def _load(self):
        from database.queries import get_alle_mitarbeiter
        nur_aktive = not self.chk_inaktive.isChecked()
        mitarbeiter = get_alle_mitarbeiter(nur_aktive=nur_aktive)

        self.table.setRowCount(0)
        self._daten: list[dict] = mitarbeiter

        for ma in mitarbeiter:
            row = self.table.rowCount()
            self.table.insertRow(row)
            self.table.setItem(row, 0, QTableWidgetItem(str(ma["id"])))
            self.table.setItem(row, 1, QTableWidgetItem(ma["nachname"]))
            self.table.setItem(row, 2, QTableWidgetItem(ma["vorname"]))
            self.table.setItem(row, 3, QTableWidgetItem(ma.get("personal_nr") or ""))
            self.table.setItem(row, 4, QTableWidgetItem(ma.get("kuerzel") or ""))
            status = "Aktiv" if ma.get("aktiv", 1) else "Inaktiv"
            status_item = QTableWidgetItem(status)
            if not ma.get("aktiv", 1):
                status_item.setForeground(QColor("#bb0000"))
            self.table.setItem(row, 5, status_item)

    def _selected_ma(self) -> dict | None:
        row = self.table.currentRow()
        if row < 0 or row >= len(self._daten):
            return None
        return self._daten[row]

    def _on_neu(self):
        dlg = _MitarbeiterDialog(self)
        if dlg.exec() == QDialog.DialogCode.Accepted:
            from database.queries import insert_mitarbeiter
            d = dlg.get_daten()
            try:
                insert_mitarbeiter(
                    d["vorname"], d["nachname"],
                    d["personal_nr"], d["kuerzel"]
                )
                self._load()
            except Exception as e:
                QMessageBox.critical(self, "Fehler",
                                     f"Mitarbeiter konnte nicht angelegt werden:\n{e}")

    def _on_bearbeiten(self):
        ma = self._selected_ma()
        if not ma:
            QMessageBox.information(self, "Hinweis",
                                    "Bitte einen Mitarbeiter auswählen.")
            return
        dlg = _MitarbeiterDialog(self, daten=ma)
        if dlg.exec() == QDialog.DialogCode.Accepted:
            from database.queries import update_mitarbeiter
            d = dlg.get_daten()
            try:
                update_mitarbeiter(
                    ma["id"], d["vorname"], d["nachname"],
                    d["personal_nr"], d["kuerzel"], d["aktiv"]
                )
                self._load()
            except Exception as e:
                QMessageBox.critical(self, "Fehler",
                                     f"Speichern fehlgeschlagen:\n{e}")

    def _on_deaktivieren(self):
        ma = self._selected_ma()
        if not ma:
            QMessageBox.information(self, "Hinweis",
                                    "Bitte einen Mitarbeiter auswählen.")
            return
        name = f"{ma['vorname']} {ma['nachname']}"
        aktiv = bool(ma.get("aktiv", 1))
        aktion = "reaktivieren" if not aktiv else "deaktivieren"

        reply = QMessageBox.question(
            self, f"Mitarbeiter {aktion}",
            f"Möchten Sie {name} wirklich {aktion}?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )
        if reply == QMessageBox.StandardButton.Yes:
            from database.queries import set_mitarbeiter_aktiv
            set_mitarbeiter_aktiv(ma["id"], not aktiv)
            self._load()
