"""Thème sombre unique pour toute l'application (QSS) + accès aux ressources."""
import os
import sys

BG = "#16181d"
PANEL = "#1c1f26"
SIDE = "#121419"
FIELD = "#232731"
BORDER = "#2e323d"
TEXT = "#e6e8ee"
MUTED = "#8d93a5"
ACCENT = "#4c6fff"
ACCENT_HI = "#6784ff"
ACCENT_LO = "#3a58e0"
WARN = "#f0b429"
ERR = "#ff7a7a"
OK = "#4cc38a"


def resource_path(*parts: str) -> str:
    """Chemin d'une ressource, y compris dans un exécutable PyInstaller."""
    base = getattr(sys, "_MEIPASS", os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    return os.path.join(base, *parts)


def _url(name: str) -> str:
    return resource_path("assets", name).replace("\\", "/")


def stylesheet() -> str:
    return f"""
* {{ outline: none; }}
QMainWindow, QWidget {{
    background-color: {BG};
    color: {TEXT};
    font-family: "Segoe UI", "Inter", Helvetica, Arial, sans-serif;
    font-size: 13px;
}}
QWidget#sidebar {{ background-color: {SIDE}; border-right: 1px solid {BORDER}; }}
QWidget#sidebar QLabel, QWidget#customPanel QLabel, QWidget#customPanel QCheckBox {{ background: transparent; }}
QWidget#customPanel {{ background-color: {PANEL}; border-left: 1px solid {BORDER}; }}
QWidget#customPanel QWidget#panelBg {{ background-color: {PANEL}; }}
QWidget#customPanel QGroupBox {{ background-color: {PANEL}; }}
QToolTip {{
    background-color: {FIELD}; color: {TEXT};
    border: 1px solid {BORDER}; padding: 4px 6px;
}}

QLabel#appTitle {{ font-size: 20px; font-weight: 700; color: #ffffff; }}
QLabel#appSubtitle {{ font-size: 12px; color: {MUTED}; }}
QLabel#sectionTitle {{ font-size: 11px; font-weight: 700; color: {MUTED}; }}
QLabel#hint {{ color: {MUTED}; font-size: 12px; }}
QLabel#errorText {{ color: {ERR}; font-size: 12px; }}
QLabel#warnText {{ color: {WARN}; font-size: 12px; }}
QLabel#infoText {{ color: {MUTED}; font-size: 12px; }}
QLabel#watchOn {{ color: {OK}; font-size: 12px; font-weight: 600; }}
QLabel#watchOff {{ color: {MUTED}; font-size: 12px; }}
QLabel#previewCard {{
    background-color: {PANEL}; border: 1px solid {BORDER}; border-radius: 12px;
    color: {MUTED}; font-size: 14px; padding: 16px;
}}
QLabel#logoPreview {{
    background-color: {FIELD}; border: 1px dashed #4a5060; border-radius: 8px; color: {MUTED};
}}
QLabel#logoPreview[hasLogo="true"] {{ border: 1px solid {BORDER}; }}
QLabel#logoPreview[dragOver="true"] {{ border-color: {ACCENT}; }}

QSplitter::handle {{ background-color: {BORDER}; }}
QFrame#divider {{ background-color: {BORDER}; max-height: 1px; border: none; }}

QGroupBox {{
    border: 1px solid {BORDER}; border-radius: 10px;
    margin-top: 14px; padding: 14px 10px 10px 10px;
}}
QGroupBox::title {{
    subcontrol-origin: margin; subcontrol-position: top left;
    left: 12px; padding: 0 6px; color: {MUTED};
    font-size: 11px; font-weight: 700;
}}

QComboBox {{
    background-color: {FIELD}; border: 1px solid {BORDER}; border-radius: 6px;
    padding: 4px 10px; color: {TEXT}; min-height: 26px;
}}
QComboBox:hover {{ border-color: #444a5a; }}
QComboBox:focus {{ border-color: {ACCENT}; }}
QComboBox::drop-down {{ border: none; width: 24px; subcontrol-origin: padding; subcontrol-position: center right; }}
QComboBox::down-arrow {{ image: url({_url("arrow_down.png")}); width: 12px; height: 12px; }}
QComboBox QAbstractItemView {{
    background-color: {FIELD}; border: 1px solid {BORDER}; outline: none;
    selection-background-color: {ACCENT}; selection-color: white; padding: 2px;
}}

QLineEdit, QTextEdit, QPlainTextEdit, QSpinBox, QDoubleSpinBox {{
    background-color: {FIELD}; border: 1px solid {BORDER}; border-radius: 6px;
    padding: 4px 8px; color: {TEXT}; min-height: 26px;
    selection-background-color: {ACCENT}; selection-color: white;
}}
QTextEdit, QPlainTextEdit {{ min-height: 0; padding: 6px 8px; }}
QLineEdit:hover, QTextEdit:hover, QPlainTextEdit:hover, QSpinBox:hover, QDoubleSpinBox:hover {{ border-color: #444a5a; }}
QLineEdit:focus, QTextEdit:focus, QPlainTextEdit:focus, QSpinBox:focus, QDoubleSpinBox:focus {{ border-color: {ACCENT}; }}
QLineEdit[invalid="true"], QTextEdit[invalid="true"] {{ border-color: {ERR}; }}

QSlider::groove:horizontal {{ background: #2b2f3a; height: 4px; border-radius: 2px; }}
QSlider::sub-page:horizontal {{ background: {ACCENT}; border-radius: 2px; }}
QSlider::handle:horizontal {{
    background: #ffffff; border: 2px solid {ACCENT};
    width: 12px; height: 12px; margin: -7px 0; border-radius: 8px;
}}
QSlider::handle:horizontal:hover {{ background: #dfe5ff; }}

QPushButton {{
    background-color: {FIELD}; border: 1px solid {BORDER}; border-radius: 6px;
    padding: 4px 14px; color: {TEXT}; min-height: 26px;
}}
QPushButton:hover {{ background-color: #2b303c; border-color: #444a5a; }}
QPushButton:pressed {{ background-color: #1d2028; }}
QPushButton:focus {{ border-color: {ACCENT}; }}
QPushButton:disabled {{ color: #5d6272; background-color: #1b1e25; border-color: #262932; }}
QPushButton#primaryBtn {{
    background-color: {ACCENT}; border: 1px solid {ACCENT}; color: #ffffff;
    font-weight: 600; min-height: 34px; padding: 6px 18px; border-radius: 8px;
}}
QPushButton#primaryBtn:hover {{ background-color: {ACCENT_HI}; border-color: {ACCENT_HI}; }}
QPushButton#primaryBtn:pressed {{ background-color: {ACCENT_LO}; }}
QPushButton#primaryBtn:disabled {{ background-color: #2a3358; border-color: #2a3358; color: #7d86ad; }}
QPushButton#secondaryBtn {{ min-height: 34px; padding: 6px 18px; border-radius: 8px; }}
QPushButton#folderBtn {{ text-align: left; padding: 8px 10px; border: 1px dashed #4a5060; background-color: {SIDE}; }}
QPushButton#folderBtn:hover {{ border-color: {ACCENT}; background-color: #181b22; }}
QPushButton#linkBtn {{
    background: transparent; border: none; color: {MUTED};
    min-height: 20px; padding: 2px 4px; text-decoration: underline;
}}
QPushButton#linkBtn:hover {{ color: {TEXT}; background: transparent; }}
QPushButton#linkBtn:disabled {{ color: #4b4f5c; background: transparent; }}

QCheckBox {{ spacing: 8px; }}
QCheckBox::indicator {{
    width: 16px; height: 16px; border: 1px solid #4a5060; border-radius: 4px; background: {FIELD};
}}
QCheckBox::indicator:hover {{ border-color: {ACCENT}; }}
QCheckBox::indicator:checked {{
    background-color: {ACCENT}; border-color: {ACCENT}; image: url({_url("check.png")});
}}

QScrollArea {{ border: none; background: transparent; }}
QScrollBar:vertical {{ background: transparent; width: 10px; margin: 2px; }}
QScrollBar::handle:vertical {{ background: #3a3f4d; border-radius: 3px; min-height: 30px; }}
QScrollBar::handle:vertical:hover {{ background: #4a5062; }}
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{ height: 0; }}
QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical {{ background: transparent; }}
QScrollBar:horizontal {{ height: 0; }}

QStatusBar {{ background-color: {SIDE}; color: {MUTED}; font-size: 12px; border-top: 1px solid {BORDER}; }}
QStatusBar::item {{ border: none; }}
QMenuBar {{ background-color: {SIDE}; color: {TEXT}; border-bottom: 1px solid {BORDER}; padding: 2px 4px; }}
QMenuBar::item {{ background: transparent; padding: 4px 10px; border-radius: 4px; }}
QMenuBar::item:selected {{ background-color: {FIELD}; }}
QMenu {{ background-color: {FIELD}; border: 1px solid {BORDER}; padding: 4px; }}
QMenu::item {{ padding: 6px 28px 6px 14px; border-radius: 4px; }}
QMenu::item:selected {{ background-color: {ACCENT}; color: white; }}
QMenu::item:disabled {{ color: #5d6272; }}
QMenu::separator {{ height: 1px; background: {BORDER}; margin: 4px 8px; }}
QMessageBox {{ background-color: {BG}; }}
"""
