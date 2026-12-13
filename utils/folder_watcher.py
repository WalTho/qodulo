"""Surveillance de dossier : charge le contenu des fichiers .txt qui y sont déposés."""

import os
from PyQt6.QtCore import QObject, pyqtSignal, QTimer
from watchdog.observers import Observer
from watchdog.events import FileSystemEventHandler

MAX_BYTES = 64 * 1024  # un QR code ne dépasse de toute façon pas ~3 Ko


class _Handler(FileSystemEventHandler):
    """Tourne dans le thread de watchdog : ne touche à aucun objet Qt,
    émet seulement un signal (livré dans le thread GUI)."""

    def __init__(self, emit_path):
        super().__init__()
        self._emit = emit_path

    def _check(self, path):
        if path and str(path).lower().endswith(".txt"):
            self._emit(str(path))

    def on_created(self, event):
        if not event.is_directory:
            self._check(event.src_path)

    def on_moved(self, event):  # fichier déposé via un renommage / déplacement
        if not event.is_directory:
            self._check(event.dest_path)


class FolderWatcher(QObject):
    qr_string_detected = pyqtSignal(str, str)   # (contenu brut, nom du fichier)
    error = pyqtSignal(str)
    _path_seen = pyqtSignal(str)  # interne : thread watchdog -> thread GUI

    def __init__(self, parent=None):
        super().__init__(parent)
        self._observer = None
        self._folder = None
        self._path_seen.connect(self._on_path)

    @property
    def folder(self):
        return self._folder

    def set_folder(self, folder_path: str):
        self.stop()
        self._folder = folder_path
        try:
            observer = Observer()
            observer.schedule(_Handler(self._path_seen.emit), folder_path, recursive=False)
            observer.start()
        except Exception as exc:
            self._folder = None
            self.error.emit(f"Surveillance impossible sur ce dossier : {exc}")
            return False
        self._observer = observer
        return True

    def _on_path(self, path: str):
        # Laisse l'application qui écrit finir le fichier, puis lit (3 essais).
        QTimer.singleShot(250, lambda: self._read_file(path, 3))

    def _read_file(self, path: str, tries: int):
        try:
            if os.path.getsize(path) > MAX_BYTES:
                self.error.emit(f"{os.path.basename(path)} ignoré : fichier trop volumineux.")
                return
            with open(path, "rb") as f:
                raw = f.read()
        except OSError:
            if tries > 1:
                QTimer.singleShot(300, lambda: self._read_file(path, tries - 1))
            else:
                self.error.emit(f"Lecture impossible : {os.path.basename(path)}")
            return
        try:
            content = raw.decode("utf-8-sig")
        except UnicodeDecodeError:
            content = raw.decode("latin-1")
        content = content.strip()
        if content:
            self.qr_string_detected.emit(content, os.path.basename(path))

    def stop(self):
        observer, self._observer = self._observer, None
        self._folder = None
        if observer:
            observer.stop()
            observer.join(timeout=2)
