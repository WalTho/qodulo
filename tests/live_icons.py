"""Brève exécution réelle (écran réel, DPI du système) : grab de la fenêtre puis fermeture."""
import os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
os.environ.setdefault("QR_MAKER_CONFIG", os.path.join(ROOT, "_cfg_shots"))
from PyQt6.QtWidgets import QApplication
from PyQt6.QtCore import Qt, QTimer
app = QApplication([])
app.setHighDpiScaleFactorRoundingPolicy(Qt.HighDpiScaleFactorRoundingPolicy.PassThrough)
from ui.main_window import MainWindow
from ui.widgets import app_icon
app.setWindowIcon(app_icon())
w = MainWindow(); w.resize(1200, 760); w.show()
def shot():
    im = w.grab(); im.save(os.path.join(ROOT, "..", "_shots", "qr7", "live_system_dpi.png"))
    print("system dpr", w.devicePixelRatioF(), "icon sizes", sorted({s.width() for s in w.windowIcon().availableSizes()}))
    w.close(); app.quit()
QTimer.singleShot(1200, shot); QTimer.singleShot(6000, app.quit)
app.exec()
