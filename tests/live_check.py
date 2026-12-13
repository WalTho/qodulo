#!/usr/bin/env python3
"""Lancement RÉEL (fenêtre visible ~4 s, plateforme Windows) : vérifie les puces du mot de passe
avec la police embarquée, le thème initial (préférence système) et enregistre deux captures.
python tests/live_check.py <dossier de sortie>"""
import os, sys, tempfile
os.environ.pop("QT_QPA_PLATFORM", None)
os.environ.setdefault("QR_MAKER_CONFIG", tempfile.mkdtemp(prefix="qrm_live_"))
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from PyQt6.QtWidgets import QApplication, QStyle, QLineEdit
from PyQt6.QtCore import QTimer, Qt
out = sys.argv[1] if len(sys.argv) > 1 else tempfile.gettempdir()
QApplication.setHighDpiScaleFactorRoundingPolicy(Qt.HighDpiScaleFactorRoundingPolicy.PassThrough)
app = QApplication([])
from ui import theme
from ui.main_window import MainWindow
from ui.qr_value_input import TYPE_ORDER
w = MainWindow()
print("platform", app.platformName(), "| style", app.style().objectName(), "| ui font", theme.UI_FONT,
      "| os theme", theme.os_theme(), "| initial theme", theme.T["name"])
print("password char", hex(app.style().styleHint(QStyle.StyleHint.SH_LineEdit_PasswordCharacter)))
w.move(40, 40)
w.show()
w.qr_input.type_combo.setCurrentIndex(TYPE_ORDER.index("wifi"))
tw = w.qr_input._type_widgets["wifi"]
tw._fields["ssid"].setText("Maison")
tw._fields["password"].setText("motdepasse123")
shots = []


def grab(name):
    w.grab().save(os.path.join(out, name))
    print("saved", name)


QTimer.singleShot(1200, lambda: grab("live_wifi_" + theme.T["name"] + ".png"))
QTimer.singleShot(1500, lambda: w._set_dark(not theme.is_dark()))
QTimer.singleShot(2700, lambda: grab("live_wifi_" + theme.T["name"] + ".png"))
QTimer.singleShot(3200, w.close)
sys.exit(app.exec())
