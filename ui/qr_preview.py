"""Scène d'aperçu : le QR code en vedette, copie dans le presse-papiers et export PNG / SVG."""

import math
import os
import random
from datetime import datetime

from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QFileDialog, QMessageBox, QSizePolicy, QApplication, QLabel
)
from PyQt6.QtCore import Qt, QTimer, QStandardPaths, pyqtSignal, QRectF, QPointF, QVariantAnimation, QEasingCurve
from PyQt6.QtGui import (
    QPixmap, QImage, QPainter, QColor, QPen, QPainterPath, QRadialGradient, QLinearGradient, QFontMetricsF
)

from PIL import Image

from utils.qr_render import render_qr, render_svg, QrRenderError, QrResult
from ui import theme, dialogs
from ui.theme import T, draw_icon, with_alpha
from ui.widgets import IconButton, Notice, Segmented, ui_font, disp_font

FORMATS = ("png", "svg")
FILTERS = {"png": "Images PNG (*.png)", "svg": "Vectoriel SVG (*.svg)"}

# Premier paragraphe = titre, le reste = explication (affichés dans l'état vide).
EMPTY_TEXT = "Votre code apparaîtra ici\nÉcrivez ou collez un contenu à gauche : il se dessine en direct."
INVALID_TEXT = "Il manque encore un détail\nLe message à gauche vous dit lequel."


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


def _ghost_modules(n=25):
    """Motif fixe (toujours le même) de faux modules pour l'état vide."""
    rnd = random.Random(7)
    grid = [[rnd.random() < .46 for _ in range(n)] for _ in range(n)]
    for (ox, oy) in ((0, 0), (n - 7, 0), (0, n - 7)):  # emplacements des repères
        for y in range(-1, 8):
            for x in range(-1, 8):
                if 0 <= ox + x < n and 0 <= oy + y < n:
                    grid[oy + y][ox + x] = False
    return grid


