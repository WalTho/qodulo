"""Panneau de saisie du contenu QR : sélecteur de type + formulaire adaptatif."""

from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QComboBox, QStackedWidget,
    QScrollArea, QLabel, QPushButton, QFrame
)
from PyQt6.QtCore import pyqtSignal, Qt

from utils.qr_builder import QR_TYPES, build_qr_result, parse_qr_string, soft_hint
from qr_types.type_widgets import (
    UrlWidget, PhoneWidget, SmsWidget, EmailWidget,
    VCardWidget, WifiWidget, GpsWidget, EventWidget
)

TYPE_ORDER = ["url", "tel", "sms", "email", "vcard", "wifi", "gps", "event"]
TYPE_WIDGETS = {
    "url":   UrlWidget,
    "tel":   PhoneWidget,
    "sms":   SmsWidget,
    "email": EmailWidget,
    "vcard": VCardWidget,
    "wifi":  WifiWidget,
    "gps":   GpsWidget,
    "event": EventWidget,
}


class QrValueInput(QWidget):
    """Émet ``qr_string_changed`` (chaîne vide si rien d'encodable).
    ``last_error`` contient le message de validation courant (ou "")."""
    qr_string_changed = pyqtSignal(str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self._building = False
        self.last_error = ""
        self._setup_ui()

    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(10)

        header = QHBoxLayout()
        header.setSpacing(8)
        title = QLabel("CONTENU")
        title.setObjectName("sectionTitle")
        header.addWidget(title)
        header.addStretch()
        self.clear_btn = QPushButton("Effacer")
        self.clear_btn.setObjectName("linkBtn")
        self.clear_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.clear_btn.setToolTip("Vider les champs du formulaire courant")
        self.clear_btn.clicked.connect(self._clear_current)
        header.addWidget(self.clear_btn)
        layout.addLayout(header)

        self.type_combo = QComboBox()
        self.type_combo.setToolTip("Type de contenu à encoder")
        self.type_combo.setAccessibleName("Type de QR code")
        for key in TYPE_ORDER:
            self.type_combo.addItem(QR_TYPES[key], key)
        self.type_combo.currentIndexChanged.connect(self._on_type_changed)
        layout.addWidget(self.type_combo)

        self.stack = QStackedWidget()
        self._type_widgets: dict[str, "BaseTypeWidget"] = {}
        for key in TYPE_ORDER:
            widget = TYPE_WIDGETS[key]()
            widget.data_changed.connect(self._on_data_changed)
            self._type_widgets[key] = widget
            scroll = QScrollArea()
            scroll.setWidgetResizable(True)
            scroll.setFrameShape(QFrame.Shape.NoFrame)
            holder = QWidget()  # aligne le formulaire en haut, sans étirer les lignes
            hl = QVBoxLayout(holder)
            hl.setContentsMargins(0, 0, 4, 0)
            hl.addWidget(widget)
            hl.addStretch(1)
            scroll.setWidget(holder)
            self.stack.addWidget(scroll)
        self.message = QLabel("")
        self.message.setWordWrap(True)
        self.message.setMinimumHeight(36)
        self.message.setAlignment(Qt.AlignmentFlag.AlignTop | Qt.AlignmentFlag.AlignLeft)
        layout.addWidget(self.message)
        layout.addWidget(self.stack, 1)

    # ── API publique ─────────────────────────────────────────────────────────

    def load_from_qr_string(self, qr_string: str):
        """Analyse une chaîne QR brute et remplit le bon formulaire."""
        qr_type, data = parse_qr_string(qr_string)
        self._building = True
        try:
            idx = TYPE_ORDER.index(qr_type)
            self.type_combo.setCurrentIndex(idx)
            self.stack.setCurrentIndex(idx)
            self._type_widgets[qr_type].set_data(data)
        finally:
            self._building = False
        self._emit_current()

    def current_qr_string(self) -> str:
        return self._compute()[0]

    def focus_first_field(self):
        self._type_widgets[self.type_combo.currentData()].first_field().setFocus()

    # ── interne ──────────────────────────────────────────────────────────────

    def _compute(self):
        qr_type = self.type_combo.currentData()
        data = self._type_widgets[qr_type].get_data()
        value, error = build_qr_result(qr_type, data)
        return value, error, soft_hint(qr_type, data)

    def _emit_current(self):
        value, error, hint = self._compute()
        self.last_error = error
        if error:
            self.message.setObjectName("errorText")
            self.message.setText(error)
        else:
            self.message.setObjectName("warnText" if hint else "hint")
            self.message.setText(hint)
        self.message.style().unpolish(self.message)
        self.message.style().polish(self.message)
        self.qr_string_changed.emit(value)

    def _on_type_changed(self, index: int):
        self.stack.setCurrentIndex(index)
        self._on_data_changed()

    def _on_data_changed(self):
        if not self._building:
            self._emit_current()

    def _clear_current(self):
        widget = self._type_widgets[self.type_combo.currentData()]
        widget.clear()
        widget.first_field().setFocus()
