#!/usr/bin/env python3
"""Lancement réel (fenêtre visible) puis fermeture automatique après quelques secondes :
python tests/live_run.py [secondes] [capture.png]"""
import os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from PyQt6.QtWidgets import QApplication
from PyQt6.QtCore import QTimer, Qt
QApplication.setHighDpiScaleFactorRoundingPolicy(Qt.HighDpiScaleFactorRoundingPolicy.PassThrough)
app = QApplication([])
from ui.main_window import MainWindow
w = MainWindow()
w.show()
secs = float(sys.argv[1]) if len(sys.argv) > 1 else 3
if len(sys.argv) > 2:
    QTimer.singleShot(int(secs * 700), lambda: w.grab().save(sys.argv[2]))
QTimer.singleShot(int(secs * 1000), w.close)
sys.exit(app.exec())