class QrCanvas(QWidget):
    """Dessine le QR code (ombre, coins arrondis, fondu enchaîné) ou l'état vide."""
    PAD = 26
    resized = pyqtSignal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self._px: QPixmap | None = None
        self._old: QPixmap | None = None
        self._t = 1.0
        self._radius = 14
        self._title, self._sub, self._error = "", "", False
        self._ghost = _ghost_modules()
        self._phase = 0.0
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self.setMinimumSize(220, 220)
        self.setAccessibleName("Aperçu du QR code")
        self._anim = QVariantAnimation(self)
        self._anim.setDuration(240)
        self._anim.setStartValue(0.0)
        self._anim.setEndValue(1.0)
        self._anim.setEasingCurve(QEasingCurve.Type.OutCubic)
        self._anim.valueChanged.connect(self._on_anim)
        self._breath = QTimer(self)
        self._breath.setInterval(60)
        self._breath.timeout.connect(self._tick)

    def resizeEvent(self, e):
        super().resizeEvent(e)
        self.resized.emit()

    # -- état -----------------------------------------------------------------
    def has_image(self) -> bool:
        return self._px is not None

    def avail(self) -> int:
        return max(160, min(self.width(), self.height()) - 2 * self.PAD)

    def set_pixmap(self, px: QPixmap, radius: int, animate: bool):
        self._breath.stop()
        self._old = self._px
        self._px, self._radius = px, radius
        if animate:
            self._anim.stop()
            self._t = 0.0
            self._anim.start()
        else:
            self._anim.stop()
            self._t = 1.0
            self._old = None
        self.update()

    def set_empty(self, text: str, error: bool):
        parts = text.split("\n", 1)
        self._title, self._sub = parts[0], (parts[1] if len(parts) > 1 else "")
        self._error = error
        if self._px is not None:  # la dernière image s'efface en douceur
            self._old, self._px = self._px, None
            self._t = 0.0
            self._anim.stop()
            self._anim.start()
        if not self._breath.isActive() and self._px is None:
            self._breath.start()
        self.update()

    def _on_anim(self, v):
        self._t = float(v)
        if self._t >= 1.0:
            self._old = None
        self.update()

    def _tick(self):
        if not self.isVisible():
            return
        self._phase += .06
        self.update()

    # -- dessin ---------------------------------------------------------------
    def _square(self) -> QRectF:
        s = self.avail()
        return QRectF((self.width() - s) / 2, (self.height() - s) / 2, s, s)

    def _draw_shadow(self, p, r: QRectF, alpha: float):
        p.setPen(Qt.PenStyle.NoPen)
        for i in range(14):
            k = i / 13
            p.setBrush(QColor(*T["shadow"], int(alpha * 9 * (1 - k) ** 1.6)))
            g = 3 + 20 * k
            p.drawRoundedRect(r.adjusted(-g, -g + 14, g, g + 14), 22 + g * .6, 22 + g * .6)

    def _draw_px(self, p, px: QPixmap, r: QRectF, opacity: float, scale: float):
        if px is None or opacity <= 0:
            return
        sz = px.deviceIndependentSize()
        w, h = sz.width() * scale, sz.height() * scale
        box = QRectF(r.center().x() - w / 2, r.center().y() - h / 2, w, h)
        p.save()
        p.setOpacity(opacity)
        self._draw_shadow(p, box, 1.0)
        path = QPainterPath()
        path.addRoundedRect(box, self._radius, self._radius)
        p.setClipPath(path)
        p.drawPixmap(box, px, QRectF(QPointF(0, 0), QPointF(px.width(), px.height())))
        p.restore()

    def paintEvent(self, e):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform, False)
        sq = self._square()
        t = self._t
        if self._old is not None and t < 1.0:
            self._draw_px(p, self._old, sq, 1.0 - t, 1.0)
        if self._px is not None:
            appear = 0.965 + 0.035 * t if self._old is None else 1.0
            self._draw_px(p, self._px, sq, t if self._old is None else min(1.0, t * 1.4), appear)
        else:
            self._paint_empty(p, sq, 1.0 if self._old is None else t)

    def _paint_empty(self, p: QPainter, sq: QRectF, fade: float):
        p.save()
        p.setOpacity(fade)
        side = min(sq.width(), 330.0)
        r = QRectF(sq.center().x() - side / 2, sq.center().y() - side / 2, side, side)
        # carte fantôme en pointillés
        pen = QPen(with_alpha("#FFFFFF", .30), 1.6, Qt.PenStyle.CustomDashLine)
        pen.setDashPattern([4, 3.5])
        p.setPen(pen)
        p.setBrush(with_alpha("#FFFFFF", .05))
        p.drawRoundedRect(r, 22, 22)
        n = len(self._ghost)
        inner = r.adjusted(22, 22, -22, -22)
        cell = inner.width() / n
        p.setPen(Qt.PenStyle.NoPen)
        for y in range(n):
            for x in range(n):
                if self._ghost[y][x]:
                    wave = .5 + .5 * math.sin(self._phase + (x + y) * .35)
                    p.setBrush(with_alpha("#FFFFFF", .07 + .10 * wave))
                    p.drawRoundedRect(QRectF(inner.left() + x * cell + cell * .12, inner.top() + y * cell + cell * .12,
                                             cell * .76, cell * .76), cell * .22, cell * .22)
        for (ox, oy) in ((0, 0), (n - 7, 0), (0, n - 7)):
            fr = QRectF(inner.left() + ox * cell, inner.top() + oy * cell, 7 * cell, 7 * cell)
            p.setBrush(Qt.BrushStyle.NoBrush)
            p.setPen(QPen(with_alpha("#FFFFFF", .34), cell * 1.0))
            p.drawRoundedRect(fr.adjusted(cell * .5, cell * .5, -cell * .5, -cell * .5), cell * 1.0, cell * 1.0)
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(with_alpha("#FFFFFF", .34))
            p.drawRoundedRect(fr.adjusted(cell * 2, cell * 2, -cell * 2, -cell * 2), cell * .6, cell * .6)
        # message au centre
        panel_w = min(side - 28, 310.0)
        title_font, sub_font = disp_font(19, 650), ui_font(13, 500)
        title_rect = QRectF(0, 0, panel_w - 40, 200)
        flags = int(Qt.AlignmentFlag.AlignHCenter) | int(Qt.TextFlag.TextWordWrap)
        tb = QFontMetricsF(title_font).boundingRect(title_rect, flags, self._title)
        sb = QFontMetricsF(sub_font).boundingRect(title_rect, flags, self._sub)
        icon_h = 34
        ph = 20 + icon_h + 10 + tb.height() + 6 + sb.height() + 20
        panel = QRectF(r.center().x() - panel_w / 2, r.center().y() - ph / 2, panel_w, ph)
        p.setPen(QPen(with_alpha("#FFFFFF", .16), 1))
        p.setBrush(QColor(T["stage"]))
        p.drawRoundedRect(panel, 20, 20)
        ic = "alert" if self._error else "sliders"
        col = T["stage_warn_text"] if self._error else T["sun"]
        # icône dans une pastille
        bubble = QRectF(panel.center().x() - icon_h / 2, panel.top() + 20, icon_h, icon_h)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(with_alpha(col, .18))
        p.drawEllipse(bubble)
        draw_icon(p, "alert" if self._error else "url", col,
                  QRectF(bubble.center().x() - 10, bubble.center().y() - 10, 20, 20), 1.9)
        y = panel.top() + 20 + icon_h + 10
        p.setPen(QColor(T["stage_text"]))
        p.setFont(title_font)
        p.drawText(QRectF(panel.left() + 20, y, panel_w - 40, tb.height() + 2),
                   int(Qt.AlignmentFlag.AlignHCenter) | int(Qt.TextFlag.TextWordWrap), self._title)
        p.setPen(QColor(T["stage_muted"]))
        p.setFont(sub_font)
        p.drawText(QRectF(panel.left() + 20, y + tb.height() + 6, panel_w - 40, sb.height() + 2),
                   int(Qt.AlignmentFlag.AlignHCenter) | int(Qt.TextFlag.TextWordWrap), self._sub)
        p.restore()


