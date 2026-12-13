"""Panneau de personnalisation du QR code."""

import os
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QSlider, QSpinBox,
    QDoubleSpinBox, QFileDialog, QScrollArea, QFrame, QPushButton
)
from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtGui import QPixmap

from utils.qr_render import MAX_LOGO_PCT
from ui import dialogs
from ui.widgets import SoftCombo, SwatchPicker, DropZone, Switch, IconButton, ShapePicker

# (clé, libellé court de la tuile, description de l'info-bulle)
MODULE_STYLES = [
    ("square",        "Carré",      "Points carrés : la forme la plus fiable au scan."),
    ("rounded",       "Arrondi",    "Points aux coins arrondis."),
    ("circle",        "Rond",       "Points ronds, un peu plus aérés."),
    ("gapped-square", "Espacé",     "Carrés séparés par un petit espace."),
    ("horizontal",    "Horizontal",   "Barres horizontales. Moins fiable : gardez une marge d'au moins 4 modules."),
    ("vertical",      "Vertical",   "Barres verticales. Moins fiable : gardez une marge d'au moins 4 modules."),
]
ERROR_LEVELS = [
    ("L", "L — 7 % (compact)"),
    ("M", "M — 15 % (défaut)"),
    ("Q", "Q — 25 %"),
    ("H", "H — 30 % (robuste)"),
]
IMAGE_FILTER = "Images (*.png *.jpg *.jpeg *.webp *.bmp *.gif)"
IMAGE_EXTS = (".png", ".jpg", ".jpeg", ".webp", ".bmp", ".gif")

DEFAULTS = {"size": 300, "margin": 4, "ec": "M", "fg": "#000000", "bg": "#FFFFFF",
            "style": "square", "logo_pct": 20, "logo_opacity": 1.0}

FG_PRESETS = [("#000000", "Noir"), ("#2B1836", "Prune"), ("#0B3C5D", "Bleu nuit"),
              ("#1B5E3B", "Vert forêt"), ("#8C1D40", "Baie"), ("#B34700", "Rouille")]
BG_PRESETS = [("#FFFFFF", "Blanc"), ("#FFF4C2", "Beurre"), ("#FDE2E4", "Rose poudré"),
              ("#E3F2EA", "Menthe"), ("#E5EEFF", "Ciel"), ("#F1EDE6", "Lin")]


class SliderSpinRow(QWidget):
    value_changed = pyqtSignal(object)

    def __init__(self, label: str, min_v, max_v, step=1, decimals=0, suffix="", tip="", parent=None):
        super().__init__(parent)
        self._step = step
        self._decimals = decimals
        self._updating = False
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(2)
        top = QHBoxLayout()
        top.setContentsMargins(0, 0, 0, 0)

        lbl = QLabel(label)
        lbl.setObjectName("sliderLabel")
        top.addWidget(lbl)
        top.addStretch()

        if decimals > 0:
            self.spin = QDoubleSpinBox()
            self.spin.setDecimals(decimals)
            self.spin.setSingleStep(step)
        else:
            self.spin = QSpinBox()
            self.spin.setSingleStep(int(step))
        self.spin.setObjectName("valuePill")
        self.spin.setRange(min_v, max_v)
        self.spin.setSuffix(suffix)
        self.spin.setButtonSymbols(QSpinBox.ButtonSymbols.NoButtons)
        self.spin.setAlignment(Qt.AlignmentFlag.AlignRight)
        self.spin.setFixedWidth(80)
        self.spin.setAccessibleName(label)
        top.addWidget(self.spin)
        layout.addLayout(top)

        self.slider = QSlider(Qt.Orientation.Horizontal)
        self.slider.setMinimum(round(min_v / step))
        self.slider.setMaximum(round(max_v / step))
        self.slider.setAccessibleName(label)
        self.slider.setCursor(Qt.CursorShape.PointingHandCursor)
        layout.addWidget(self.slider)
        lbl.setBuddy(self.slider)

        for w in (lbl, self.slider, self.spin):
            w.setToolTip(tip)
        self.slider.valueChanged.connect(self._slider_to_spin)
        self.spin.valueChanged.connect(self._spin_to_slider)

    def _slider_to_spin(self, v):
        if self._updating:
            return
        self._updating = True
        real = round(v * self._step, 6) if self._decimals else int(v * self._step)
        self.spin.setValue(real)
        self._updating = False
        self.value_changed.emit(real)

    def _spin_to_slider(self, v):
        if self._updating:
            return
        self._updating = True
        self.slider.setValue(round(v / self._step))
        self._updating = False
        self.value_changed.emit(v)

    def set_value(self, v):
        self._updating = True
        self.spin.setValue(v)
        self.slider.setValue(round(v / self._step))
        self._updating = False

    def value(self):
        return self.spin.value()


