"""Fenêtre principale de QR Maker."""

import os
from PyQt6.QtWidgets import (
    QLineEdit, QTextEdit, QPlainTextEdit, QAbstractSpinBox, QComboBox,
    QMainWindow, QWidget, QHBoxLayout, QVBoxLayout, QLabel, QFrame,
    QSpacerItem, QSizePolicy, QMessageBox, QApplication, QGraphicsDropShadowEffect
)
from PyQt6.QtCore import Qt, QEvent, QRectF, QPropertyAnimation, QVariantAnimation, QPoint, QEasingCurve, pyqtSignal
from PyQt6.QtGui import QAction, QActionGroup, QKeySequence, QIcon, QFontMetrics, QShortcut, QColor

from ui import theme, dialogs
from ui.theme import stylesheet, resource_path
from ui.widgets import BrandMark, IconButton, Toast, Scrim, app_icon
from ui.qr_value_input import QrValueInput
from ui.qr_preview import QrPreview, EMPTY_TEXT, INVALID_TEXT
from ui.qr_customizer import QrCustomizerPanel, IMAGE_EXTS
from utils.folder_watcher import FolderWatcher

APP_VERSION = "1.3.0"
DEFAULT_CONTENT = "https://example.com"

PANEL_W = 312
COMPACT_BELOW = 700  # hauteur sous laquelle les blocs se resserrent
NARROW_BELOW = 1100  # en dessous : le panneau de personnalisation devient un tiroir


