"""
gui/widgets/warning_banner.py
Wiederverwendbares Warn-Banner (roter Streifen, analog Nesk3).
"""
from PySide6.QtWidgets import QFrame, QHBoxLayout, QLabel, QPushButton
from PySide6.QtCore import Qt


class WarningBanner(QFrame):
    """
    Roter Banner für Fehler-Warnungen.
    Verwendung:
        banner.set_message("Text")
        banner.show()
    """

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("warningBanner")

        layout = QHBoxLayout(self)
        layout.setContentsMargins(12, 8, 8, 8)

        self._label = QLabel()
        self._label.setWordWrap(True)
        layout.addWidget(self._label, stretch=1)

        # Schließen-Button
        close_btn = QPushButton("✕")
        close_btn.setFixedSize(20, 20)
        close_btn.setStyleSheet("""
            QPushButton {
                background: transparent;
                color: white;
                border: none;
                font-size: 14px;
                font-weight: bold;
            }
            QPushButton:hover { color: #ffcccc; }
        """)
        close_btn.clicked.connect(self.hide)
        layout.addWidget(close_btn, alignment=Qt.AlignmentFlag.AlignTop)

    def set_message(self, text: str) -> None:
        self._label.setText(text)
