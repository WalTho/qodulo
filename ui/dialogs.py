"""Boîtes de dialogue de fichiers de QR Maker.

Les dialogues natifs de Windows ignorent le thème de l'application ; on utilise donc le dialogue Qt
(`DontUseNativeDialog`) habillé avec les couleurs du thème courant (clair et sombre), en gardant :
barre latérale (raccourcis), filtres, dossier de départ, confirmation avant d'écraser un fichier.
"""

import os
from PyQt6.QtWidgets import QFileDialog, QMessageBox, QToolButton, QSplitter, QTreeView, QHeaderView, QAbstractItemView
from PyQt6.QtCore import QStandardPaths, QUrl, QDir, Qt, QSize
from PyQt6.QtGui import QIcon

from ui import theme
from ui.theme import stylesheet


def dialog_stylesheet() -> str:
    t = theme.T
    return stylesheet() + f"""
QFileDialog {{ background-color: {t['ground']}; }}
QFileDialog QLabel {{ color: {t['ink']}; }}
QFileDialog QListView, QFileDialog QTreeView {{
    background-color: {t['field']}; color: {t['ink']}; border: 1px solid {t['border']};
    border-radius: 10px; padding: 4px; selection-background-color: {t['accent']};
    selection-color: {t['accent_text']}; alternate-background-color: {t['field']};
}}
QFileDialog QListView::item, QFileDialog QTreeView::item {{ padding: 4px 6px; border-radius: 6px; min-height: 22px; }}
QFileDialog QListView::item:hover, QFileDialog QTreeView::item:hover {{ background-color: {t['accent_soft']}; color: {t['ink']}; }}
QFileDialog QListView::item:selected, QFileDialog QTreeView::item:selected {{
    background-color: {t['accent']}; color: {t['accent_text']};
}}
QFileDialog QHeaderView::section {{
    background-color: {t['ground']}; color: {t['muted']}; border: none;
    border-bottom: 1px solid {t['border']}; padding: 5px 8px; font-weight: 600;
}}
QFileDialog QLineEdit, QFileDialog QComboBox {{
    background-color: {t['field']}; color: {t['ink']}; border: 1px solid {t['edge']};
    border-radius: 10px; padding: 6px 10px; min-height: 22px; selection-background-color: {t['accent']};
    selection-color: {t['accent_text']};
}}
QFileDialog QLineEdit:focus, QFileDialog QComboBox:focus {{ border: 2px solid {t['accent']}; padding: 5px 9px; }}
QFileDialog QComboBox QAbstractItemView {{
    background-color: {t['field']}; color: {t['ink']}; border: 1px solid {t['border_hi']};
    selection-background-color: {t['accent']}; selection-color: {t['accent_text']}; outline: none;
}}
QFileDialog QToolButton {{
    background: transparent; border: 1px solid transparent; border-radius: 9px; padding: 4px; color: {t['ink']};
}}
QFileDialog QToolButton:hover {{ background-color: {t['accent_soft']}; }}
QFileDialog QToolButton:checked {{ background-color: {t['accent_soft']}; border-color: {t['border_hi']}; }}
QFileDialog QToolButton:focus {{ border: 2px solid {t['accent']}; padding: 3px; }}
QFileDialog QPushButton {{
    background-color: {t['field']}; color: {t['ink']}; border: 1px solid {t['edge']};
    border-radius: 12px; padding: 7px 18px; min-height: 22px; font-weight: 600;
}}
QFileDialog QPushButton:hover {{ background-color: {t['accent_soft']}; }}
QFileDialog QPushButton:default {{ background-color: {t['sun']}; color: {t['sun_text']}; border-color: {t['sun_lo']}; }}
QFileDialog QPushButton:default:hover {{ background-color: {t['sun_hi']}; }}
QFileDialog QPushButton:focus {{ border: 2px solid {t['accent']}; padding: 6px 17px; }}
QFileDialog QSplitter::handle {{ background: transparent; }}
"""


def _sidebar_urls(extra: str = ""):
    paths = []
    if extra and os.path.isdir(extra):
        paths.append(extra)
    for loc in (QStandardPaths.StandardLocation.HomeLocation, QStandardPaths.StandardLocation.DesktopLocation,
                QStandardPaths.StandardLocation.DocumentsLocation, QStandardPaths.StandardLocation.PicturesLocation,
                QStandardPaths.StandardLocation.DownloadLocation):
        p = QStandardPaths.writableLocation(loc)
        if p and os.path.isdir(p) and p not in paths:
            paths.append(p)
    urls = [QUrl.fromLocalFile(p) for p in paths]
    urls += [QUrl.fromLocalFile(d.absoluteFilePath()) for d in QDir.drives()]
    return urls


_TOOL_ICONS = {"backButton": "arrow_left", "forwardButton": "arrow_right", "toParentButton": "arrow_up",
               "newFolderButton": "folder_plus", "listModeButton": "view_list", "detailModeButton": "view_detail"}


def _theme_toolbar(dlg: QFileDialog):
    """Icônes de la barre d'outils redessinées dans les couleurs du thème (lisibles en clair et en sombre),
    barre latérale lisible, colonnes de la liste dimensionnées."""
    for b in dlg.findChildren(QToolButton):
        name = _TOOL_ICONS.get(b.objectName())
        if name:
            b.setIcon(theme.make_icon(name, theme.T["ink"], 18, disabled_color=theme.T["faint"]))
            b.setIconSize(QSize(18, 18))
            b.setFixedSize(34, 34)
    sp = dlg.findChild(QSplitter)
    if sp:
        sp.setChildrenCollapsible(False)
        sp.setSizes([190, 590])
    tree = dlg.findChild(QTreeView, "treeView")
    if tree:
        h = tree.header()
        h.setStretchLastSection(False)
        h.setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        for i, wd in ((1, 80), (2, 110), (3, 150)):
            h.setSectionResizeMode(i, QHeaderView.ResizeMode.Interactive)
            h.resizeSection(i, wd)
    side = dlg.findChild(QAbstractItemView, "sidebar")
    if side:
        side.setIconSize(QSize(20, 20))