class _Root(QWidget):
    resized = pyqtSignal()

    def resizeEvent(self, e):
        super().resizeEvent(e)
        self.resized.emit()


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        theme.load_fonts()
        theme.set_theme(theme.initial_theme())  # choix mémorisé, sinon préférence du système
        theme.apply_palette()
        self.setWindowTitle("QR Maker")
        self.setWindowIcon(app_icon())
        self.setMinimumSize(880, 600)
        self.setAcceptDrops(True)
        self.setStyleSheet(stylesheet())
        self._folder = ""
        self._qr_options = {"value": ""}
        self._narrow = False
        self._drawer_open = False
        self._collapsed = theme.settings().value("panel_collapsed", False, type=bool)  # grand écran seulement
        self._collapse_anim = None
        self._setup_ui()
        self._setup_actions()
        if self._collapsed:
            self._panel.setFixedWidth(0)
            self._panel.hide()
        self.act_panel.setChecked(self._panel_shown())
        self._sync_panel_ui()
        self._connect_signals()
        self._fit_to_screen()
        QApplication.instance().installEventFilter(self)
        theme.hub.changed.connect(self._on_theme_changed)
        self._on_theme_changed()
        try:  # sans choix explicite, la fenêtre suit le système en direct
            QApplication.styleHints().colorSchemeChanged.connect(self._on_os_scheme)
        except AttributeError:
            pass

        self.qr_input.load_from_qr_string(DEFAULT_CONTENT)
        self.qr_preview.render_now()
        self.qr_input.focus_first_field()
        self._select_all_in_focus()

    # ── construction ─────────────────────────────────────────────────────────

    def _setup_ui(self):
        central = _Root()
        central.setObjectName("root")
        self._central = central
        self.setCentralWidget(central)
        central.resized.connect(self._relayout)
        root = QHBoxLayout(central)
        self._root_layout = root
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        # colonne de gauche : marque, type, formulaire, dossier
        left = QWidget()
        left.setObjectName("left")
        self._left = left
        ll = QVBoxLayout(left)
        ll.setContentsMargins(24, 19, 22, 18)
        ll.setSpacing(0)

        head = QHBoxLayout()
        head.setSpacing(11)
        head.addWidget(BrandMark(38))
        names = QVBoxLayout()
        names.setSpacing(0)
        title = QLabel("QR Maker")
        title.setObjectName("appTitle")
        sub = QLabel("Des QR codes qui vous ressemblent")
        self._subtitle = sub
        sub.setObjectName("appSubtitle")
        names.addWidget(title)
        names.addWidget(sub)
        head.addLayout(names)
        head.addStretch()
        self.theme_btn = IconButton("moon", "", role="muted", bg="ground", size=20)
        self.theme_btn.setObjectName("ghostBtn")
        self.theme_btn.setFixedSize(38, 38)
        self.theme_btn.setToolTip("Passer au thème sombre (Ctrl+T)")
        self.theme_btn.setAccessibleName("Changer de thème")
        self.theme_btn.clicked.connect(self._toggle_theme)
        head.addWidget(self.theme_btn)
        ll.addLayout(head)
        self._head_gap = QSpacerItem(0, 20, QSizePolicy.Policy.Minimum, QSizePolicy.Policy.Fixed)
        ll.addItem(self._head_gap)
        self._left_layout = ll

        self.qr_input = QrValueInput()
        ll.addWidget(self.qr_input, 1)
        ll.addSpacing(12)
        ll.addWidget(self._build_folder_block())
        root.addWidget(left)

        # scène : l'aperçu
        self.qr_preview = QrPreview()
        root.addWidget(self.qr_preview, 1)

        # panneau de personnalisation
        cust_panel = QWidget()
        cust_panel.setObjectName("customPanel")
        cust_panel.setFixedWidth(PANEL_W)
        cust_panel.setObjectName("customPanel")
        cpl = QVBoxLayout(cust_panel)
        cpl.setContentsMargins(0, 0, 0, 0)
        self.customizer = QrCustomizerPanel()
        cpl.addWidget(self.customizer, 1)
        self._panel = cust_panel
        root.addWidget(cust_panel)

        self.scrim = Scrim(central)
        self.scrim.clicked.connect(lambda: self._close_drawer(Qt.FocusReason.MouseFocusReason))
        self.toast = Toast(central)
        self.statusBar().hide()
        self._setup_tab_order()

    def _setup_tab_order(self):
        """Ordre de tabulation lisible : marque/thème, type, formulaire, dossier, aperçu, personnalisation."""
        qi, cu, pv = self.qr_input, self.customizer, self.qr_preview
        chain = [self.theme_btn, qi.selector, qi.clear_btn]
        for key, tw in qi._type_widgets.items():
            fields = list(tw._fields.values())
            if hasattr(tw, "show_pwd"):
                fields.insert(fields.index(tw.password) + 1, tw.show_pwd)
            chain += fields
        chain += [self.folder_btn, self.folder_clear_btn, pv.customize_btn, pv.format_toggle,
                  pv.save_btn, pv.copy_btn, cu.reset_btn, cu.fg_color, cu.bg_color, cu.transparent_bg,
                  cu.module_style, cu.size_row.slider, cu.size_row.spin, cu.margin_row.slider,
                  cu.margin_row.spin, cu.ec_combo, cu.logo_preview, cu.select_logo_btn, cu.clear_logo_btn,
                  cu.logo_size_row.slider, cu.logo_size_row.spin, cu.logo_opacity_row.slider,
                  cu.logo_opacity_row.spin]
        for a, b in zip(chain, chain[1:]):
            QWidget.setTabOrder(a, b)

    def _build_folder_block(self):
        box = QWidget()
        box.setObjectName("folderBlock")
        layout = QVBoxLayout(box)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(6)

        div = QFrame()
        div.setObjectName("divider")
        div.setFrameShape(QFrame.Shape.HLine)
        div.setFixedHeight(1)
        layout.addWidget(div)
        layout.addSpacing(6)

        row = QHBoxLayout()
        row.setSpacing(6)
        self.folder_btn = IconButton("folder", "Choisir un dossier de travail…", role="ink", bg="ground", size=18)
        self.folder_btn.setObjectName("folderBtn")
        self.folder_btn.setToolTip(
            "Les fichiers PNG/SVG sont enregistrés dans ce dossier d'un clic (Ctrl+S) et les fichiers .txt "
            "qui y sont déposés sont chargés automatiquement.")
        self.folder_btn.clicked.connect(self._pick_folder)
        row.addWidget(self.folder_btn, 1)
        self.folder_clear_btn = IconButton("x", "", role="muted", bg="ground", size=16)
        self.folder_clear_btn.setObjectName("ghostBtn")
        self.folder_clear_btn.setFixedSize(36, 36)
        self.folder_clear_btn.setToolTip("Retirer le dossier de travail")
        self.folder_clear_btn.setAccessibleName("Retirer le dossier de travail")
        self.folder_clear_btn.clicked.connect(self._clear_folder)
        self.folder_clear_btn.setVisible(False)
        row.addWidget(self.folder_clear_btn)
        layout.addLayout(row)

        self.watcher_status = QLabel("Surveillance inactive")
        self.watcher_status.setObjectName("watchOff")
        layout.addWidget(self.watcher_status)

        self.folder_hint = QLabel("Avec un dossier : Ctrl+S y enregistre directement, et un fichier .txt "
                                  "déposé dedans remplit le QR code.")
        self.folder_hint.setObjectName("hint")
        self.folder_hint.setWordWrap(True)
        layout.addWidget(self.folder_hint)
        return box

    def _setup_actions(self):
        def act(text, shortcut, slot):
            a = QAction(text, self)
            if shortcut:
                a.setShortcut(QKeySequence(shortcut))
            a.triggered.connect(slot)
            return a

        self.act_save = act("Enregistrer", "Ctrl+S", lambda: self.qr_preview.save_file())
        self.act_save_as = act("Enregistrer sous… (PNG ou SVG)", "Ctrl+Shift+S",
                               lambda: self.qr_preview.save_file(True))
        self.act_copy = act("Copier l'image (Ctrl+Maj+C si un texte est sélectionné)", "Ctrl+C", self._copy)
        self.act_copy2 = act("Copier l'image (secours)", "Ctrl+Shift+C", self._copy)
        self.act_folder = act("Choisir un dossier de travail…", "Ctrl+O", self._pick_folder)
        self.act_logo = act("Choisir un logo…", "Ctrl+L", self.customizer._pick_logo)
        act_quit = act("Quitter", "Ctrl+Q", self.close)
        act_about = act("À propos de QR Maker", "", self._about)

        mb = self.menuBar()
        m_file = mb.addMenu("&Fichier")
        for a in (self.act_save, self.act_save_as):
            m_file.addAction(a)
        m_fmt = m_file.addMenu("Format d'enregistrement")
        self._fmt_group = QActionGroup(self)
        self._fmt_actions = {}
        for key, label in (("png", "PNG (image)"), ("svg", "SVG (vectoriel)")):
            fa = QAction(label, self, checkable=True)
            fa.setChecked(key == self.qr_preview.export_format)
            fa.triggered.connect(lambda _=False, k=key: self.qr_preview.set_format(k))
            self._fmt_group.addAction(fa)
            m_fmt.addAction(fa)
            self._fmt_actions[key] = fa
        self.qr_preview.format_changed.connect(self._on_format_changed)
        for a in (self.act_copy, None, self.act_folder, self.act_logo, None, act_quit):
            m_file.addSeparator() if a is None else m_file.addAction(a)

        m_view = mb.addMenu("&Affichage")
        m_theme = m_view.addMenu("Thème")
        self._theme_group = QActionGroup(self)
        self._theme_group.setExclusive(True)
        self.theme_actions = {}
        for key, label in (("auto", "Suivre le système"), ("light", "Clair"),
                           ("vert", "Sombre vert encre"), ("graphite", "Sombre graphite")):
            ta = QAction(label, self, checkable=True)
            ta.triggered.connect(lambda _=False, k=key: self._choose_theme(k))
            self._theme_group.addAction(ta)
            m_theme.addAction(ta)
            self.theme_actions[key] = ta
        cyc = QAction("Changer de thème", self)
        cyc.setShortcut(QKeySequence("Ctrl+T"))
        cyc.triggered.connect(self._toggle_theme)
        self.addAction(cyc)  # raccourci actif, sans doublon dans le menu
        self.act_panel = act("Panneau de personnalisation", "Ctrl+P", self._toggle_panel)
        self.act_panel.setCheckable(True)
        self.act_panel.setChecked(self._panel_shown())
        m_view.addAction(self.act_panel)

        m_help = mb.addMenu("&Aide")
        m_help.addAction(act_about)
        # Ctrl+Shift+C reste actif sans apparaître dans le menu (évite le doublon)
        self.addAction(self.act_copy2)
        esc = QShortcut(QKeySequence("Esc"), self)
        esc.activated.connect(lambda: self._close_drawer(Qt.FocusReason.ShortcutFocusReason))

    def _connect_signals(self):
        self.qr_input.qr_string_changed.connect(self._on_qr_string_changed)
        self.customizer.options_changed.connect(self._on_customizer_changed)
        self.customizer.message.connect(self._status)
        self.qr_preview.message.connect(self._status)
        self.qr_preview.customize_requested.connect(self._toggle_panel)
        self._watcher = FolderWatcher(self)
        self._watcher.qr_string_detected.connect(self._on_file_detected)
        self._watcher.error.connect(self._status)

    # ── thème ────────────────────────────────────────────────────────────────

    def _choose_theme(self, key: str):
        if key == "auto":
            theme.forget_theme_choice()
            theme.set_theme(theme.os_theme())
        else:
            theme.set_theme(key, persist=True)

    def _on_os_scheme(self, *_):
        if not theme.saved_theme():
            theme.set_theme(theme.os_theme())

    def _toggle_theme(self):
        theme.set_theme(theme.next_theme(theme.T["name"]), persist=True)

    def _on_theme_changed(self):
        theme.apply_palette()
        self.setStyleSheet(stylesheet())
        cur = theme.T["name"]
        nxt = theme.next_theme(cur)
        self.theme_btn.set_icon_name("sun" if nxt == "light" else "moon")
        self.theme_btn.setToolTip(f"Thème : {theme.THEME_LABELS[cur]}. Cliquer pour « {theme.THEME_LABELS[nxt]} » (Ctrl+T)")
        self.theme_actions[cur if theme.saved_theme() else "auto"].setChecked(True)
        self.qr_preview._title_lbl.setStyleSheet(
            f"color: {theme.T['stage_text']}; font-family: '{theme.DISPLAY_FONT}'; font-size: 17px; font-weight: 600;")

    # ── disposition adaptative ───────────────────────────────────────────────

    def _relayout(self):
        w = self._central.width()
        self._left.setFixedWidth(max(340, min(440, int(w * 0.30))))
        narrow = w < NARROW_BELOW
        if narrow != self._narrow:
            self._narrow = narrow
            if narrow:
                self._stop_collapse_anim()
                self._panel.setFixedWidth(PANEL_W)
                self._root_layout.removeWidget(self._panel)
                self._panel.hide()
                self._drawer_open = False
                self.scrim.hide()
                eff = QGraphicsDropShadowEffect(self._panel)
                eff.setBlurRadius(46)
                eff.setOffset(-8, 0)
                eff.setColor(QColor(*theme.T["drawer_shadow"]))
                self._panel.setGraphicsEffect(eff)
            else:
                self._panel.setGraphicsEffect(None)
                self._root_layout.addWidget(self._panel)
                self._drawer_open = False
                self.scrim.hide()
                self._panel.setFixedWidth(0 if self._collapsed else PANEL_W)
                self._panel.setVisible(not self._collapsed)
            self._sync_panel_ui()
        if self._narrow and self._drawer_open:
            self._place_drawer()
        self._apply_density()
        self._sync_folder_hint()

    def _apply_density(self):
        """Fenêtre basse (< 700 px) : paddings et blocs compacts pour garder un formulaire confortable."""
        compact = self._central.height() < COMPACT_BELOW
        if compact == getattr(self, "_compact", None):
            return
        self._compact = compact
        self._subtitle.setVisible(not compact)
        self._left_layout.setContentsMargins(24, 10 if compact else 19, 22, 12 if compact else 18)
        self._head_gap.changeSize(0, 10 if compact else 20, QSizePolicy.Policy.Minimum, QSizePolicy.Policy.Fixed)
        self._left_layout.invalidate()
        self.qr_input.set_compact(compact)
        self.qr_preview.set_compact(compact)
        self._sync_folder_hint()

    def _place_drawer(self):
        c = self._central
        self.scrim.setGeometry(0, 0, c.width(), c.height())
        self.scrim.raise_()
        self._panel.setGeometry(c.width() - PANEL_W, 0, PANEL_W, c.height())
        self._panel.raise_()
        self.toast.raise_()

    def _panel_shown(self) -> bool:
        """Le panneau est-il visible (large : déplié ; étroit : tiroir ouvert) ?"""
        return self._drawer_open if self._narrow else not self._collapsed

    def _sync_panel_ui(self):
        shown = self._panel_shown()
        act = getattr(self, "act_panel", None)
        if act is not None and act.isChecked() != shown:
            act.setChecked(shown)
        b = self.qr_preview.customize_btn
        b.setVisible(True)
        b.setToolTip(("Masquer" if shown else "Afficher") + " le panneau de personnalisation (Ctrl+P)")

    def _stop_collapse_anim(self):
        if self._collapse_anim is not None:
            self._collapse_anim.stop()
            self._collapse_anim = None

    def _toggle_panel(self):
        """Ctrl+P : large = replier / déplier le panneau ; étroit = ouvrir / fermer le tiroir."""
        if self._narrow:
            self._toggle_drawer()
        else:
            self._set_collapsed(not self._collapsed)

    def _set_collapsed(self, on: bool, animate=True):
        if self._narrow:
            return
        self._collapsed = on
        theme.settings().setValue("panel_collapsed", on)
        self._stop_collapse_anim()
        if on and self._panel.isAncestorOf(QApplication.focusWidget()):
            self.qr_preview.save_btn.setFocus(Qt.FocusReason.OtherFocusReason)
        target = 0 if on else PANEL_W
        if not on:
            self._panel.setFixedWidth(self._panel.width() if self._panel.isVisible() else 0)
            self._panel.show()
        if not animate or not self.isVisible():
            self._panel.setFixedWidth(target)
            self._panel.setVisible(not on)
        else:
            anim = QVariantAnimation(self)
            anim.setDuration(220)
            anim.setEasingCurve(QEasingCurve.Type.OutCubic)
            anim.setStartValue(self._panel.width())
            anim.setEndValue(target)
            anim.valueChanged.connect(lambda v: self._panel.setFixedWidth(int(v)))

            def done():
                self._panel.setFixedWidth(target)
                if self._collapsed:
                    self._panel.hide()
            anim.finished.connect(done)
            self._collapse_anim = anim
            anim.start(QVariantAnimation.DeletionPolicy.KeepWhenStopped)
        self._sync_panel_ui()

    def _toggle_drawer(self):
        if not self._narrow:
            self._toggle_panel()
            return
        if self._drawer_open:
            self._close_drawer()
        else:
            self._open_drawer()

    def _slide(self, to_x: int, hide_after: bool):
        anim = QPropertyAnimation(self._panel, b"pos", self)
        anim.setDuration(220)
        anim.setEasingCurve(QEasingCurve.Type.OutCubic)
        anim.setStartValue(self._panel.pos())
        anim.setEndValue(QPoint(to_x, 0))
        if hide_after:
            anim.finished.connect(lambda: (not self._drawer_open) and self._panel.hide())
        self._anim = anim
        anim.start(QPropertyAnimation.DeletionPolicy.KeepWhenStopped)

    def _open_drawer(self):
        if not self._narrow or self._drawer_open:
            return
        self._drawer_open = True
        c = self._central
        self.scrim.setGeometry(0, 0, c.width(), c.height())
        self.scrim.show()
        self.scrim.raise_()
        self._panel.setGeometry(c.width(), 0, PANEL_W, c.height())
        self._panel.show()
        self._panel.raise_()
        self.toast.raise_()
        self._slide(c.width() - PANEL_W, False)
        self._sync_panel_ui()
        self.customizer.fg_color.setFocus(Qt.FocusReason.ShortcutFocusReason)

    def _close_drawer(self, reason=Qt.FocusReason.OtherFocusReason):
        if not (self._narrow and self._drawer_open):
            return
        self._drawer_open = False
        self.scrim.hide()
        self._sync_panel_ui()
        self._slide(self._central.width(), True)
        # le focus revient au bouton « Personnaliser » (anneau visible seulement si on vient du clavier)
        self.qr_preview.customize_btn.setFocus(reason)

    # ── helpers ──────────────────────────────────────────────────────────────

    def _fit_to_screen(self):
        screen = self.screen().availableGeometry() if self.screen() else None
        w, h = 1320, 800
        if screen:
            w, h = min(w, screen.width() - 40), min(h, screen.height() - 60)
            self.setMinimumSize(min(880, w), min(600, h))
        self.resize(w, h)

    def _select_all_in_focus(self):
        w = QApplication.focusWidget()
        if w is not None and hasattr(w, "selectAll"):
            w.selectAll()

    def _status(self, text: str):
        """Les messages deviennent de courtes notifications au-dessus de la scène."""
        title, detail, kind = text, "", "info"
        if text.startswith("Enregistré : "):
            path = text[len("Enregistré : "):]
            title, detail, kind = "QR code enregistré", path, "ok"
        elif text.startswith("Image copiée"):
            title, detail, kind = "Image copiée", "Prête à coller où vous voulez", "ok"
        elif text.startswith("Logo chargé : "):
            title, detail, kind = "Logo ajouté", text[len("Logo chargé : "):], "ok"
        elif text.startswith("Dossier de travail : "):
            title, detail, kind = "Dossier choisi", text[len("Dossier de travail : "):], "ok"
        elif text.startswith("Dossier retiré"):
            title, detail = "Dossier retiré", "L'enregistrement demandera un emplacement"
        elif "détecté : QR code chargé" in text:
            title, detail, kind = "Fichier chargé", text.split("»")[0].lstrip("« ").strip(), "ok"
        elif text.startswith(("Rien à", "Logo illisible")) or "erreur" in text.lower() or "impossible" in text.lower():
            kind = "error"
        self.toast.show_message(title, detail, kind, self._stage_anchor())

    def _stage_anchor(self) -> QRectF:
        """Zone de la scène ; son bas = haut des boutons d'action (la pastille se pose juste au-dessus)."""
        r = QRectF(self.qr_preview.geometry())
        top = self.qr_preview.save_btn.mapTo(self._central, QPoint(0, 0)).y()
        r.setBottom(top)
        return r

    @staticmethod
    def _has_text_selection(widget) -> bool:
        """True si `widget` est un champ texte contenant une sélection."""
        if isinstance(widget, (QAbstractSpinBox, QComboBox)):
            widget = widget.lineEdit()
        if isinstance(widget, QLineEdit):
            return widget.hasSelectedText()
        if isinstance(widget, (QTextEdit, QPlainTextEdit)):
            return widget.textCursor().hasSelection()
        return False

    def eventFilter(self, obj, event):
        # Ctrl+C dans un champ texte : copie le texte seulement s'il y a une sélection ;
        # sinon (rien à copier) le raccourci revient à la fenêtre : copie de l'image.
        # Ctrl+Maj+C copie toujours l'image.
        if (event.type() == QEvent.Type.ShortcutOverride and event.key() == Qt.Key.Key_C
                and event.modifiers() == Qt.KeyboardModifier.ControlModifier
                and isinstance(obj, QWidget) and obj.window() is self
                and isinstance(obj, (QLineEdit, QTextEdit, QPlainTextEdit, QAbstractSpinBox, QComboBox))
                and not self._has_text_selection(obj)):
            event.ignore()
            return True
        return super().eventFilter(obj, event)

    def _on_format_changed(self, fmt):
        self._fmt_actions[fmt].setChecked(True)

    def _copy(self):
        self.qr_preview.copy_image()

    def _about(self):
        QMessageBox.about(
            self, "À propos de QR Maker",
            f"<b>QR Maker</b> v{APP_VERSION}<br>Générateur de QR codes multiformat (PyQt6).<br><br>"
            "Raccourcis : Ctrl+S enregistrer (PNG ou SVG, selon le format choisi) · "
            "Ctrl+Maj+S enregistrer sous · Ctrl+C copier l'image "
            "(Ctrl+Maj+C si un texte est sélectionné dans un champ) · Ctrl+O dossier · Ctrl+L logo · "
            "Ctrl+T thème · Ctrl+P panneau de personnalisation.<br>"
            "Astuce : glissez une image sur la fenêtre pour l'utiliser comme logo.<br><br>"
            "Polices : Figtree et Bricolage Grotesque (licence SIL OFL).")

    # ── slots ────────────────────────────────────────────────────────────────

    def _on_qr_string_changed(self, qr_string):
        self._qr_options["value"] = qr_string
        self.qr_preview.set_empty_message(INVALID_TEXT if self.qr_input.last_error else EMPTY_TEXT)
        self._refresh_preview()

    def _on_customizer_changed(self, options):
        self._qr_options.update(options)
        self._refresh_preview()

    def _refresh_preview(self):
        opts = dict(self._qr_options)
        opts.update(self.customizer.current_options())
        self.qr_preview.update_options(opts)

    def _pick_folder(self):
        folder = dialogs.choose_folder(self, self._folder or os.path.expanduser("~"))
        if not folder:
            return
        if not os.access(folder, os.W_OK):
            QMessageBox.warning(self, "Dossier non modifiable",
                                "Vous n'avez pas le droit d'écrire dans ce dossier. "
                                "Choisissez-en un autre.")
            return
        self._folder = folder
        self.qr_preview.set_folder(folder)
        ok = self._watcher.set_folder(folder)
        self._update_folder_ui(ok)
        self._status("Dossier de travail : " + folder)

    def _clear_folder(self):
        self._watcher.stop()
        self._folder = ""
        self.qr_preview.set_folder("")
        self._update_folder_ui(False)
        self._status("Dossier retiré : l'enregistrement demandera un emplacement.")

    def _update_folder_ui(self, watching: bool):
        if self._folder:
            fm = QFontMetrics(self.folder_btn.font())
            name = fm.elidedText(self._folder, Qt.TextElideMode.ElideMiddle,
                                 max(120, self._left.width() - 130))
            self.folder_btn.setText(name)
            self.folder_btn.setToolTip(self._folder)
        else:
            self.folder_btn.setText("Choisir un dossier de travail…")
        self.folder_btn.setProperty("hasFolder", bool(self._folder))
        self.folder_btn.style().unpolish(self.folder_btn)
        self.folder_btn.style().polish(self.folder_btn)
        self.folder_clear_btn.setVisible(bool(self._folder))
        self._sync_folder_hint()
        self.watcher_status.setText("Surveillance active : les .txt déposés seront lus" if watching
                                    else "Surveillance inactive")
        self.watcher_status.setObjectName("watchOn" if watching else "watchOff")
        self.watcher_status.style().unpolish(self.watcher_status)
        self.watcher_status.style().polish(self.watcher_status)

    def _sync_folder_hint(self):
        """Le rappel sur le dossier cède sa place au formulaire quand la fenêtre est basse."""
        compact = self._central.height() < COMPACT_BELOW
        self.folder_hint.setVisible(not self._folder and not compact)
        self.watcher_status.setVisible(not compact or bool(self._folder))

    def _on_file_detected(self, qr_string, filename):
        self.qr_input.load_from_qr_string(qr_string)
        self._status(f"« {filename} » détecté : QR code chargé automatiquement.")

    # ── glisser-déposer d'un logo ────────────────────────────────────────────

    @staticmethod
    def _dropped_image(event):
        for url in event.mimeData().urls():
            path = url.toLocalFile()
            if path and path.lower().endswith(IMAGE_EXTS):
                return path
        return ""

    def dragEnterEvent(self, event):
        if self._dropped_image(event):
            event.acceptProposedAction()
            self.customizer.logo_preview.set_drag(True)
            if self._narrow:
                self._open_drawer()
        else:
            event.ignore()

    def dragLeaveEvent(self, event):
        self.customizer.logo_preview.set_drag(False)

    def dropEvent(self, event):
        self.customizer.logo_preview.set_drag(False)
        path = self._dropped_image(event)
        if path:
            event.acceptProposedAction()
            self.customizer.set_logo(path)

    def closeEvent(self, event):
        self._watcher.stop()
        QApplication.instance().removeEventFilter(self)
        super().closeEvent(event)
