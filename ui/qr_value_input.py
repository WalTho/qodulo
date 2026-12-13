"""Panneau de saisie du contenu QR : sélecteur de type (onglets à icônes) + formulaire adaptatif."""

from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QStackedWidget, QScrollArea, QLabel, QPushButton, QFrame
)
from PyQt6.QtCore import pyqtSignal, Qt

from utils.qr_builder import QR_TYPES, build_qr_result, parse_qr_string, soft_hint
from qr_types.type_widgets import (
    UrlWidget, PhoneWidget, SmsWidget, EmailWidget,
    VCardWidget, WifiWidget, GpsWidget, EventWidget
)
from ui.widgets import TypeSelector, Notice, SoftCombo, IconButton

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
# libellé court + icône de chaque onglet
TAB_LABELS = {
    "url": "Lien", "tel": "Appel", "sms": "SMS", "email": "E-mail",
    "vcard": "Contact", "wifi": "Wi-Fi", "gps": "Lieu", "event": "Agenda",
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
        self._layout = layout
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(12)

        header = QHBoxLayout()
        header.setSpacing(8)
        title = QLabel("Que voulez-vous encoder ?")
        title.setObjectName("heading")
        self._heading = title
        header.addWidget(title)
        header.addStretch()
        layout.addLayout(header)

        # Le combo reste la source de vérité (logique, tests) ; il est masqué : le sélecteur le pilote.
        self.type_combo = SoftCombo(self)
        self.type_combo.setAccessibleName("Type de QR code")
        for key in TYPE_ORDER:
            self.type_combo.addItem(QR_TYPES[key], key)
        self.type_combo.currentIndexChanged.connect(self._on_type_changed)
        self.type_combo.setVisible(False)

        self.selector = TypeSelector([(k, TAB_LABELS[k], k) for k in TYPE_ORDER], cols=4)
        self.selector.setToolTip("Type de contenu à encoder (flèches du clavier pour changer)")
        self.selector.changed.connect(self.type_combo.setCurrentIndex)
        layout.addWidget(self.selector)

        sub = QHBoxLayout()
        sub.setContentsMargins(2, 4, 0, 0)
        self.type_name = QLabel("")
        self.type_name.setObjectName("sectionTitle")
        sub.addWidget(self.type_name)
        sub.addStretch()
        self.clear_btn = IconButton("eraser", "Effacer", role="muted", size=14)
        self.clear_btn.setObjectName("linkBtn")
        self.clear_btn.setToolTip("Vider les champs du formulaire courant")
        self.clear_btn.clicked.connect(self._clear_current)
        sub.addWidget(self.clear_btn)
        layout.addLayout(sub)

        self.stack = QStackedWidget()
        self._type_widgets: dict[str, "BaseTypeWidget"] = {}
        for key in TYPE_ORDER:
            widget = TYPE_WIDGETS[key]()
            widget.data_changed.connect(self._on_data_changed)
            self._type_widgets[key] = widget
            scroll = QScrollArea()
            scroll.setWidgetResizable(True)
            scroll.setFrameShape(QFrame.Shape.NoFrame)
            scroll.setFocusPolicy(Qt.FocusPolicy.NoFocus)
            scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
            holder = QWidget()  # aligne le formulaire en haut, sans étirer les lignes
            holder.setObjectName("formHolder")
            hl = QVBoxLayout(holder)
            hl.setContentsMargins(3, 4, 8, 6)
            hl.addWidget(widget)
            hl.addStretch(1)
            scroll.setWidget(holder)
            self.stack.addWidget(scroll)
        layout.addWidget(self.stack, 1)

        self.message = Notice()
        layout.addWidget(self.message)
        self._sync_type_name()

    def set_compact(self, on: bool):
        """Fenêtre basse : titre masqué, tuiles et espacements resserrés pour laisser la place au formulaire."""
        self._heading.setVisible(not on)
        self.selector.set_compact(on)
        self._layout.setSpacing(8 if on else 12)

    # ── API publique ─────────────────────────────────────────────────────────

    def load_from_qr_string(self, qr_string: str):
        """Analyse une chaîne QR brute et remplit le bon formulaire."""
        qr_type, data = parse_qr_string(qr_string)
        self._building = True
        try:
            idx = TYPE_ORDER.index(qr_type)
            self.type_combo.setCurrentIndex(idx)
            self.stack.setCurrentIndex(idx)
            self.selector.set_current(idx, emit=False)
            self._sync_type_name()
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

    def _sync_type_name(self):
        self.type_name.setText(self.type_combo.currentText())

    def _emit_current(self):
        value, error, hint = self._compute()
        self.last_error = error
        if error:
            self.message.set_kind("error")
            self.message.setText(error)
        else:
            self.message.set_kind("warn" if hint else "hint")
            self.message.setText(hint)
        self.qr_string_changed.emit(value)

    def _on_type_changed(self, index: int):
        self.stack.setCurrentIndex(index)
        self.selector.set_current(index, emit=False)
        self._sync_type_name()
        self._on_data_changed()

    def _on_data_changed(self):
        if not self._building:
            self._emit_current()

    def _clear_current(self):
        widget = self._type_widgets[self.type_combo.currentData()]
        widget.clear()
        widget.first_field().setFocus()