def _base(parent, title: str, directory: str, accept: str, work_dir: str = "") -> QFileDialog:
    dlg = QFileDialog(parent, title, directory if os.path.isdir(directory) or os.path.isfile(directory)
                      else os.path.dirname(directory) or os.path.expanduser("~"))
    dlg.setOption(QFileDialog.Option.DontUseNativeDialog, True)
    dlg.setViewMode(QFileDialog.ViewMode.Detail)
    dlg.setSidebarUrls(_sidebar_urls(work_dir))
    dlg.setLabelText(QFileDialog.DialogLabel.Accept, accept)
    dlg.setLabelText(QFileDialog.DialogLabel.Reject, "Annuler")
    dlg.setLabelText(QFileDialog.DialogLabel.FileName, "Nom du fichier :")
    dlg.setLabelText(QFileDialog.DialogLabel.LookIn, "Dossier :")
    dlg.setLabelText(QFileDialog.DialogLabel.FileType, "Type :")
    dlg.setStyleSheet(dialog_stylesheet())
    _theme_toolbar(dlg)
    dlg.resize(780, 480)
    dlg.setMinimumSize(560, 380)
    dlg.setWindowModality(Qt.WindowModality.WindowModal if parent else Qt.WindowModality.ApplicationModal)
    return dlg


def build_save_dialog(parent, directory: str, default_name: str, filters: dict, current: str,
                      work_dir: str = "") -> QFileDialog:
    """filters : {"png": "Images PNG (*.png)", "svg": ...} ; `current` : clé du filtre initial."""
    dlg = _base(parent, "Enregistrer le QR code", directory, "Enregistrer", work_dir)
    dlg.setAcceptMode(QFileDialog.AcceptMode.AcceptSave)
    dlg.setFileMode(QFileDialog.FileMode.AnyFile)
    dlg.setOption(QFileDialog.Option.DontConfirmOverwrite, False)  # confirmation avant d'écraser
    dlg.setNameFilters(list(filters.values()))
    dlg.selectNameFilter(filters[current])
    dlg.setDefaultSuffix(current)
    by_filter = {v: k for k, v in filters.items()}

    def on_filter(name):
        key = by_filter.get(name, current)
        dlg.setDefaultSuffix(key)
        cur = dlg.selectedFiles()
        stem = os.path.splitext(os.path.basename(cur[0]))[0] if cur else os.path.splitext(default_name)[0]
        dlg.selectFile(stem + "." + key)  # le nom suit le filtre choisi

    dlg.filterSelected.connect(on_filter)
    dlg.selectFile(default_name)
    return dlg


def build_open_image_dialog(parent, directory: str, image_filter: str) -> QFileDialog:
    dlg = _base(parent, "Choisir un logo", directory or QStandardPaths.writableLocation(
        QStandardPaths.StandardLocation.PicturesLocation) or os.path.expanduser("~"), "Ouvrir")
    dlg.setAcceptMode(QFileDialog.AcceptMode.AcceptOpen)
    dlg.setFileMode(QFileDialog.FileMode.ExistingFile)
    dlg.setNameFilters([image_filter, "Tous les fichiers (*)"])
    return dlg


def build_folder_dialog(parent, directory: str) -> QFileDialog:
    dlg = _base(parent, "Choisir le dossier de travail", directory or os.path.expanduser("~"), "Choisir ce dossier")
    dlg.setAcceptMode(QFileDialog.AcceptMode.AcceptOpen)
    dlg.setFileMode(QFileDialog.FileMode.Directory)
    dlg.setOption(QFileDialog.Option.ShowDirsOnly, True)
    dlg.setLabelText(QFileDialog.DialogLabel.FileName, "Nom du dossier :")
    return dlg


def _run(dlg: QFileDialog) -> str:
    if dlg.exec() == QFileDialog.DialogCode.Accepted and dlg.selectedFiles():
        return dlg.selectedFiles()[0]
    return ""


def save_file(parent, directory, default_name, filters: dict, current: str, work_dir: str = ""):
    """Renvoie (chemin, clé de format) ou ("", current). Ne remplace jamais un fichier sans confirmation."""
    dlg = build_save_dialog(parent, directory, default_name, filters, current, work_dir)
    while True:
        path = _run(dlg)
        if not path:
            return "", current
        by_filter = {v: k for k, v in filters.items()}
        key = by_filter.get(dlg.selectedNameFilter(), current)
        low = path.lower()
        if low.endswith(".svg"):
            key = "svg"
        elif low.endswith(".png"):
            key = "png"
        else:
            path += "." + key
            if os.path.exists(path):  # extension ajoutée après coup : le dialogue n'a pas pu avertir
                r = QMessageBox.question(parent, "Remplacer le fichier ?",
                                         f"« {os.path.basename(path)} » existe déjà. Voulez-vous le remplacer ?")
                if r != QMessageBox.StandardButton.Yes:
                    continue
        return path, key


def open_image(parent, directory, image_filter: str) -> str:
    return _run(build_open_image_dialog(parent, directory, image_filter))


def choose_folder(parent, directory: str) -> str:
    return _run(build_folder_dialog(parent, directory))
