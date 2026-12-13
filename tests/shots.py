#!/usr/bin/env python3
"""Captures hors écran (grab) de l'interface : python tests/shots.py <dossier de sortie>"""
import os, sys, tempfile
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from PyQt6.QtWidgets import QApplication
from PyQt6.QtCore import QCoreApplication, Qt, QSize

out = sys.argv[1] if len(sys.argv) > 1 else os.path.join(tempfile.gettempdir(), "qr_shots")
os.makedirs(out, exist_ok=True)
QApplication.setHighDpiScaleFactorRoundingPolicy(Qt.HighDpiScaleFactorRoundingPolicy.PassThrough)
app = QApplication([])
from ui import theme
from ui.main_window import MainWindow

def settle(w, ms=450):
    from PyQt6.QtTest import QTest
    QTest.qWait(ms)

def shot(w, name, size=None):
    if size:
        w.resize(*size)
    settle(w)
    w.grab().save(os.path.join(out, name + ".png"))
    print("saved", name)

def fill(w, kind, data):
    from ui.qr_value_input import TYPE_ORDER
    w.qr_input.type_combo.setCurrentIndex(TYPE_ORDER.index(kind))
    tw = w.qr_input._type_widgets[kind]
    from PyQt6.QtWidgets import QTextEdit, QComboBox
    for k, v in data.items():
        f = tw._fields[k]
        if isinstance(f, QTextEdit): f.setPlainText(v)
        elif isinstance(f, QComboBox): f.setCurrentText(v)
        else: f.setText(v)

w = MainWindow()
w.show()
shot(w, "01_default_1320x800", (1320, 800))
shot(w, "02_medium_1100x700", (1100, 700))
shot(w, "03_narrow_900x620", (900, 620))
w.qr_preview.customize_btn.click(); settle(w)
shot(w, "04_narrow_drawer_900x620")
w.qr_preview.customize_btn.click(); settle(w)
w.resize(1320, 800)
# types
cases = {
 "tel": {"phone": "+33 6 12 34 56 78"},
 "sms": {"number": "0612345678", "message": "Salut, on se retrouve à 19h ?"},
 "email": {"addr": "camille@exemple.fr", "subject": "Bonjour", "body": "Un petit message."},
 "vcard": {"firstName": "Camille", "lastName": "Martin", "company": "Atelier Lune", "phone": "+33612345678", "email": "camille@exemple.fr", "city": "Lyon"},
 "wifi": {"ssid": "Maison", "password": "motdepasse123", "encryption": "WPA"},
 "gps": {"lat": "48.8566", "lng": "2.3522"},
 "event": {"title": "Anniversaire", "start": "2030-06-30T18:30", "end": "2030-06-30T21:00", "location": "Paris"},
}
for k, d in cases.items():
    fill(w, k, d); w.qr_preview.render_now()
    shot(w, f"10_type_{k}", (1320, 800))
# erreurs / avertissements
fill(w, "email", {"addr": "pas-un-mail", "subject": "", "body": ""}); shot(w, "20_error_email")
fill(w, "url", {"text": ""}); shot(w, "21_empty")
fill(w, "url", {"text": "https://example.com/" + "un-tres-long-chemin-" * 40}); shot(w, "22_long_text")
fill(w, "url", {"text": "https://example.com"})
w.customizer.margin_row.set_value(1); w.customizer.fg_color.set_color("#9fb0c0"); w.customizer.bg_color.set_color("#ffffff"); w.customizer._emit(); shot(w, "23_warnings")
w.customizer.reset()
# logo
from PIL import Image, ImageDraw
logo = os.path.join(out, "_logo.png")
im = Image.new("RGBA", (200, 200), (0, 0, 0, 0)); d = ImageDraw.Draw(im); d.ellipse((8, 8, 192, 192), fill=(255, 106, 61, 255)); d.polygon([(100, 40), (150, 140), (50, 140)], fill=(255, 255, 255, 255)); im.save(logo)
w.customizer.set_logo(logo); w.customizer.module_style.set_key("rounded"); shot(w, "30_logo_rounded")
w.customizer.fg_color.set_color("#1b5e3b"); w.customizer.bg_color.set_color("#fff4c2"); w.customizer._emit(); shot(w, "31_colors")
w.customizer.reset()
# toast
w._status("Enregistré : C:\\Users\\nom\\Pictures\\qr_20261213_141500.png"); w.toast.raise_(); shot(w, "40_toast_saved")
# dark
theme.set_theme("dark"); shot(w, "50_dark_1320x800")
fill(w, "wifi", cases["wifi"]); shot(w, "51_dark_wifi")
shot(w, "52_dark_narrow_900x620", (900, 620))
theme.set_theme("light")
w.close()
