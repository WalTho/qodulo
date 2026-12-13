"""Identité visuelle : palettes clair (prune) / sombre vert encre / sombre graphite, polices embarquées,
icônes SVG dessinées, feuille de style Qt (QSS)."""
import math
import os
import sys

from PyQt6.QtCore import QObject, pyqtSignal, Qt, QByteArray, QSettings, QRect
from PyQt6.QtGui import QFontDatabase, QPixmap, QPainter, QIcon, QIconEngine, QColor


def resource_path(*parts: str) -> str:
    """Chemin d'une ressource, y compris dans un exécutable PyInstaller."""
    base = getattr(sys, "_MEIPASS", os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    return os.path.join(base, *parts)


# ── Palettes ─────────────────────────────────────────────────────────────────
# Le QR code reste noir sur blanc par défaut : la scène (prune) est faite pour le faire ressortir.
# Jetons communs aux thèmes sombres : ombres et voiles neutres, aucune teinte prune.
_DARK_COMMON = dict(
    shadow=(0, 0, 0), scrim=(0, 0, 0, 150), drawer_shadow=(0, 0, 0, 150),
    toast_icon="#10110f", toast_ok="#7fd1a4", toast_err="#f2a79c",
    stage_err_text="#ffc2bc", stage_warn_text="#f0dca6", stage_err_tint="#ff8a80", stage_warn_tint="#e0b95a",
    brand_dots="#0a110f", swatch_check="#14110f",
)
LIGHT = dict(
    name="light",
    label="Clair",
    shadow=(8, 0, 16), scrim=(14, 4, 22, 120), drawer_shadow=(20, 6, 30, 90),
    toast_icon="#2B1836", toast_ok="#5FD3A1", toast_err="#FF8A80",
    stage_err_text="#FFC2BC", stage_warn_text="#FFDF8F", stage_err_tint="#FF8A80", stage_warn_tint="#FFC43D",
    brand_dots="#FFC43D", swatch_check="#2B1836",
    ground="#FBF6F3",       # fond de fenêtre : blanc chaud, légèrement rosé
    panel="#FFFFFF",        # panneau de personnalisation
    field="#FFFFFF",
    field_hover="#FFF9F4",
    border="#E6D8D6",
    border_hi="#C9B3B8",
    ink="#2B1836",          # texte principal : prune presque noir
    muted="#6E5B78",        # texte secondaire (6:1 sur ground)
    faint="#A8969F",        # désactivé (exempt de contraste)
    placeholder="#7E6B8A",  # texte indicatif : 4.8:1 sur champ blanc
    edge="#9C8896",         # contour de champ : 3.3:1 (WCAG 1.4.11)
    accent="#3A1D4D",       # prune : sélection, curseurs, focus
    accent_text="#FFFFFF",
    accent_soft="#EFE3F1",  # survol / fond doux
    track="#E9DDE0",
    sun="#FFC43D",          # souci : action principale
    sun_hi="#FFD266",
    sun_lo="#EFB01E",
    sun_text="#2B1836",
    ok="#1A7F55",
    err="#A4201A", err_bg="#FDE9E6",
    warn="#7A4B00", warn_bg="#FFF0CC",
    stage="#3A1D4D", stage_hi="#55306D", stage_lo="#2A1239",
    stage_text="#F8EEFA", stage_muted="#CDB6D6",
    toast_bg="#2B1836", toast_text="#FFF8F0",
)
VERT = dict(
    name="vert",
    label="Sombre vert encre",
    ground="#0a110f",       # noir vert encre
    panel="#0f1815",
    field="#141f1b",
    field_hover="#1a2823",
    border="#233229",
    border_hi="#3d4f46",
    ink="#ece6d8",          # os
    muted="#9aa39b",
    faint="#5f6b64",
    placeholder="#8d978f",
    edge="#5f7268",
    accent="#c9a45c",       # laiton : action principale
    accent_text="#0a110f",
    accent_soft="#1b2a24",
    track="#26372f",
    sun="#c9a45c",
    sun_hi="#d9b872",
    sun_lo="#a98a47",
    sun_text="#0a110f",
    ok="#7fd1a4",
    err="#f2b8ae", err_bg="#3a1f1c",
    warn="#e8cf94", warn_bg="#3a2f17",
    stage="#060a08", stage_hi="#101a16", stage_lo="#030504",
    stage_text="#ece6d8", stage_muted="#a3ada5",
    toast_bg="#ece6d8", toast_text="#0a110f",
    **_DARK_COMMON,
)
GRAPHITE = dict(
    name="graphite",
    label="Sombre graphite",
    ground="#1b1a18",
    panel="#232220",
    field="#2b2a27",
    field_hover="#33322e",
    border="#3b3a36",
    border_hi="#57554f",
    ink="#ece8e1",
    muted="#a39e95",
    faint="#6b675f",
    placeholder="#9a958c",
    edge="#7d7970",
    accent="#ffc233",       # souci conservé
    accent_text="#1b1a18",
    accent_soft="#34332f",
    track="#3f3e39",
    sun="#ffc233",
    sun_hi="#ffd466",
    sun_lo="#e6a91a",
    sun_text="#1b1a18",
    ok="#86d6a6",
    err="#ffb4a8", err_bg="#43231f",
    warn="#ffd77a", warn_bg="#3f3317",
    stage="#121110", stage_hi="#1f1e1b", stage_lo="#0a0a09",
    stage_text="#ece8e1", stage_muted="#aaa59c",
    toast_bg="#ece8e1", toast_text="#1b1a18",
    **_DARK_COMMON,
)
DARK = VERT  # alias historique
THEMES = {"light": LIGHT, "vert": VERT, "graphite": GRAPHITE}
THEME_ORDER = ("light", "vert", "graphite")
THEME_LABELS = {"light": "Clair", "vert": "Sombre vert encre", "graphite": "Sombre graphite"}

T: dict = dict(LIGHT)  # thème courant (modifié en place)


class _Hub(QObject):
    changed = pyqtSignal()


hub = _Hub()


def set_theme(name: str, persist: bool = False):
    """Applique un thème (light / vert / graphite) ; `persist=True` mémorise le choix explicite."""
    name = "vert" if name == "dark" else name
    if name not in THEMES:
        name = "light"
    T.clear()
    T.update(THEMES[name])
    if persist:
        settings().setValue("theme", name)
    hub.changed.emit()


def next_theme(name: str) -> str:
    """Clair -> vert encre -> graphite -> clair."""
    return THEME_ORDER[(THEME_ORDER.index(name) + 1) % len(THEME_ORDER)] if name in THEME_ORDER else "light"


# ── Préférences (QSettings) ──────────────────────────────────────────────────

def settings() -> QSettings:
    """Registre Windows par défaut ; QR_MAKER_CONFIG=<dossier> force un fichier .ini (tests)."""
    d = os.environ.get("QR_MAKER_CONFIG")
    if d:
        os.makedirs(d, exist_ok=True)
        return QSettings(os.path.join(d, "qr_maker.ini"), QSettings.Format.IniFormat)
    return QSettings("QRMaker", "QR Maker")


def saved_theme() -> str:
    v = settings().value("theme", "", type=str)
    v = "vert" if v == "dark" else v  # ancien réglage « sombre » (prune) -> vert encre
    return v if v in THEMES else ""


def os_theme() -> str:
    """Préférence claire / sombre du système (clair si inconnue)."""
    try:
        from PyQt6.QtGui import QGuiApplication
        if QGuiApplication.styleHints().colorScheme() == Qt.ColorScheme.Dark:
            return "vert"
    except Exception:
        pass
    return "light"


def initial_theme() -> str:
    """Choix mémorisé, sinon préférence du système au premier lancement."""
    return saved_theme() or os_theme()


def forget_theme_choice():
    """Reprend le suivi automatique du système."""
    settings().remove("theme")


def apply_palette():
    """QPalette de l'application : tout ce que la feuille de style ne couvre pas (dialogues, popups)
    suit aussi le thème."""
    from PyQt6.QtWidgets import QApplication
    from PyQt6.QtGui import QPalette
    app = QApplication.instance()
    if app is None:
        return
    t = T
    pal = QPalette()
    R = QPalette.ColorRole
    G = QPalette.ColorGroup
    for role, key in ((R.Window, "ground"), (R.WindowText, "ink"), (R.Base, "field"), (R.AlternateBase, "panel"),
                      (R.Text, "ink"), (R.Button, "field"), (R.ButtonText, "ink"), (R.ToolTipBase, "toast_bg"),
                      (R.ToolTipText, "toast_text"), (R.Highlight, "accent"), (R.HighlightedText, "accent_text"),
                      (R.PlaceholderText, "placeholder"), (R.Link, "accent"), (R.BrightText, "ink"),
                      (R.Light, "panel"), (R.Midlight, "field_hover"), (R.Mid, "border_hi"), (R.Dark, "muted"),
                      (R.Shadow, "stage_lo")):
        pal.setColor(role, QColor(t[key]))
    for role in (R.WindowText, R.Text, R.ButtonText):
        pal.setColor(G.Disabled, role, QColor(t["faint"]))
    app.setPalette(pal)


def is_dark() -> bool:
    return T["name"] != "light"


# ── Polices embarquées (OFL) ────────────────────────────────────────────────
UI_FONT = "Figtree"
DISPLAY_FONT = "Bricolage Grotesque"
_loaded = False
_FONT_FILES = ("Figtree-Variable.ttf", "BricolageGrotesque-Variable.ttf")


def load_fonts():
    """Charge les polices du dossier assets/fonts ; retombe sur les polices système sinon."""
    global UI_FONT, DISPLAY_FONT, _loaded
    if _loaded:
        return
    _loaded = True
    fams = []
    for f in _FONT_FILES:
        i = QFontDatabase.addApplicationFont(resource_path("assets", "fonts", f))
        fams.append(QFontDatabase.applicationFontFamilies(i)[0] if i >= 0 else None)
    UI_FONT = fams[0] or "Segoe UI"
    DISPLAY_FONT = fams[1] or UI_FONT
    from PyQt6.QtWidgets import QApplication
    from PyQt6.QtGui import QFont
    from PyQt6.QtWidgets import QProxyStyle, QStyle
    app = QApplication.instance()
    st = _UiStyle("Fusion")  # même rendu partout ; puces de mot de passe garanties dans la police
    app.setStyle(st)
    app._qrm_style = st  # garde une référence (Qt ne prend pas la propriété)
    _install_french(app)
    f = QFont(UI_FONT)
    f.setPixelSize(14)
    f.setHintingPreference(QFont.HintingPreference.PreferNoHinting)  # espacement régulier en haute densité
    QApplication.setFont(f)


from PyQt6.QtWidgets import QProxyStyle, QStyle  # noqa: E402


def _install_french(app):
    """Boutons et libellés standard de Qt (sélecteur de couleur, dialogues) en français, si disponibles."""
    from PyQt6.QtCore import QTranslator, QLibraryInfo
    app._qrm_tr = []
    for name in ("qtbase_fr", "qt_fr"):
        tr = QTranslator(app)
        if tr.load(name, QLibraryInfo.path(QLibraryInfo.LibraryPath.TranslationsPath)):
            app.installTranslator(tr)
            app._qrm_tr.append(tr)


class _UiStyle(QProxyStyle):
    """Fusion + puce U+2022 pour les mots de passe : Figtree ne contient pas U+25CF (puce par défaut),
    ce qui affichait des carrés."""
    def styleHint(self, hint, option=None, widget=None, returnData=None):
        if hint == QStyle.StyleHint.SH_LineEdit_PasswordCharacter:
            return 0x2022
        return super().styleHint(hint, option, widget, returnData)


# ── Icônes (SVG dessinées à la main, trait 1.8, 24 × 24) ────────────────────
_ICONS = {
    "url": '<path d="M10 14a4 4 0 0 0 5.7 0l3-3a4 4 0 0 0-5.7-5.7l-1 1"/><path d="M14 10a4 4 0 0 0-5.7 0l-3 3a4 4 0 0 0 5.7 5.7l1-1"/>',
    "tel": '<path d="M5 4h4l2 5-2.5 1.5a11 11 0 0 0 5 5L15 13l5 2v4a2 2 0 0 1-2 2A16 16 0 0 1 3 6a2 2 0 0 1 2-2z"/>',
    "sms": '<path d="M4 5h16a1 1 0 0 1 1 1v10a1 1 0 0 1-1 1H10l-4.5 3.5V17H4a1 1 0 0 1-1-1V6a1 1 0 0 1 1-1z"/><path d="M8 10h8M8 13h5"/>',
    "email": '<rect x="3" y="5" width="18" height="14" rx="2.5"/><path d="m3.5 7 8.5 6.5L20.5 7"/>',
    "vcard": '<rect x="3" y="4.5" width="18" height="15" rx="2.5"/><circle cx="9" cy="11" r="2.2"/><path d="M5.8 16.5c.6-1.6 1.8-2.4 3.2-2.4s2.6.8 3.2 2.4M15 10h3.5M15 13.5h3"/>',
    "wifi": '<path d="M2.5 9.5a14 14 0 0 1 19 0M5.5 13a9.5 9.5 0 0 1 13 0M8.6 16.4a5 5 0 0 1 6.8 0"/><circle cx="12" cy="19.5" r="1.1" fill="{c}"/>',
    "gps": '<path d="M12 21s-6.5-5.6-6.5-11a6.5 6.5 0 0 1 13 0c0 5.4-6.5 11-6.5 11z"/><circle cx="12" cy="10" r="2.4"/>',
    "event": '<rect x="3.5" y="5" width="17" height="15.5" rx="2.5"/><path d="M3.5 10h17M8 3v4M16 3v4"/>',
    "save": '<path d="M12 4v11m0 0-4.5-4.5M12 15l4.5-4.5M5 19.5h14"/>',
    "copy": '<rect x="8.5" y="8.5" width="11" height="11" rx="2.5"/><path d="M15.5 8.5V6.5a2 2 0 0 0-2-2h-7a2 2 0 0 0-2 2v7a2 2 0 0 0 2 2h2"/>',
    "image": '<rect x="3.5" y="4.5" width="17" height="15" rx="3"/><circle cx="9" cy="10" r="1.7"/><path d="m4 17 4.5-4.5 3 3 3-3L20 18"/>',
    "sun": '<circle cx="12" cy="12" r="4"/><path d="M12 2.5v2.2M12 19.3v2.2M2.5 12h2.2M19.3 12h2.2M5.3 5.3l1.6 1.6M17.1 17.1l1.6 1.6M5.3 18.7l1.6-1.6M17.1 6.9l1.6-1.6"/>',
    "moon": '<path d="M20 14.5A8 8 0 0 1 9.5 4 8 8 0 1 0 20 14.5z"/>',
    "folder": '<path d="M3.5 7.5a2 2 0 0 1 2-2H10l2 2.5h6.5a2 2 0 0 1 2 2v8a2 2 0 0 1-2 2h-13a2 2 0 0 1-2-2z"/>',
    "arrow_left": '<path d="M19 12H5m0 0 6-6m-6 6 6 6"/>',
    "arrow_right": '<path d="M5 12h14m0 0-6-6m6 6-6 6"/>',
    "arrow_up": '<path d="M12 19V5m0 0-6 6m6-6 6 6"/>',
    "folder_plus": '<path d="M3.5 7.5a2 2 0 0 1 2-2H10l2 2.5h6.5a2 2 0 0 1 2 2v8a2 2 0 0 1-2 2h-13a2 2 0 0 1-2-2z"/><path d="M12 11.5v5M9.5 14h5"/>',
    "view_list": '<path d="M9 7h11M9 12h11M9 17h11"/><path d="M4.5 7h.1M4.5 12h.1M4.5 17h.1" stroke-width="2.6"/>',
    "view_detail": '<rect x="3.5" y="4.5" width="17" height="15" rx="2.5"/><path d="M3.5 9.5h17M10 9.5v10"/>',
    "check": '<path d="m5 12.5 4.5 4.5L19 7.5"/>',
    "alert": '<path d="M12 3.5 2.8 19.5h18.4z"/><path d="M12 10v4.5M12 17.2v.1"/>',
    "info": '<circle cx="12" cy="12" r="9"/><path d="M12 11v5.5M12 7.8v.1"/>',
    "x": '<path d="M6 6l12 12M18 6 6 18"/>',
    "sliders": '<path d="M4 7h9M17 7h3M4 17h3M11 17h9"/><circle cx="15" cy="7" r="2"/><circle cx="9" cy="17" r="2"/>',
    "chevron": '<path d="m6 9.5 6 6 6-6"/>',
    "reset": '<path d="M4 12a8 8 0 1 0 2.5-5.8M4 4v4.5h4.5"/>',
    "plus": '<path d="M12 5v14M5 12h14"/>',
    "eraser": '<path d="m7 20 12-12-4-4L3 16l3.5 4H20M10 20 4.5 14.5"/>',
}
# Icône de l appli (fixe, indépendante du thème) : tuile, motif, points
APP_ICON_COLORS = ("#3A1D4D", "#FFFFFF", "#FFC43D")
_cache: dict = {}
_renderers: dict = {}


def _renderer(name: str, color: str, width: float):
    key = (name, color, width)
    r = _renderers.get(key)
    if r is None:
        from PyQt6.QtSvg import QSvgRenderer
        body = _ICONS[name].replace("{c}", color)
        svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="{color}" '
               f'stroke-width="{width}" stroke-linecap="round" stroke-linejoin="round">{body}</svg>')
        r = QSvgRenderer(QByteArray(svg.encode("utf-8")))
        _renderers[key] = r
    return r


