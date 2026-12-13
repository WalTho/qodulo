"""Formulaires de saisie pour chaque type de QR code."""

from PyQt6.QtWidgets import (
    QWidget, QGridLayout, QLabel, QLineEdit, QTextEdit, QComboBox
)
from PyQt6.QtCore import pyqtSignal, Qt

from ui.widgets import SoftCombo, Switch


class BaseTypeWidget(QWidget):
    """Base : chaque sous-classe déclare ses champs dans ``self._fields``
    (clé -> widget) ; get/set/clear sont génériques. Disposition en grille :
    libellé au-dessus du champ, deux champs courts possibles sur une même ligne."""
    data_changed = pyqtSignal()

    def __init__(self):
        super().__init__()
        self.setObjectName("typeForm")
        self._fields: dict[str, QWidget] = {}
        self._grid = QGridLayout(self)
        self._grid.setContentsMargins(0, 0, 0, 0)
        self._grid.setHorizontalSpacing(12)
        self._grid.setVerticalSpacing(5)
        self._grid.setColumnStretch(0, 1)
        self._grid.setColumnStretch(1, 1)
        self._row = 0
        self._pending_half = None  # (colonne libre) quand une moitié de ligne est ouverte

    # -- fabriques ----------------------------------------------------------
    def _add(self, key: str, label: str, widget: QWidget, tip: str = "", half: bool = False) -> QWidget:
        if tip:
            widget.setToolTip(tip)
        self._fields[key] = widget
        lbl = QLabel(label)
        lbl.setBuddy(widget)
        if half:
            if self._pending_half is None:
                self._grid.addWidget(lbl, self._row, 0)
                self._grid.addWidget(widget, self._row + 1, 0)
                self._pending_half = 1
            else:
                self._grid.addWidget(lbl, self._row, 1)
                self._grid.addWidget(widget, self._row + 1, 1)
                self._pending_half = None
                self._row += 3
        else:
            self._flush_half()
            self._grid.addWidget(lbl, self._row, 0, 1, 2)
            self._grid.addWidget(widget, self._row + 1, 0, 1, 2)
            self._row += 3
        for r in range(2, self._row + 3, 3):
            self._grid.setRowMinimumHeight(r, 10)
        return widget

    def _flush_half(self):
        if self._pending_half is not None:
            self._pending_half = None
            self._row += 3

    def _add_raw(self, widget: QWidget):
        self._flush_half()
        self._grid.addWidget(widget, self._row, 0, 1, 2)
        self._row += 1

    def _line(self, key, label, placeholder="", tip="", half=False):
        w = QLineEdit()
        w.setPlaceholderText(placeholder)
        w.textChanged.connect(self.data_changed)
        return self._add(key, label, w, tip, half)

    def _text(self, key, label, placeholder="", tip="", min_h=70, max_h=140):
        w = QTextEdit()
        w.setAcceptRichText(False)
        w.setPlaceholderText(placeholder)
        w.setMinimumHeight(min_h)
        w.setMaximumHeight(max_h)
        w.setTabChangesFocus(True)
        w.textChanged.connect(self.data_changed)
        return self._add(key, label, w, tip)

    def _combo(self, key, label, items, tip=""):
        w = SoftCombo()
        w.addItems(items)
        w.currentTextChanged.connect(self.data_changed)
        return self._add(key, label, w, tip)

    # -- API ----------------------------------------------------------------
    @staticmethod
    def _get(w):
        if isinstance(w, QTextEdit):
            return w.toPlainText()
        if isinstance(w, QComboBox):
            return w.currentText()
        return w.text()

    @staticmethod
    def _set(w, value):
        if isinstance(w, QTextEdit):
            w.setPlainText(value)
        elif isinstance(w, QComboBox):
            idx = w.findText(value)
            w.setCurrentIndex(idx if idx >= 0 else 0)
        else:
            w.setText(value)

    def get_data(self) -> dict:
        return {k: self._get(w) for k, w in self._fields.items()}

    def set_data(self, data: dict):
        widgets = list(self._fields.values())
        for w in widgets:
            w.blockSignals(True)
        for k, w in self._fields.items():
            self._set(w, data.get(k, ""))
        for w in widgets:
            w.blockSignals(False)

    def clear(self):
        self.set_data({})
        self.data_changed.emit()

    def first_field(self) -> QWidget:
        return next(iter(self._fields.values()))