class QrCustomizerPanel(QWidget):
    options_changed = pyqtSignal(dict)
    message = pyqtSignal(str)  # message d'état / d'erreur pour les notifications

    def __init__(self, parent=None):
        super().__init__(parent)
        self._logo_path: str = ""
        self._setup_ui()

    def _setup_ui(self):
        self.setObjectName("panelBg")
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)

        head = QWidget()
        head.setObjectName("panelBg")
        hl = QHBoxLayout(head)
        hl.setContentsMargins(22, 20, 14, 10)
        title = QLabel("Personnaliser")
        title.setObjectName("heading")
        hl.addWidget(title)
        hl.addStretch()
        self.reset_btn = IconButton("reset", "Réinitialiser", role="muted", bg="panel", size=14)
        self.reset_btn.setObjectName("linkBtn")
        self.reset_btn.setToolTip("Revenir aux réglages par défaut (le logo est retiré)")
        self.reset_btn.clicked.connect(self.reset)
        hl.addWidget(self.reset_btn)
        outer.addWidget(head)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        scroll.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        scroll.viewport().setObjectName("panelBg")
        outer.addWidget(scroll, 1)

        container = QWidget()
        container.setObjectName("panelBg")
        layout = QVBoxLayout(container)
        layout.setSpacing(0)
        layout.setContentsMargins(22, 4, 14, 22)
        scroll.setWidget(container)

        # Couleurs (en premier : c'est ce qu'on change le plus souvent)
        grp = self._group("Couleurs", layout)
        self.fg_color = SwatchPicker(FG_PRESETS, DEFAULTS["fg"], "Couleur des modules")
        self.bg_color = SwatchPicker(BG_PRESETS, DEFAULTS["bg"], "Couleur du fond")
        for label, btn in (("Modules", self.fg_color), ("Fond", self.bg_color)):
            lbl = QLabel(label)
            lbl.setObjectName("sliderLabel")
            lbl.setBuddy(btn)
            grp.addWidget(lbl)
            grp.addWidget(btn)
            btn.color_changed.connect(self._emit)
        self.transparent_bg = Switch("Fond transparent")
        self.transparent_bg.setToolTip("Exporte en PNG (canal alpha) ou en SVG sans fond. À placer sur un fond clair uni.")
        self.transparent_bg.toggled.connect(self._on_transparent)
        grp.addWidget(self.transparent_bg)

        # Style
        grp = self._group("Forme des modules", layout)
        self.module_style = ShapePicker(MODULE_STYLES, cols=3)
        self.module_style.changed.connect(self._emit)
        grp.addWidget(self.module_style)

        # Dimensions
        grp = self._group("Dimensions", layout)
        self.size_row = SliderSpinRow("Taille de l'image", 64, 1024, 1, suffix=" px",
                                      tip="Taille de l'image exportée en pixels (64 à 1024).")
        self.margin_row = SliderSpinRow("Marge", 0, 30, 1, suffix=" mod.",
                                        tip="Zone vide autour du code, en modules. 4 minimum recommandé.")
        for r in (self.size_row, self.margin_row):
            r.value_changed.connect(self._emit)
            grp.addWidget(r)

        # Correction d'erreur
        grp = self._group("Robustesse", layout)
        self.ec_combo = SoftCombo()
        self.ec_combo.setAccessibleName("Correction d'erreur")
        for key, label in ERROR_LEVELS:
            self.ec_combo.addItem(label, key)
        self.ec_combo.setToolTip("Part du code qui peut être abîmée tout en restant lisible.\n"
                                 "Plus c'est élevé, plus le code est dense.")
        self.ec_combo.currentIndexChanged.connect(self._emit)
        grp.addWidget(self.ec_combo)
        note = QLabel("Correction d'erreur : plus elle est haute, plus le code reste lisible abîmé.")
        note.setObjectName("hint")
        note.setWordWrap(True)
        grp.addWidget(note)

        # Logo
        grp = self._group("Logo au centre", layout, last=True)
        self.logo_preview = DropZone()
        self.logo_preview.clicked.connect(self._pick_logo)
        grp.addWidget(self.logo_preview)

        btn_row = QHBoxLayout()
        btn_row.setSpacing(8)
        self.select_logo_btn = IconButton("image", "Choisir…", role="ink", bg="panel", size=16)
        self.select_logo_btn.setToolTip("PNG, JPG, WEBP, BMP ou GIF (Ctrl+L)")
        self.select_logo_btn.clicked.connect(self._pick_logo)
        self.clear_logo_btn = IconButton("x", "Retirer", role="ink", bg="panel", size=16)
        self.clear_logo_btn.clicked.connect(self._clear_logo)
        self.clear_logo_btn.setEnabled(False)
        btn_row.addWidget(self.select_logo_btn, 1)
        btn_row.addWidget(self.clear_logo_btn, 1)
        grp.addLayout(btn_row)

        self.logo_size_row = SliderSpinRow(
            "Taille du logo", 5, round(MAX_LOGO_PCT * 100), 1, suffix=" %",
            tip=f"Part de la largeur du QR occupée par le logo (max {round(MAX_LOGO_PCT * 100)} % "
                "pour rester lisible).")
        self.logo_opacity_row = SliderSpinRow("Opacité", 0.1, 1.0, 0.05, decimals=2,
                                              tip="Transparence du logo.")
        for r in (self.logo_size_row, self.logo_opacity_row):
            r.value_changed.connect(self._emit)
            grp.addWidget(r)
        self.logo_hint = QLabel("Avec un logo, le niveau de correction H est appliqué automatiquement.")
        self.logo_hint.setObjectName("hint")
        self.logo_hint.setWordWrap(True)
        grp.addWidget(self.logo_hint)
        layout.addStretch()

        self._apply_defaults()
        self._sync_logo_enabled()

    def _group(self, title: str, parent_layout, last=False) -> QVBoxLayout:
        """Section : titre + contenu ; un filet fin sépare les sections."""
        parent_layout.addSpacing(14)
        lbl = QLabel(title)
        lbl.setObjectName("sectionTitle")
        parent_layout.addWidget(lbl)
        parent_layout.addSpacing(8)
        lay = QVBoxLayout()
        lay.setSpacing(9)
        lay.setContentsMargins(0, 0, 0, 0)
        parent_layout.addLayout(lay)
        if not last:
            parent_layout.addSpacing(16)
            div = QFrame()
            div.setObjectName("divider")
            div.setFrameShape(QFrame.Shape.HLine)
            div.setFixedHeight(1)
            parent_layout.addWidget(div)
        return lay

    # ── logo ─────────────────────────────────────────────────────────────────

    def _logo_dir(self) -> str:
        return os.path.dirname(self._logo_path) if self._logo_path else ""

    def _pick_logo(self):
        path = dialogs.open_image(self, self._logo_dir(), IMAGE_FILTER)
        if path:
            self.set_logo(path)

    def set_logo(self, path: str) -> bool:
        """Charge un logo (sélecteur ou glisser-déposer). Renvoie False si illisible."""
        px = QPixmap(path)
        if not os.path.isfile(path) or px.isNull():
            self.message.emit("Logo illisible : choisissez un fichier PNG, JPG, WEBP, BMP ou GIF.")
            return False
        self._logo_path = path
        dpr = self.logo_preview.devicePixelRatioF()
        thumb = px.scaled(int((self.logo_preview.width() - 28) * dpr), int(76 * dpr),
                          Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation)
        thumb.setDevicePixelRatio(dpr)
        self.logo_preview.set_logo_pixmap(thumb)
        self.logo_preview.setProperty("hasLogo", True)
        self.logo_preview.setToolTip(path)
        self.clear_logo_btn.setEnabled(True)
        self._sync_logo_enabled()
        self.message.emit("Logo chargé : " + os.path.basename(path))
        self._emit()
        return True

    def _clear_logo(self):
        self._logo_path = ""
        self.logo_preview.set_logo_pixmap(None)
        self.logo_preview.setProperty("hasLogo", False)
        self.logo_preview.setToolTip("")
        self.clear_logo_btn.setEnabled(False)
        self._sync_logo_enabled()
        self._emit()

    def _sync_logo_enabled(self):
        on = bool(self._logo_path)
        self.logo_size_row.setEnabled(on)
        self.logo_opacity_row.setEnabled(on)

    # ── état ─────────────────────────────────────────────────────────────────

    def _apply_defaults(self):
        d = DEFAULTS
        self.size_row.set_value(d["size"])
        self.margin_row.set_value(d["margin"])
        self.ec_combo.setCurrentIndex(self.ec_combo.findData(d["ec"]))
        self.fg_color.set_color(d["fg"])
        self.bg_color.set_color(d["bg"])
        self.module_style.set_key(d["style"])
        self.logo_size_row.set_value(d["logo_pct"])
        self.logo_opacity_row.set_value(d["logo_opacity"])
        self.transparent_bg.setChecked(False)

    def reset(self):
        for w in (self.ec_combo, self.module_style, self.transparent_bg):
            w.blockSignals(True)
        self._apply_defaults()
        for w in (self.ec_combo, self.module_style, self.transparent_bg):
            w.blockSignals(False)
        self.bg_color.setEnabled(True)
        self._clear_logo()  # émet options_changed

    def _on_transparent(self, on: bool):
        self.bg_color.setEnabled(not on)
        self._emit()

    def _emit(self, *_):
        self.module_style.set_colors(self.fg_color.color(), "#FFFFFF" if self.transparent_bg.isChecked()
                                     else self.bg_color.color())
        self.options_changed.emit(self.current_options())

    def current_options(self) -> dict:
        return {
            "size": self.size_row.value(),
            "marginSize": self.margin_row.value(),
            "errorCorrectionLevel": self.ec_combo.currentData(),
            "fgColor": self.fg_color.color(),
            "bgColor": self.bg_color.color(),
            "transparentBg": self.transparent_bg.isChecked(),
            "moduleStyle": self.module_style.current_key(),
            "logoPath": self._logo_path,
            "logoSizePct": self.logo_size_row.value() / 100,
            "logoOpacity": self.logo_opacity_row.value(),
        }