def draw_icon(p: QPainter, name: str, color: str, rect, width: float = 1.8):
    """Dessine l'icône en vectoriel directement dans le painter (donc à la résolution réelle de l'écran,
    quel que soit le devicePixelRatio), lissée. rect : QRectF/QRect en pixels logiques."""
    from PyQt6.QtCore import QRectF
    p.save()
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
    _renderer(name, color, width).render(p, QRectF(rect))
    p.restore()


def screen_dpr() -> float:
    """Plus grand devicePixelRatio parmi les écrans (1.0 si aucun)."""
    from PyQt6.QtGui import QGuiApplication
    scr = QGuiApplication.screens()
    return max([s.devicePixelRatio() for s in scr] + [1.0])


def icon_pixmap(name: str, color: str, size: int = 20, dpr: float | None = None, width: float = 1.8) -> QPixmap:
    """Pixmap de size*dpr pixels physiques (dpr = écran le plus dense par défaut, jamais < 2 pour rester net
    si la fenêtre change d'écran), portant son devicePixelRatio. Préférer draw_icon() dans un paintEvent."""
    if dpr is None:
        dpr = max(2.0, float(math.ceil(screen_dpr())))
    key = (name, color, size, dpr, width)
    if key in _cache:
        return _cache[key]
    side = max(1, math.ceil(size * dpr))
    px = QPixmap(side, side)
    px.fill(Qt.GlobalColor.transparent)
    p = QPainter(px)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
    _renderer(name, color, width).render(p)
    p.end()
    px.setDevicePixelRatio(side / size)
    _cache[key] = px
    return px