class UrlWidget(BaseTypeWidget):
    def __init__(self):
        super().__init__()
        self._text("text", "URL / Texte", "https://exemple.com ou texte libre",
                   "Adresse web ou texte quelconque (plusieurs lignes possibles).",
                   min_h=110, max_h=260)


class PhoneWidget(BaseTypeWidget):
    def __init__(self):
        super().__init__()
        self._line("phone", "Numéro", "+33 6 00 00 00 00",
                   "Format international conseillé : +33 6 12 34 56 78")


class SmsWidget(BaseTypeWidget):
    def __init__(self):
        super().__init__()
        self._line("number", "Numéro", "+33 6 00 00 00 00")
        self._text("message", "Message", "Votre message…", "Texte pré-rempli (facultatif).")


class EmailWidget(BaseTypeWidget):
    def __init__(self):
        super().__init__()
        self._line("addr", "Adresse", "contact@exemple.com")
        self._line("subject", "Objet", "Objet du mail", "Facultatif.")
        self._text("body", "Message", "Corps du message…", "Facultatif.")


class VCardWidget(BaseTypeWidget):
    FIELDS = [
        ("firstName",  "Prénom"),
        ("lastName",   "Nom"),
        ("company",    "Société"),
        ("title",      "Titre"),
        ("phone",      "Téléphone"),
        ("email",      "Email"),
        ("website",    "Site web"),
        ("street",     "Rue"),
        ("postalCode", "Code postal"),
        ("city",       "Ville"),
        ("state",      "Région"),
        ("country",    "Pays"),
    ]

    FULL = ("website", "street")
    PLACEHOLDERS = {"firstName": "Camille", "lastName": "Martin", "phone": "+33 6 12 34 56 78",
                    "email": "camille@exemple.fr", "website": "https://exemple.fr"}

    def __init__(self):
        super().__init__()
        for key, label in self.FIELDS:
            tip = "Prénom ou nom requis." if key in ("firstName", "lastName") else "Facultatif."
            self._line(key, label, self.PLACEHOLDERS.get(key, ""), tip=tip, half=key not in self.FULL)


class WifiWidget(BaseTypeWidget):
    ENCRYPTIONS = ["WPA", "WEP", "nopass"]

    def __init__(self):
        super().__init__()
        self._line("ssid", "SSID", "Nom du réseau", "Nom exact du réseau WiFi (casse comprise).")
        self.password = self._line("password", "Mot de passe", "8 à 63 caractères (WPA)")
        self.password.setEchoMode(QLineEdit.EchoMode.Password)
        self.password.setProperty("masked", True)  # police système pour les puces (absentes de Figtree)
        self.show_pwd = Switch("Afficher le mot de passe")
        self.show_pwd.toggled.connect(self._toggle_pwd)
        self._add_raw(self.show_pwd)
        self._combo("encryption", "Sécurité", self.ENCRYPTIONS,
                    "WPA couvre WPA2/WPA3 ; « nopass » = réseau ouvert, sans mot de passe.")
        self._fields["encryption"].currentTextChanged.connect(self._sync_enabled)

    def _toggle_pwd(self, on: bool):
        self.password.setEchoMode(QLineEdit.EchoMode.Normal if on else QLineEdit.EchoMode.Password)
        self.password.setProperty("masked", not on)
        self.password.style().unpolish(self.password)
        self.password.style().polish(self.password)

    def _sync_enabled(self, enc):
        self.password.setEnabled(enc != "nopass")

    def set_data(self, data):
        data = {"encryption": "WPA", **data}
        super().set_data(data)
        self._sync_enabled(self._fields["encryption"].currentText())


class GpsWidget(BaseTypeWidget):
    def __init__(self):
        super().__init__()
        self._line("lat", "Latitude", "48.8566", "Entre -90 et 90 (point ou virgule décimale).")
        self._line("lng", "Longitude", "2.3522", "Entre -180 et 180.")


class EventWidget(BaseTypeWidget):
    def __init__(self):
        super().__init__()
        self._line("title", "Titre", "Titre de l'événement")
        self._line("start", "Début", "2025-06-30T18:30",
                   "Format AAAA-MM-JJTHH:MM (ou AAAA-MM-JJ pour une journée entière).")
        self._line("end", "Fin", "2025-06-30T21:00", "Facultatif, même format que le début.")
        self._line("location", "Lieu", "Paris, France")
        self._text("description", "Description", "Description…")
