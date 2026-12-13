"""Fenêtre principale de QR Maker."""

import os
from PyQt6.QtWidgets import (
    QMainWindow, QWidget, QHBoxLayout, QVBoxLayout, QSplitter, QPushButton,
    QLabel, QFileDialog, QStatusBar, QFrame, QMessageBox, QApplication
)
from PyQt6.QtCore import Qt, QTimer
from PyQt6.QtGui import QAction, QKeySequence, QIcon, QFontMetrics

from ui.theme import stylesheet, resource_path
from ui.qr_value_input import QrValueInput
from ui.qr_preview import QrPreview, EMPTY_TEXT, INVALID_TEXT
from ui.qr_customizer import QrCustomizerPanel, IMAGE_EXTS
from utils.folder_watcher import FolderWatcher

APP_VERSION = "1.1.0"
DEFAULT_CONTENT = "https://example.com"


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("QR Maker")
        self.setWindowIcon(QIcon(resource_path("assets", "icon.png")))
        self.setMinimumSize(1140, 660)
        self.setAcceptDrops(True)
        self.setStyleSheet(stylesheet())
        self._folder = ""
        self._qr_options = {"value": ""}
        self._setup_ui()
        self._setup_actions()
        self._connect_signals()
        self._fit_to_screen()

        self.qr_input.load_from_qr_string(DEFAULT_CONTENT)
        self.qr_preview.render_now()
        self.qr_input.focus_first_field()
        self._select_all_in_focus()
        self.statusBar().showMessage("Prêt : saisissez un contenu ou déposez un logo sur la fenêtre.")

    # ── construction ─────────────────────────────────────────────────────────

    def _setup_ui(self):
        central = QWidget()
        self.setCentralWidget(central)
        root = QHBoxLayout(central)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        splitter = QSplitter(Qt.Orientation.Horizontal)
        splitter.setChildrenCollapsible(False)
        splitter.setHandleWidth(1)

        center = QWidget()
        center.setMinimumWidth(330)
        cl = QVBoxLayout(center)
        cl.setContentsMargins(20, 18, 20, 16)
        self.qr_input = QrValueInput()
        cl.addWidget(self.qr_input, 1)
        splitter.addWidget(center)

        right = QWidget()
        right.setMinimumWidth(320)
        rl = QVBoxLayout(right)
        rl.setContentsMargins(20, 18, 20, 16)
        self.qr_preview = QrPreview()
        rl.addWidget(self.qr_preview, 1)
        splitter.addWidget(right)
        splitter.setStretchFactor(0, 4)
        splitter.setStretchFactor(1, 5)
        root.addWidget(splitter, 1)

        cust_panel = QWidget()
        cust_panel.setObjectName("customPanel")
        cust_panel.setFixedWidth(300)
        cpl = QVBoxLayout(cust_panel)
        cpl.setContentsMargins(0, 0, 0, 0)
        self.customizer = QrCustomizerPanel()
        cpl.addWidget(self.customizer, 1)
        root.addWidget(cust_panel)

        # La barre latérale est créée en dernier (ordre de tabulation :
        # contenu -> aperçu -> personnalisation -> dossier) puis placée à gauche.
        root.insertWidget(0, self._build_sidebar())

        self.setStatusBar(QStatusBar())

    def _build_sidebar(self):
        sidebar = QWidget()
        sidebar.setObjectName("sidebar")
        sidebar.setFixedWidth(190)
        layout = QVBoxLayout(sidebar)
        layout.setContentsMargins(16, 20, 16, 16)
        layout.setSpacing(8)

        title = QLabel("QR Maker")
        title.setObjectName("appTitle")
        layout.addWidget(title)
        subtitle = QLabel("Générateur de QR codes")
        subtitle.setObjectName("appSubtitle")
        layout.addWidget(subtitle)

        layout.addSpacing(10)
        div = QFrame()
        div.setObjectName("divider")
        div.setFrameShape(QFrame.Shape.HLine)
        div.setFixedHeight(1)
        layout.addWidget(div)
        layout.addSpacing(6)

        lbl = QLabel("DOSSIER DE TRAVAIL")
        lbl.setObjectName("sectionTitle")
        layout.addWidget(lbl)

        self.folder_btn = QPushButton("Choisir un dossier…")
        self.folder_btn.setObjectName("folderBtn")
        self.folder_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.folder_btn.setToolTip(
            "Les PNG sont enregistrés dans ce dossier d'un clic (Ctrl+S) et les fichiers .txt "
            "qui y sont déposés sont chargés automatiquement.")
        self.folder_btn.clicked.connect(self._pick_folder)
        layout.addWidget(self.folder_btn)

        self.folder_clear_btn = QPushButton("Retirer le dossier")
        self.folder_clear_btn.setObjectName("linkBtn")
        self.folder_clear_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.folder_clear_btn.clicked.connect(self._clear_folder)
        self.folder_clear_btn.setVisible(False)
        layout.addWidget(self.folder_clear_btn)

        self.watcher_status = QLabel("Surveillance inactive")
        self.watcher_status.setObjectName("watchOff")
        layout.addWidget(self.watcher_status)

        help_lbl = QLabel("Avec un dossier choisi : Ctrl+S enregistre directement dedans, "
                          "et un fichier .txt déposé dedans remplit le QR code.")
        help_lbl.setObjectName("hint")
        help_lbl.setWordWrap(True)
        layout.addWidget(help_lbl)

        layout.addStretch()
        ver = QLabel(f"v{APP_VERSION} · PyQt6")
        ver.setObjectName("hint")
        layout.addWidget(ver)
        return sidebar

    def _setup_actions(self):
        def act(text, shortcut, slot):
            a = QAction(text, self)
            if shortcut:
                a.setShortcut(QKeySequence(shortcut))
            a.triggered.connect(slot)
            return a

        self.act_save = act("Enregistrer le PNG", "Ctrl+S", lambda: self.qr_preview.save_png())
        self.act_save_as = act("Enregistrer sous…", "Ctrl+Shift+S", lambda: self.qr_preview.save_png(True))
        self.act_copy = act("Copier l'image", "Ctrl+C", self._copy)
        self.act_copy2 = act("Copier l'image (secours)", "Ctrl+Shift+C", self._copy)
        self.act_folder = act("Choisir un dossier de travail…", "Ctrl+O", self._pick_folder)
        self.act_logo = act("Choisir un logo…", "Ctrl+L", self.customizer._pick_logo)
        act_quit = act("Quitter", "Ctrl+Q", self.close)
        act_about = act("À propos de QR Maker", "", self._about)

        mb = self.menuBar()
        m_file = mb.addMenu("&Fichier")
        for a in (self.act_save, self.act_save_as, self.act_copy, None, self.act_folder, self.act_logo, None, act_quit):
            m_file.addSeparator() if a is None else m_file.addAction(a)
        m_help = mb.addMenu("&Aide")
        m_help.addAction(act_about)
        # Ctrl+Shift+C reste actif sans apparaître dans le menu (évite le doublon)
        self.addAction(self.act_copy2)

    def _connect_signals(self):
        self.qr_input.qr_string_changed.connect(self._on_qr_string_changed)
        self.customizer.options_changed.connect(self._on_customizer_changed)
        self.customizer.message.connect(self._status)
        self.qr_preview.message.connect(self._status)
        self._watcher = FolderWatcher(self)
        self._watcher.qr_string_detected.connect(self._on_file_detected)
        self._watcher.error.connect(self._status)

    # ── helpers ──────────────────────────────────────────────────────────────

    def _fit_to_screen(self):
        screen = self.screen().availableGeometry() if self.screen() else None
        w, h = 1280, 780
        if screen:
            w, h = min(w, screen.width() - 40), min(h, screen.height() - 60)
            self.setMinimumSize(min(1140, w), min(660, h))
        self.resize(w, h)

    def _select_all_in_focus(self):
        w = QApplication.focusWidget()
        if w is not None and hasattr(w, "selectAll"):
            w.selectAll()

    def _status(self, text: str):
        self.statusBar().showMessage(text, 8000)

    def _copy(self):
        self.qr_preview.copy_image()

    def _about(self):
        QMessageBox.about(
            self, "À propos de QR Maker",
            f"<b>QR Maker</b> v{APP_VERSION}<br>Générateur de QR codes multiformat (PyQt6).<br><br>"
            "Raccourcis : Ctrl+S enregistrer · Ctrl+Maj+S enregistrer sous · "
            "Ctrl+C copier l'image · Ctrl+O dossier · Ctrl+L logo.<br>"
            "Astuce : glissez une image sur la fenêtre pour l'utiliser comme logo.")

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
        folder = QFileDialog.getExistingDirectory(
            self, "Choisir le dossier de travail", self._folder or os.path.expanduser("~"))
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
            name = fm.elidedText(self._folder, Qt.TextElideMode.ElideMiddle, 140)
            self.folder_btn.setText(name)
            self.folder_btn.setToolTip(self._folder)
        else:
            self.folder_btn.setText("Choisir un dossier…")
        self.folder_clear_btn.setVisible(bool(self._folder))
        self.watcher_status.setText("Surveillance active" if watching else "Surveillance inactive")
        self.watcher_status.setObjectName("watchOn" if watching else "watchOff")
        self.watcher_status.style().unpolish(self.watcher_status)
        self.watcher_status.style().polish(self.watcher_status)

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
        else:
            event.ignore()

    def dropEvent(self, event):
        path = self._dropped_image(event)
        if path:
            event.acceptProposedAction()
            self.customizer.set_logo(path)

    def closeEvent(self, event):
        self._watcher.stop()
        super().closeEvent(event)
