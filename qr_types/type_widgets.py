"""Formulaires de saisie pour chaque type de QR code."""

from PyQt6.QtWidgets import (
    QWidget, QFormLayout, QLineEdit, QTextEdit, QComboBox, QCheckBox,
    QHBoxLayout, QSizePolicy
)
from PyQt6.QtCore import pyqtSignal, Qt


class BaseTypeWidget(QWidget):
    """Base : chaque sous-classe déclare ses champs dans ``self._fields``
    (clé -> widget) ; get/set/clear sont génériques."""
    data_changed = pyqtSignal()

    def __init__(self):
        super().__init__()
        self._fields: dict[str, QWidget] = {}
        self._form = QFormLayout(self)
        self._form.setContentsMargins(0, 0, 0, 0)
        self._form.setHorizontalSpacing(12)
        self._form.setVerticalSpacing(10)
        self._form.setFieldGrowthPolicy(QFormLayout.FieldGrowthPolicy.AllNonFixedFieldsGrow)
        self._form.setLabelAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignTop)

    # -- fabriques ----------------------------------------------------------
    def _add(self, key: str, label: str, widget: QWidget, tip: str = "") -> QWidget:
        if tip:
            widget.setToolTip(tip)
        self._fields[key] = widget
        self._form.addRow(label, widget)
        return widget

    def _line(self, key, label, placeholder="", tip=""):
        w = QLineEdit()
        w.setPlaceholderText(placeholder)
        w.textChanged.connect(self.data_changed)
        return self._add(key, label, w, tip)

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
        w = QComboBox()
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

    def __init__(self):
        super().__init__()
        for key, label in self.FIELDS:
            tip = "Prénom ou nom requis." if key in ("firstName", "lastName") else "Facultatif."
            self._line(key, label, tip=tip)


class WifiWidget(BaseTypeWidget):
    ENCRYPTIONS = ["WPA", "WEP", "nopass"]

    def __init__(self):
        super().__init__()
        self._line("ssid", "SSID", "Nom du réseau", "Nom exact du réseau WiFi (casse comprise).")
        self.password = self._line("password", "Mot de passe", "8 à 63 caractères (WPA)")
        self.password.setEchoMode(QLineEdit.EchoMode.Password)
        self.show_pwd = QCheckBox("Afficher le mot de passe")
        self.show_pwd.toggled.connect(
            lambda on: self.password.setEchoMode(
                QLineEdit.EchoMode.Normal if on else QLineEdit.EchoMode.Password))
        self._form.addRow("", self.show_pwd)
        self._combo("encryption", "Sécurité", self.ENCRYPTIONS,
                    "WPA couvre WPA2/WPA3 ; « nopass » = réseau ouvert, sans mot de passe.")
        self._fields["encryption"].currentTextChanged.connect(self._sync_enabled)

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
