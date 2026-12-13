"""Aperçu du QR code, copie dans le presse-papiers et export PNG."""

import os
from datetime import datetime

from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QPushButton, QLabel,
    QFileDialog, QMessageBox, QSizePolicy, QApplication
)
from PyQt6.QtCore import Qt, QTimer, QStandardPaths, pyqtSignal
from PyQt6.QtGui import QPixmap, QImage

from PIL import Image

from utils.qr_render import render_qr, QrRenderError, QrResult

EMPTY_TEXT = "Saisissez un contenu\npour générer le QR code"
INVALID_TEXT = "Contenu incomplet ou invalide\n(voir le message à gauche)"


def pil_to_qimage(img: Image.Image) -> QImage:
    rgba = img.convert("RGBA")
    data = rgba.tobytes("raw", "RGBA")
    qimg = QImage(data, rgba.width, rgba.height, rgba.width * 4, QImage.Format.Format_RGBA8888)
    return qimg.copy()  # détache le QImage du buffer Python


def _checkerboard(size: int, cell: int = 12) -> Image.Image:
    img = Image.new("RGB", (size, size), (236, 238, 242))
    px = img.load()
    for y in range(size):
        for x in range(size):
            if ((x // cell) + (y // cell)) % 2:
                px[x, y] = (214, 217, 224)
    return img


class QrPreview(QWidget):
    message = pyqtSignal(str)  # message pour la barre d'état

    def __init__(self, parent=None):
        super().__init__(parent)
        self._options: dict = {}
        self._result: QrResult | None = None
        self._pixmap: QPixmap | None = None
        self._empty_text = EMPTY_TEXT
        self._folder_path = ""
        self._timer = QTimer(self)
        self._timer.setSingleShot(True)
        self._timer.setInterval(120)  # anti-rebond : pas de rendu à chaque frappe
        self._timer.timeout.connect(self._render)
        self._setup_ui()

    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(10)

        title = QLabel("APERÇU")
        title.setObjectName("sectionTitle")
        layout.addWidget(title)

        self.qr_label = QLabel(EMPTY_TEXT)
        self.qr_label.setObjectName("previewCard")
        self.qr_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.qr_label.setMinimumSize(240, 240)
        self.qr_label.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self.qr_label.setAccessibleName("Aperçu du QR code")
        layout.addWidget(self.qr_label, 1)

        self.info_label = QLabel("")
        self.info_label.setObjectName("infoText")
        self.info_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(self.info_label)

        self.warn_label = QLabel("")
        self.warn_label.setObjectName("warnText")
        self.warn_label.setWordWrap(True)
        self.warn_label.setAlignment(Qt.AlignmentFlag.AlignTop | Qt.AlignmentFlag.AlignHCenter)
        self.warn_label.setMinimumHeight(52)
        layout.addWidget(self.warn_label)

        row = QHBoxLayout()
        row.setSpacing(8)
        self.save_btn = QPushButton("Enregistrer PNG")
        self.save_btn.setObjectName("primaryBtn")
        self.save_btn.setToolTip("Enregistrer l'image (Ctrl+S). Si un dossier est choisi à gauche, "
                                 "l'export s'y fait directement ; sinon un dialogue s'ouvre.\n"
                                 "Ctrl+Maj+S : toujours choisir l'emplacement.")
        self.save_btn.clicked.connect(self.save_png)
        self.copy_btn = QPushButton("Copier l'image")
        self.copy_btn.setObjectName("secondaryBtn")
        self.copy_btn.setToolTip("Copier l'image dans le presse-papiers (Ctrl+C)")
        self.copy_btn.clicked.connect(self.copy_image)
        row.addWidget(self.save_btn, 1)
        row.addWidget(self.copy_btn, 1)
        layout.addLayout(row)
        self._set_actions_enabled(False)

    # ── API ──────────────────────────────────────────────────────────────────

    def set_folder(self, path: str):
        self._folder_path = path

    def set_empty_message(self, text: str):
        self._empty_text = text

    def update_options(self, options: dict):
        self._options = options
        self._timer.start()

    def render_now(self):
        self._timer.stop()
        self._render()

    @property
    def result(self) -> QrResult | None:
        return self._result

    # ── rendu ────────────────────────────────────────────────────────────────

    def _set_actions_enabled(self, on: bool):
        self.save_btn.setEnabled(on)
        self.copy_btn.setEnabled(on)

    def _show_empty(self, text: str, error: bool = False):
        self._result = None
        self._pixmap = None
        self.qr_label.setPixmap(QPixmap())
        self.qr_label.setText(text)
        self.info_label.setText("")
        self.warn_label.setObjectName("errorText" if error else "warnText")
        self.warn_label.style().unpolish(self.warn_label)
        self.warn_label.style().polish(self.warn_label)
        self.warn_label.setText("")
        self._set_actions_enabled(False)

    def _render(self):
        if not self._options.get("value"):
            self._show_empty(self._empty_text)
            return
        try:
            result = render_qr(self._options)
        except QrRenderError as exc:
            self._show_empty(INVALID_TEXT)
            self.warn_label.setObjectName("errorText")
            self.warn_label.style().unpolish(self.warn_label)
            self.warn_label.style().polish(self.warn_label)
            self.warn_label.setText(str(exc))
            return
        except Exception as exc:  # filet de sécurité : jamais de crash à l'écran
            self._show_empty(INVALID_TEXT)
            self.warn_label.setText(f"Erreur inattendue : {exc}")
            return

        self._result = result
        shown = result.image
        if result.transparent:  # damier derrière un fond transparent
            board = _checkerboard(result.image.width).convert("RGBA")
            board.alpha_composite(result.image)
            shown = board
        self._pixmap = QPixmap.fromImage(pil_to_qimage(shown))
        self.qr_label.setText("")
        self._apply_pixmap()
        w, h = result.image.size
        self.info_label.setText(f"{w} × {h} px  ·  {result.modules} modules  ·  correction {result.ec_used}")
        self.warn_label.setObjectName("warnText")
        self.warn_label.style().unpolish(self.warn_label)
        self.warn_label.style().polish(self.warn_label)
        self.warn_label.setText("\n".join("⚠ " + w for w in result.warnings))
        self._set_actions_enabled(True)

    def _apply_pixmap(self):
        if self._pixmap is None:
            return
        dpr = self.devicePixelRatioF()
        avail = max(160, min(self.qr_label.width(), self.qr_label.height()) - 40)
        target = int(avail * dpr)
        mode = (Qt.TransformationMode.SmoothTransformation if target < self._pixmap.width()
                else Qt.TransformationMode.FastTransformation)
        px = self._pixmap.scaled(target, target, Qt.AspectRatioMode.KeepAspectRatio, mode)
        px.setDevicePixelRatio(dpr)
        self.qr_label.setPixmap(px)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self._apply_pixmap()  # simple remise à l'échelle, pas de nouveau rendu

    # ── actions ──────────────────────────────────────────────────────────────

    def copy_image(self):
        if self._result is None:
            self.message.emit("Rien à copier : le QR code est vide ou invalide.")
            return
        QApplication.clipboard().setImage(pil_to_qimage(self._result.image))
        self.message.emit("Image copiée dans le presse-papiers.")

    def _default_name(self) -> str:
        return f"qr_{datetime.now().strftime('%Y%m%d_%H%M%S')}.png"

    def save_png(self, ask: bool = False):
        if self._result is None:
            self.message.emit("Rien à enregistrer : le QR code est vide ou invalide.")
            return
        if isinstance(ask, bool) and ask is False and self._folder_path:
            save_path = os.path.join(self._folder_path, self._default_name())
            base, ext = os.path.splitext(save_path)
            n = 1
            while os.path.exists(save_path):  # ne jamais écraser un fichier
                save_path = f"{base}_{n}{ext}"
                n += 1
        else:
            start = self._folder_path or QStandardPaths.writableLocation(
                QStandardPaths.StandardLocation.PicturesLocation) or os.path.expanduser("~")
            save_path, _ = QFileDialog.getSaveFileName(
                self, "Enregistrer le QR code",
                os.path.join(start, self._default_name()), "Images PNG (*.png)")
            if not save_path:
                return
            if not save_path.lower().endswith(".png"):
                save_path += ".png"

        try:
            self._result.image.save(save_path, "PNG")
        except OSError as exc:
            QMessageBox.critical(self, "Enregistrement impossible",
                                 f"Le fichier n'a pas pu être écrit :\n{save_path}\n\n{exc}")
            return
        self.message.emit("Enregistré : " + save_path)