class _VectorIconEngine(QIconEngine):
    """QIcon vectorielle : rend l'icône à la taille physique demandée (toutes densités)."""
    def __init__(self, name, color, disabled_color=None, width=1.8):
        super().__init__()
        self._a = (name, color, disabled_color, width)

    def clone(self):
        return _VectorIconEngine(*self._a)

    def paint(self, painter, rect, mode, state):
        name, color, dis, width = self._a
        col = (dis or color) if mode == QIcon.Mode.Disabled else color
        draw_icon(painter, name, col, rect, width)

    def pixmap(self, size, mode, state):
        px = QPixmap(max(1, size.width()), max(1, size.height()))
        px.fill(Qt.GlobalColor.transparent)
        p = QPainter(px)
        self.paint(p, QRect(0, 0, px.width(), px.height()), mode, state)
        p.end()
        return px


def make_icon(name: str, color: str, size: int = 20, disabled_color: str | None = None, width: float = 1.8) -> QIcon:
    return QIcon(_VectorIconEngine(name, color, disabled_color, width))


def with_alpha(color: str, a: float) -> QColor:
    c = QColor(color)
    c.setAlphaF(a)
    return c


def rgba(color: str, a: float) -> str:
    c = QColor(color)
    return f"rgba({c.red()},{c.green()},{c.blue()},{round(a * 255)})"


