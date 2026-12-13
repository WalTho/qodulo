#!/usr/bin/env python3
"""QR Maker : application PyQt6 de génération de QR codes."""

import os
import sys
import traceback

# Permet de lancer `python main.py` depuis n'importe quel dossier.
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from PyQt6.QtWidgets import QApplication, QMessageBox
from PyQt6.QtCore import Qt

from ui.main_window import MainWindow, APP_VERSION
from ui.theme import resource_path
from ui.widgets import app_icon


def _excepthook(exc_type, exc, tb):
    """Dernier filet : afficher l'erreur au lieu de fermer l'application en silence."""
    traceback.print_exception(exc_type, exc, tb)
    if QApplication.instance():
        QMessageBox.critical(None, "Erreur inattendue",
                             f"Une erreur est survenue :\n{exc}\n\nL'application reste ouverte.")


def main():
    # Échelle fractionnaire fidèle (125 %, 150 %…) : textes et dessins restent nets.
    QApplication.setHighDpiScaleFactorRoundingPolicy(Qt.HighDpiScaleFactorRoundingPolicy.PassThrough)
    if sys.platform == "win32":  # icône de la barre des tâches propre à l'app
        try:
            import ctypes
            ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("QRMaker.App")
        except Exception:
            pass
    app = QApplication(sys.argv)
    app.setApplicationName("QR Maker")
    app.setApplicationVersion(APP_VERSION)
    app.setWindowIcon(app_icon())
    sys.excepthook = _excepthook
    window = MainWindow()
    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
