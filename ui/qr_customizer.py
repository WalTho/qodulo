"""Panneau de personnalisation du QR code."""

import os
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QSlider, QSpinBox,
    QDoubleSpinBox, QComboBox, QPushButton, QColorDialog, QFileDialog,
    QGroupBox, QCheckBox, QScrollArea, QFrame
)
from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtGui import QColor, QPixmap

from utils.qr_render import MAX_LOGO_PCT

MODULE_STYLES = [
    ("square",        "Carré"),
    ("rounded",       "Arrondi"),
    ("circle",        "Cercle"),
    ("gapped-square", "Carré espacé"),
    ("horizontal",    "Barres horizontales"),
    ("vertical",      "Barres verticales"),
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


class ColorButton(QPushButton):
    color_changed = pyqtSignal(str)

    def __init__(self, initial_color="#000000", title="Choisir une couleur", parent=None):
        super().__init__(parent)
        self._color = initial_color
        self._title = title
        self.setFixedSize(40, 28)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self._update_style()
        self.clicked.connect(self._pick_color)

    def _update_style(self):
        self.setStyleSheet(
            f"QPushButton {{ background-color: {self._color}; border: 2px solid #5a6072; border-radius: 6px; }}"
            f"QPushButton:hover, QPushButton:focus {{ border-color: #4c6fff; }}"
            f"QPushButton:disabled {{ border-color: #2e323d; }}"
        )
        self.setToolTip(f"{self._title} ({self._color.upper()})")

    def _pick_color(self):
        c = QColorDialog.getColor(QColor(self._color), self, self._title)
        if c.isValid():
            self.set_color(c.name())
            self.color_changed.emit(self._color)

    def color(self) -> str:
        return self._color

    def set_color(self, color: str):
        self._color = color
        self._update_style()


class SliderSpinRow(QWidget):
    value_changed = pyqtSignal(object)

    def __init__(self, label: str, min_v, max_v, step=1, decimals=0, suffix="", tip="", parent=None):
        super().__init__(parent)
        self._step = step
        self._decimals = decimals
        self._updating = False
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(8)

        lbl = QLabel(label)
        lbl.setMinimumWidth(70)
        layout.addWidget(lbl)

        self.slider = QSlider(Qt.Orientation.Horizontal)
        self.slider.setMinimum(round(min_v / step))
        self.slider.setMaximum(round(max_v / step))
        layout.addWidget(self.slider, 1)

        if decimals > 0:
            self.spin = QDoubleSpinBox()
            self.spin.setDecimals(decimals)
            self.spin.setSingleStep(step)
        else:
            self.spin = QSpinBox()
            self.spin.setSingleStep(int(step))
        self.spin.setRange(min_v, max_v)
        self.spin.setSuffix(suffix)
        self.spin.setButtonSymbols(QSpinBox.ButtonSymbols.NoButtons)
        self.spin.setAlignment(Qt.AlignmentFlag.AlignRight)
        self.spin.setFixedWidth(78)
        layout.addWidget(self.spin)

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
    message = pyqtSignal(str)  # message d'état / d'erreur pour la barre d'état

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
        hl.setContentsMargins(16, 14, 12, 6)
        title = QLabel("PERSONNALISATION")
        title.setObjectName("sectionTitle")
        hl.addWidget(title)
        hl.addStretch()
        self.reset_btn = QPushButton("Réinitialiser")
        self.reset_btn.setObjectName("linkBtn")
        self.reset_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.reset_btn.setToolTip("Revenir aux réglages par défaut (le logo est retiré)")
        self.reset_btn.clicked.connect(self.reset)
        hl.addWidget(self.reset_btn)
        outer.addWidget(head)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        scroll.viewport().setObjectName("panelBg")
        outer.addWidget(scroll, 1)

        container = QWidget()
        container.setObjectName("panelBg")
        layout = QVBoxLayout(container)
        layout.setSpacing(6)
        layout.setContentsMargins(12, 0, 12, 12)
        scroll.setWidget(container)

        # Dimensions
        grp = self._group("DIMENSIONS")
        self.size_row = SliderSpinRow("Taille", 64, 1024, 1, suffix=" px",
                                      tip="Taille de l'image exportée en pixels (64 à 1024).")
        self.margin_row = SliderSpinRow("Marge", 0, 30, 1, suffix="",
                                        tip="Zone blanche autour du code, en modules. 4 minimum recommandé.")
        for r in (self.size_row, self.margin_row):
            r.value_changed.connect(self._emit)
            grp.layout().addWidget(r)
        layout.addWidget(grp)

        # Correction d'erreur
        grp = self._group("CORRECTION D'ERREUR")
        self.ec_combo = self._combo()
        for key, label in ERROR_LEVELS:
            self.ec_combo.addItem(label, key)
        self.ec_combo.setToolTip("Part du code qui peut être abîmée tout en restant lisible.\n"
                                 "Plus c'est élevé, plus le code est dense.")
        self.ec_combo.currentIndexChanged.connect(self._emit)
        grp.layout().addWidget(self.ec_combo)
        layout.addWidget(grp)

        # Couleurs
        grp = self._group("COULEURS")
        self.fg_color = ColorButton("#000000", "Couleur des modules")
        self.bg_color = ColorButton("#FFFFFF", "Couleur du fond")
        for label, btn in (("Modules", self.fg_color), ("Fond", self.bg_color)):
            row = QHBoxLayout()
            lbl = QLabel(label)
            row.addWidget(lbl)
            row.addStretch()
            row.addWidget(btn)
            btn.color_changed.connect(self._emit)
            grp.layout().addLayout(row)
        self.transparent_bg = QCheckBox("Fond transparent")
        self.transparent_bg.setToolTip("Exporte un PNG avec canal alpha. À placer sur un fond clair uni.")
        self.transparent_bg.toggled.connect(self._on_transparent)
        grp.layout().addWidget(self.transparent_bg)
        layout.addWidget(grp)

        # Style
        grp = self._group("STYLE DES MODULES")
        self.module_style = self._combo()
        for key, label in MODULE_STYLES:
            self.module_style.addItem(label, key)
        self.module_style.setToolTip("Forme des points du QR code.\n"
                                     "« Carré » est le plus fiable au scan.")
        self.module_style.currentIndexChanged.connect(self._emit)
        grp.layout().addWidget(self.module_style)
        layout.addWidget(grp)

        # Logo
        grp = self._group("LOGO AU CENTRE")
        self.logo_preview = QLabel("Glissez une image ici\nou cliquez sur « Choisir… »")
        self.logo_preview.setObjectName("logoPreview")
        self.logo_preview.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.logo_preview.setFixedHeight(84)
        grp.layout().addWidget(self.logo_preview)

        btn_row = QHBoxLayout()
        self.select_logo_btn = QPushButton("Choisir…")
        self.select_logo_btn.setToolTip("PNG, JPG, WEBP, BMP ou GIF")
        self.select_logo_btn.clicked.connect(self._pick_logo)
        self.clear_logo_btn = QPushButton("Retirer")
        self.clear_logo_btn.clicked.connect(self._clear_logo)
        self.clear_logo_btn.setEnabled(False)
        btn_row.addWidget(self.select_logo_btn)
        btn_row.addWidget(self.clear_logo_btn)
        grp.layout().addLayout(btn_row)

        self.logo_size_row = SliderSpinRow(
            "Taille", 5, round(MAX_LOGO_PCT * 100), 1, suffix=" %",
            tip=f"Part de la largeur du QR occupée par le logo (max {round(MAX_LOGO_PCT * 100)} % "
                "pour rester lisible).")
        self.logo_opacity_row = SliderSpinRow("Opacité", 0.1, 1.0, 0.05, decimals=2,
                                              tip="Transparence du logo.")
        for r in (self.logo_size_row, self.logo_opacity_row):
            r.value_changed.connect(self._emit)
            grp.layout().addWidget(r)
        hint = QLabel("Avec un logo, le niveau de correction H est appliqué automatiquement.")
        hint.setObjectName("hint")
        hint.setWordWrap(True)
        grp.layout().addWidget(hint)
        layout.addWidget(grp)
        layout.addStretch()

        self._apply_defaults()

    @staticmethod
    def _combo() -> QComboBox:
        cb = QComboBox()
        cb.setSizeAdjustPolicy(QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon)
        cb.setMinimumContentsLength(8)
        return cb

    def _group(self, title: str) -> QGroupBox:
        grp = QGroupBox(title)
        lay = QVBoxLayout(grp)
        lay.setSpacing(8)
        return grp

    # ── logo ─────────────────────────────────────────────────────────────────

    def _pick_logo(self):
        path, _ = QFileDialog.getOpenFileName(self, "Choisir un logo", "", IMAGE_FILTER)
        if path:
            self.set_logo(path)

    def set_logo(self, path: str) -> bool:
        """Charge un logo (sélecteur ou glisser-déposer). Renvoie False si illisible."""
        px = QPixmap(path)
        if not os.path.isfile(path) or px.isNull():
            self.message.emit("Logo illisible : choisissez un fichier PNG, JPG, WEBP, BMP ou GIF.")
            return False
        self._logo_path = path
        px = px.scaled(self.logo_preview.width() - 12, 72,
                       Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation)
        self.logo_preview.setPixmap(px)
        self.logo_preview.setProperty("hasLogo", True)
        self._repolish(self.logo_preview)
        self.logo_preview.setToolTip(path)
        self.clear_logo_btn.setEnabled(True)
        self.message.emit("Logo chargé : " + os.path.basename(path))
        self._emit()
        return True

    def _clear_logo(self):
        self._logo_path = ""
        self.logo_preview.setPixmap(QPixmap())
        self.logo_preview.setText("Glissez une image ici\nou cliquez sur « Choisir… »")
        self.logo_preview.setProperty("hasLogo", False)
        self._repolish(self.logo_preview)
        self.logo_preview.setToolTip("")
        self.clear_logo_btn.setEnabled(False)
        self._emit()

    @staticmethod
    def _repolish(w):
        w.style().unpolish(w)
        w.style().polish(w)

    # ── état ─────────────────────────────────────────────────────────────────

    def _apply_defaults(self):
        d = DEFAULTS
        self.size_row.set_value(d["size"])
        self.margin_row.set_value(d["margin"])
        self.ec_combo.setCurrentIndex(self.ec_combo.findData(d["ec"]))
        self.fg_color.set_color(d["fg"])
        self.bg_color.set_color(d["bg"])
        self.module_style.setCurrentIndex(self.module_style.findData(d["style"]))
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
        self.options_changed.emit(self.current_options())

    def current_options(self) -> dict:
        return {
            "size": self.size_row.value(),
            "marginSize": self.margin_row.value(),
            "errorCorrectionLevel": self.ec_combo.currentData(),
            "fgColor": self.fg_color.color(),
            "bgColor": self.bg_color.color(),
            "transparentBg": self.transparent_bg.isChecked(),
            "moduleStyle": self.module_style.currentData(),
            "logoPath": self._logo_path,
            "logoSizePct": self.logo_size_row.value() / 100,
            "logoOpacity": self.logo_opacity_row.value(),
        }