# ── Feuille de style ─────────────────────────────────────────────────────────

def stylesheet() -> str:
    t = T
    ui, disp = UI_FONT, DISPLAY_FONT
    return f"""
* {{ outline: none; }}
QMainWindow, QWidget#root, QWidget#left {{ background-color: {t['ground']}; }}
QWidget {{
    color: {t['ink']};
    font-family: "{ui}", "Segoe UI", sans-serif;
    font-size: 14px;
}}
QLabel, QCheckBox {{ background: transparent; }}
QToolTip {{
    background-color: {t['toast_bg']}; color: {t['toast_text']};
    border: none; padding: 6px 9px; font-size: 13px;
}}
QScrollArea, QScrollArea > QWidget > QWidget {{ background: transparent; border: none; }}
QWidget#formHolder, QWidget#typeForm {{ background: transparent; }}

/* ── titres ── */
QLabel#appTitle {{ font-family: "{ui}"; font-size: 24px; font-weight: 800; color: {t['ink']}; }}
QLabel#appSubtitle {{ font-size: 12px; color: {t['muted']}; }}
QLabel#heading {{ font-family: "{disp}"; font-size: 17px; font-weight: 600; color: {t['ink']}; }}
QLabel#sectionTitle {{ font-family: "{disp}"; font-size: 15px; font-weight: 600; color: {t['ink']}; }}
QLabel#hint, QLabel#infoText {{ color: {t['muted']}; font-size: 13px; }}
QLabel#fieldLabel, QWidget#typeForm QLabel {{ color: {t['muted']}; font-size: 13px; font-weight: 600; }}
QLabel#sliderLabel {{ color: {t['ink']}; font-size: 13px; font-weight: 500; }}
QLabel#watchOn {{ color: {t['ok']}; font-size: 13px; font-weight: 600; }}
QLabel#watchOff {{ color: {t['muted']}; font-size: 13px; }}
QLabel#stageInfo {{ color: {t['stage_muted']}; font-size: 13px; font-weight: 500; }}

QWidget#customPanel {{ background-color: {t['panel']}; border-left: 1px solid {t['border']}; }}
QWidget#customPanel QWidget#panelBg {{ background-color: {t['panel']}; }}
QFrame#divider {{ background-color: {t['border']}; max-height: 1px; border: none; }}

/* ── notices (erreur / avertissement / aide) ── */
QFrame#notice {{ background: transparent; border: none; border-radius: 12px; }}
QFrame#notice[kind="error"] {{ background-color: {t['err_bg']}; }}
QFrame#notice[kind="warn"] {{ background-color: {t['warn_bg']}; }}
QFrame#notice QLabel {{ font-size: 13px; }}
QFrame#notice[kind="error"] QLabel {{ color: {t['err']}; }}
QFrame#notice[kind="warn"] QLabel {{ color: {t['warn']}; }}
QFrame#notice[kind="hint"] QLabel {{ color: {t['muted']}; font-size: 13px; }}
QFrame#stageNotice {{ background: transparent; border-radius: 12px; }}
QFrame#stageNotice[kind="error"] {{ background-color: {rgba(t['stage_err_tint'], .18)}; }}
QFrame#stageNotice[kind="warn"] {{ background-color: {rgba(t['stage_warn_tint'], .16)}; }}
QFrame#stageNotice QLabel {{ font-size: 13px; }}
QFrame#stageNotice[kind="error"] QLabel {{ color: {t['stage_err_text']}; }}
QFrame#stageNotice[kind="warn"] QLabel {{ color: {t['stage_warn_text']}; }}

/* ── champs ── */
QLineEdit, QTextEdit, QPlainTextEdit, QSpinBox, QDoubleSpinBox {{
    background-color: {t['field']}; border: 1px solid {t['edge']}; border-radius: 10px;
    padding: 6px 11px; color: {t['ink']}; min-height: 22px;
    selection-background-color: {t['accent']}; selection-color: {t['accent_text']};
}}
QTextEdit, QPlainTextEdit {{ min-height: 0; padding: 8px 11px; }}
QLineEdit:hover, QTextEdit:hover, QPlainTextEdit:hover {{ border-color: {t['border_hi']}; background-color: {t['field_hover']}; }}
QLineEdit:focus, QTextEdit:focus, QPlainTextEdit:focus {{
    border: 2px solid {t['accent']}; padding: 5px 10px; background-color: {t['field']};
}}
QTextEdit:focus, QPlainTextEdit:focus {{ padding: 7px 10px; }}
QLineEdit:disabled {{ color: {t['faint']}; background-color: {t['accent_soft']}; border-color: {t['border']}; }}
QTextEdit:disabled, QPlainTextEdit:disabled {{ color: {t['faint']}; background-color: {t['accent_soft']}; }}
QSpinBox#valuePill, QDoubleSpinBox#valuePill {{
    background-color: {t['accent_soft']}; border: 1px solid transparent; border-radius: 9px;
    padding: 2px 8px; min-height: 20px; font-weight: 600; font-size: 13px;
}}
QSpinBox#valuePill:hover, QDoubleSpinBox#valuePill:hover {{ border-color: {t['border_hi']}; }}
QSpinBox#valuePill:focus, QDoubleSpinBox#valuePill:focus {{ border: 2px solid {t['accent']}; padding: 1px 7px; }}
QSpinBox#valuePill:disabled, QDoubleSpinBox#valuePill:disabled {{ color: {t['faint']}; }}

QComboBox {{
    background-color: {t['field']}; border: 1px solid {t['edge']}; border-radius: 10px;
    padding: 6px 34px 6px 11px; color: {t['ink']}; min-height: 22px;
}}
QComboBox:disabled {{ color: {t['faint']}; background-color: {t['accent_soft']}; border-color: {t['border']}; }}
QComboBox:hover {{ border-color: {t['border_hi']}; background-color: {t['field_hover']}; }}
QComboBox:focus, QComboBox:on {{ border: 2px solid {t['accent']}; padding: 5px 33px 5px 10px; }}
QComboBox::drop-down {{ border: none; width: 0px; }}
QComboBox::down-arrow {{ image: none; width: 0px; }}
QComboBox QAbstractItemView {{
    background-color: {t['field']}; color: {t['ink']}; border: 1px solid {t['border_hi']};
    outline: none; padding: 4px;
    selection-background-color: {t['accent']}; selection-color: {t['accent_text']};
}}
QComboBox QAbstractItemView::item {{ min-height: 28px; padding: 0 8px; border-radius: 6px; }}

/* ── curseurs ── */
QSlider {{ min-height: 28px; }}
QSlider::groove:horizontal {{ background: {t['track']}; height: 6px; border-radius: 3px; }}
QSlider::sub-page:horizontal {{ background: {t['accent']}; border-radius: 3px; }}
QSlider::handle:horizontal {{
    background: {t['panel']}; border: 3px solid {t['accent']};
    width: 14px; height: 14px; margin: -8px 0; border-radius: 10px;
}}
QSlider::handle:horizontal:hover {{ background: {t['accent_soft']}; }}
QSlider::handle:horizontal:pressed {{ background: {t['accent']}; }}
QSlider::handle:horizontal:focus {{ border-color: {t['accent']}; background: {t['sun']}; }}
QSlider::groove:horizontal:disabled {{ background: {t['track']}; }}
QSlider::sub-page:horizontal:disabled {{ background: {t['faint']}; }}
QSlider::handle:horizontal:disabled {{ border-color: {t['faint']}; background: {t['panel']}; }}

/* ── boutons ── */
QPushButton {{
    background-color: {t['field']}; border: 1px solid {t['border']}; border-radius: 10px;
    padding: 6px 14px; color: {t['ink']}; min-height: 22px; font-weight: 600;
}}
QPushButton:hover {{ background-color: {t['accent_soft']}; border-color: {t['border_hi']}; }}
QPushButton:pressed {{ background-color: {t['track']}; }}
QPushButton:focus {{ border: 2px solid {t['accent']}; padding: 5px 13px; }}
QPushButton:disabled {{ color: {t['faint']}; background-color: transparent; border-color: {t['border']}; }}
QPushButton#primaryBtn {{
    background-color: {t['sun']}; border: 1px solid {t['sun_lo']}; color: {t['sun_text']};
    font-size: 15px; font-weight: 700; min-height: 30px; padding: 8px 20px; border-radius: 14px;
}}
QPushButton#primaryBtn:hover {{ background-color: {t['sun_hi']}; }}
QPushButton#primaryBtn:pressed {{ background-color: {t['sun_lo']}; }}
QPushButton#primaryBtn:focus {{ border: 2px solid #FFFFFF; padding: 7px 19px; }}
QPushButton#primaryBtn:disabled {{ background-color: {rgba('#FFFFFF', .10)}; border-color: transparent; color: {t['stage_muted']}; }}
QPushButton#stageBtn {{
    background-color: {rgba('#FFFFFF', .10)}; border: 1px solid {rgba('#FFFFFF', .28)};
    color: {t['stage_text']}; font-size: 15px; min-height: 30px; padding: 8px 18px; border-radius: 14px;
}}
QPushButton#stageBtn:hover {{ background-color: {rgba('#FFFFFF', .18)}; border-color: {rgba('#FFFFFF', .5)}; }}
QPushButton#stageBtn:pressed {{ background-color: {rgba('#FFFFFF', .06)}; }}
QPushButton#stageBtn:focus {{ border: 2px solid {t['sun']}; padding: 7px 17px; }}
QPushButton#stageBtn:disabled {{ color: {rgba('#FFFFFF', .35)}; background-color: {rgba('#FFFFFF', .05)}; border-color: {rgba('#FFFFFF', .12)}; }}
QPushButton#linkBtn {{
    background: transparent; border: none; color: {t['muted']}; font-weight: 600; font-size: 13px;
    min-height: 24px; padding: 3px 8px; border-radius: 8px;
}}
QPushButton#linkBtn:hover {{ color: {t['ink']}; background-color: {t['accent_soft']}; }}
QPushButton#linkBtn:focus {{ border: 2px solid {t['accent']}; padding: 1px 6px; }}
QPushButton#linkBtn:disabled {{ color: {t['faint']}; background: transparent; }}
QPushButton#ghostBtn {{
    background: transparent; border: 1px solid transparent; color: {t['muted']};
    border-radius: 12px; padding: 4px; min-height: 26px;
}}
QPushButton#ghostBtn:hover {{ background-color: {t['accent_soft']}; color: {t['ink']}; }}
QPushButton#ghostBtn:focus {{ border: 2px solid {t['accent']}; padding: 3px; }}
QPushButton#stageGhost {{
    background: {rgba('#FFFFFF', .08)}; border: 1px solid {rgba('#FFFFFF', .2)}; color: {t['stage_text']};
    border-radius: 12px; padding: 4px 12px; min-height: 26px; font-size: 13px;
}}
QPushButton#stageGhost:hover {{ background: {rgba('#FFFFFF', .16)}; }}
QPushButton#stageGhost:focus {{ border: 2px solid {t['sun']}; padding: 3px 11px; }}
QPushButton#folderBtn {{
    text-align: left; padding: 8px 12px; border: 1.5px dashed {t['border_hi']};
    background-color: transparent; font-weight: 600; color: {t['ink']}; border-radius: 12px;
}}
QPushButton#folderBtn:hover {{ border-color: {t['accent']}; background-color: {t['accent_soft']}; }}
QPushButton#folderBtn:focus {{ border: 2px solid {t['accent']}; padding: 7px 11px; }}
QPushButton#folderBtn[hasFolder="true"] {{ border: 1px solid {t['border']}; background-color: {t['field']}; }}

/* ── défilement ── */
QScrollBar:vertical {{ background: transparent; width: 12px; margin: 2px 2px 2px 0; }}
QScrollBar::handle:vertical {{ background: {t['border_hi']}; border-radius: 4px; min-height: 36px; margin: 0 2px; }}
QScrollBar::handle:vertical:hover {{ background: {t['muted']}; }}
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{ height: 0; }}
QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical {{ background: transparent; }}
QScrollBar:horizontal {{ height: 0; }}

/* ── menus ── */
QMenuBar {{ background-color: {t['ground']}; color: {t['muted']}; padding: 3px 12px 0 12px; }}
QMenuBar::item {{ background: transparent; padding: 5px 10px; border-radius: 8px; font-size: 13px; }}
QMenuBar::item:selected {{ background-color: {t['accent_soft']}; color: {t['ink']}; }}
QMenu {{ background-color: {t['field']}; color: {t['ink']}; border: 1px solid {t['border_hi']}; padding: 6px; }}
QMenu::item {{ padding: 7px 30px 7px 14px; border-radius: 8px; }}
QMenu::item:selected {{ background-color: {t['accent']}; color: {t['accent_text']}; }}
QMenu::item:disabled {{ color: {t['faint']}; }}
QMenu::separator {{ height: 1px; background: {t['border']}; margin: 5px 8px; }}
QMessageBox, QColorDialog, QFileDialog {{ background-color: {t['ground']}; }}
"""