class QrPreview(QWidget):
    message = pyqtSignal(str)  # message pour les notifications
    format_changed = pyqtSignal(str)  # "png" ou "svg"
    customize_requested = pyqtSignal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("stage")
        self._options: dict = {}
        self._result: QrResult | None = None
        self._pixmap: QPixmap | None = None
        self._empty_text = EMPTY_TEXT
        self._folder_path = ""
        self._format = "png"
        self._first_paint = True
        self._timer = QTimer(self)
        self._timer.setSingleShot(True)
        self._timer.setInterval(120)  # anti-rebond : pas de rendu à chaque frappe
        self._timer.timeout.connect(self._render)
        self._setup_ui()
        theme.hub.changed.connect(self.update)

    def _setup_ui(self):
        layout = QVBoxLayout(self)
        self._layout = layout
        layout.setContentsMargins(26, 18, 26, 24)
        layout.setSpacing(12)

        top = QHBoxLayout()
        top.setSpacing(10)
        title = QLabel("Aperçu")
        title.setObjectName("stageTitle")
        title.setStyleSheet(f"color: {T['stage_text']}; font-family: '{theme.DISPLAY_FONT}'; font-size: 17px; font-weight: 600;")
        self._title_lbl = title
        top.addWidget(title)
        top.addStretch()
        self.customize_btn = IconButton("sliders", "Personnaliser", role="stage_text", bg="stage")
        self.customize_btn.setObjectName("stageGhost")
        self.customize_btn.setToolTip("Ouvrir ou fermer le panneau de personnalisation (Ctrl+P)")
        self.customize_btn.clicked.connect(self.customize_requested)
        top.addWidget(self.customize_btn)
        self.format_toggle = Segmented([("png", "PNG"), ("svg", "SVG")])
        self.format_toggle.setToolTip("Format de l'enregistrement : PNG (image) ou SVG (vectoriel, sans perte de netteté)")
        self.format_toggle.changed.connect(self.set_format)
        top.addWidget(self.format_toggle)
        layout.addLayout(top)

        self.canvas = QrCanvas()
        self.qr_label = self.canvas  # alias historique
        self.canvas.resized.connect(self._apply_pixmap)
        layout.addWidget(self.canvas, 1)

        self.info_label = QLabel("")
        self.info_label.setObjectName("stageInfo")
        self.info_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(self.info_label)

        self.warn_label = Notice(stage=True)
        self.warn_label.set_kind("warn")
        layout.addWidget(self.warn_label)

        row = QHBoxLayout()
        row.setSpacing(10)
        self.save_btn = IconButton("save", "Enregistrer PNG", role="sun_text", bg="stage", size=20)
        self.save_btn.setObjectName("primaryBtn")
        self.save_btn.clicked.connect(self.save_file)
        self._update_save_texts()
        self.copy_btn = IconButton("copy", "Copier l'image", role="stage_text", bg="stage", size=20)
        self.copy_btn.setObjectName("stageBtn")
        self.copy_btn.setToolTip("Copier l'image dans le presse-papiers.\n"
                                 "Ctrl+C copie l'image ; si le curseur est dans un champ texte avec une "
                                 "sélection, Ctrl+C copie le texte : utilisez alors Ctrl+Maj+C pour l'image.")
        self.copy_btn.clicked.connect(self.copy_image)
        row.addWidget(self.save_btn, 5)
        row.addWidget(self.copy_btn, 4)
        layout.addLayout(row)
        self._set_actions_enabled(False)
        self.canvas.set_empty(self._empty_text, False)

    def set_compact(self, on: bool):
        self._layout.setContentsMargins(*((22, 10, 22, 14) if on else (26, 18, 26, 24)))
        self._layout.setSpacing(8 if on else 12)

    # ── fond de scène ────────────────────────────────────────────────────────

    def paintEvent(self, e):
        p = QPainter(self)
        p.fillRect(self.rect(), QColor(T["stage"]))
        # lumière douce derrière le code : il reste le point le plus clair de l'écran
        c = self.canvas.geometry().center()
        g = QRadialGradient(QPointF(c), max(self.width(), self.height()) * .62)
        g.setColorAt(0.0, QColor(T["stage_hi"]))
        g.setColorAt(1.0, QColor(T["stage"]))
        p.fillRect(self.rect(), g)
        g2 = QLinearGradient(0, self.height() * .7, 0, self.height())
        g2.setColorAt(0, with_alpha(T["stage_lo"], 0))
        g2.setColorAt(1, with_alpha(T["stage_lo"], .45))
        p.fillRect(self.rect(), g2)

    def changeEvent(self, e):
        super().changeEvent(e)

    # ── API ──────────────────────────────────────────────────────────────────

    @property
    def export_format(self) -> str:
        return self._format

    def set_format(self, fmt: str):
        fmt = fmt if fmt in FORMATS else "png"
        if fmt == self._format:
            self.format_toggle.set_current(fmt)
            return
        self._format = fmt
        self.format_toggle.set_current(fmt)
        self._update_save_texts()
        self.format_changed.emit(fmt)

    def _update_save_texts(self):
        self.save_btn.setText(f"Enregistrer {self._format.upper()}")
        self.save_btn.setToolTip(
            f"Enregistrer en {self._format.upper()} (Ctrl+S). Si un dossier de travail est choisi, "
            "l'export s'y fait directement ; sinon un dialogue s'ouvre.\n"
            "Ctrl+Maj+S : toujours choisir l'emplacement et le format (PNG ou SVG vectoriel).")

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

    def _set_warn(self, text: str, kind: str):
        self.warn_label.set_kind(kind)
        self.warn_label.setText(text)

    def _show_empty(self, text: str, error: bool = False):
        self._result = None
        self._pixmap = None
        self.canvas.set_empty(text, error)
        self.info_label.setText("")
        self._set_warn("", "warn")
        self._set_actions_enabled(False)

    def _render(self):
        if not self._options.get("value"):
            self._show_empty(self._empty_text, self._empty_text == INVALID_TEXT)
            return
        try:
            result = render_qr(self._options)
        except QrRenderError as exc:
            self._show_empty(INVALID_TEXT, True)
            self._set_warn(str(exc), "error")
            return
        except Exception as exc:  # filet de sécurité : jamais de crash à l'écran
            self._show_empty(INVALID_TEXT, True)
            self._set_warn(f"Erreur inattendue : {exc}", "error")
            return

        self._result = result
        shown = result.image
        if result.transparent:  # damier derrière un fond transparent
            board = _checkerboard(result.image.width).convert("RGBA")
            board.alpha_composite(result.image)
            shown = board
        self._pixmap = QPixmap.fromImage(pil_to_qimage(shown))
        self._apply_pixmap(animate=True)
        w, h = result.image.size
        self.info_label.setText(f"{w} × {h} px  ·  {result.modules} modules  ·  correction {result.ec_used}")
        self._set_warn("\n".join(result.warnings), "warn")
        self._set_actions_enabled(True)

    def _apply_pixmap(self, animate: bool = False):
        if self._pixmap is None:
            return
        dpr = self.devicePixelRatioF()
        target = int(self.canvas.avail() * dpr)
        mode = (Qt.TransformationMode.SmoothTransformation if target < self._pixmap.width()
                else Qt.TransformationMode.FastTransformation)
        px = self._pixmap.scaled(target, target, Qt.AspectRatioMode.KeepAspectRatio, mode)
        px.setDevicePixelRatio(dpr)
        margin = self._options.get("marginSize", 4)
        self.canvas.set_pixmap(px, 14 if margin and margin >= 2 else 0, animate)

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

    def _default_name(self, fmt: str = "") -> str:
        return f"qr_{datetime.now().strftime('%Y%m%d_%H%M%S')}.{fmt or self._format}"

    def save_file(self, ask: bool = False):
        """Enregistre dans le format courant ; `ask=True` force le dialogue (choix du format)."""
        if self._result is None:
            self.message.emit("Rien à enregistrer : le QR code est vide ou invalide.")
            return
        fmt = self._format
        if isinstance(ask, bool) and ask is False and self._folder_path:
            save_path = os.path.join(self._folder_path, self._default_name(fmt))
            base, ext = os.path.splitext(save_path)
            n = 1
            while os.path.exists(save_path):  # ne jamais écraser un fichier
                save_path = f"{base}_{n}{ext}"
                n += 1
        else:
            start = self._folder_path or QStandardPaths.writableLocation(
                QStandardPaths.StandardLocation.PicturesLocation) or os.path.expanduser("~")
            save_path, fmt = dialogs.save_file(
                self, start, self._default_name(fmt), FILTERS, fmt, self._folder_path)
            if not save_path:
                return
            self.set_format(fmt)  # le format choisi devient celui de Ctrl+S

        try:
            if fmt == "svg":
                svg = render_svg(self._result.options)
                with open(save_path, "w", encoding="utf-8", newline="\n") as fh:
                    fh.write(svg)
            else:
                self._result.image.save(save_path, "PNG")
        except (OSError, QrRenderError) as exc:
            QMessageBox.critical(self, "Enregistrement impossible",
                                 f"Le fichier n'a pas pu être écrit :\n{save_path}\n\n{exc}")
            return
        self.message.emit("Enregistré : " + save_path)

    save_png = save_file  # compatibilité
