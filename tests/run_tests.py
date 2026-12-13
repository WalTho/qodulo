#!/usr/bin/env python3
"""Tests automatiques de QR Maker (sans pytest) : python tests/run_tests.py

Couvre : constructeurs de contenu (+ analyse inverse), rendu PNG/SVG, décodage
OpenCV de tous les styles, logo, fond transparent, export de fichiers, raccourcis
Ctrl+C / Ctrl+Maj+C. Les tests OpenCV / Qt sont ignorés (SKIP) si le module manque.
Code de sortie 0 = tout passe. Aucun fichier n'est écrit hors du dossier temporaire.
"""
import os
import sys
import tempfile

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from PIL import Image, ImageDraw  # noqa: E402

from utils import qr_builder as B  # noqa: E402
from utils import qr_render as R  # noqa: E402

try:
    import cv2
    import numpy as np
except ImportError:
    cv2 = None

RESULTS = []
_APP = None


def get_app():
    """Une seule QApplication pour toute la session de tests (détruite = objets Qt invalides)."""
    global _APP
    from PyQt6.QtWidgets import QApplication
    _APP = QApplication.instance() or QApplication([])
    return _APP


def check(name, cond, detail=""):
    RESULTS.append((name, bool(cond)))
    print(("PASS  " if cond else "FAIL  ") + name + ((" : " + str(detail)) if detail and not cond else ""))


def skip(name, why):
    print(f"SKIP  {name} ({why})")


def decode(img):
    """Décode une image PIL (RGBA composée sur blanc) avec OpenCV ; '' si échec."""
    if img.mode == "RGBA":
        base = Image.new("RGBA", img.size, (255, 255, 255, 255))
        base.alpha_composite(img)
        img = base
    a = np.array(img.convert("RGB"))[:, :, ::-1].copy()
    a = cv2.copyMakeBorder(a, 20, 20, 20, 20, cv2.BORDER_CONSTANT, value=(255, 255, 255))
    for det in (cv2.QRCodeDetectorAruco, cv2.QRCodeDetector):
        text, _, _ = det().detectAndDecode(a)
        if text:
            return text
    return ""


# ── 1. Constructeurs de contenu ──────────────────────────────────────────────

def test_builders():
    s = B.build_qr_string
    check("url", s("url", {"text": " https://a.fr "}) == "https://a.fr")
    check("tel", s("tel", {"phone": "+33 6 00-00.00.00"}) == "tel:+33600000000", s("tel", {"phone": "+33 6 00-00.00.00"}))
    check("sms", s("sms", {"number": "0600000000", "message": "Bonjour à tous"}).startswith("sms:0600000000?body=Bonjour"))
    check("email", s("email", {"addr": "x@y.com", "subject": "A B"}) == "mailto:x@y.com?subject=A%20B")
    check("email invalide", B.build_qr_result("email", {"addr": "pas-un-mail"})[1] != "")
    v = s("vcard", {"firstName": "Jean", "lastName": "Dupont", "company": "A;B", "phone": "+33600000000"})
    check("vcard", v.startswith("BEGIN:VCARD") and v.endswith("END:VCARD") and "A\;B" in v, v)
    check("wifi", s("wifi", {"ssid": "Mon;Reseau", "password": "motdepasse1", "encryption": "WPA"})
          == "WIFI:T:WPA;S:Mon\;Reseau;P:motdepasse1;;")
    check("wifi ouvert", s("wifi", {"ssid": "Libre", "encryption": "nopass"}) == "WIFI:T:nopass;S:Libre;;")
    check("wifi mdp court", B.build_qr_result("wifi", {"ssid": "x", "password": "abc", "encryption": "WPA"})[1] != "")
    check("gps", s("gps", {"lat": "48,8566", "lng": "2.3522"}) == "geo:48.8566,2.3522")
    check("gps hors limites", B.build_qr_result("gps", {"lat": "95", "lng": "2"})[1] != "")
    ev = s("event", {"title": "Fête", "start": "2030-06-30T18:30", "end": "2030-06-30T20:00"})
    check("event", "DTSTART:20300630T183000" in ev and "DTEND:20300630T200000" in ev, ev)
    check("event journée", "DTSTART;VALUE=DATE:20300630" in s("event", {"title": "x", "start": "2030-06-30"}))
    check("event fin avant début", B.build_qr_result("event", {"title": "x", "start": "2030-06-30", "end": "2030-06-29"})[1] != "")
    check("vide => chaîne vide", all(s(t, {}) == "" for t in B.QR_TYPES))
    for t, data in (("tel", {"phone": "+33600000000"}), ("email", {"addr": "x@y.com", "subject": "S"}),
                    ("wifi", {"ssid": "Mon;Reseau", "password": "motdepasse1", "encryption": "WPA"}),
                    ("gps", {"lat": "48.8566", "lng": "2.3522"}),
                    ("vcard", {"firstName": "Jean", "lastName": "Dupont", "email": "j@d.fr"})):
        string = s(t, data)
        t2, d2 = B.parse_qr_string(string)
        check(f"aller-retour parse/build {t}", t2 == t and s(t2, d2) == string, (t2, d2))


# ── 2. Rendu + décodage ──────────────────────────────────────────────────────

def _make_logo(path):
    im = Image.new("RGBA", (120, 120), (0, 0, 0, 0))
    ImageDraw.Draw(im).ellipse((6, 6, 114, 114), fill=(220, 40, 40, 255))
    im.save(path)


def test_render_and_decode(tmp):
    contents = {
        "url": "https://example.com/a/path?x=1&y=2",
        "wifi": B.build_qr_string("wifi", {"ssid": "Reseau", "password": "motdepasse1", "encryption": "WPA"}),
        "vcard": B.build_qr_string("vcard", {"firstName": "Jean", "lastName": "Dupont", "phone": "+33600000000"}),
        "court": "hello",
    }
    base = dict(size=400, marginSize=4, errorCorrectionLevel="M")
    for style in R.STYLES:
        ok = bad = 0
        for ec in "LMQH":
            for name, value in contents.items():
                for size in (256, 400, 1000):
                    o = dict(base, value=value, moduleStyle=style, errorCorrectionLevel=ec, size=size)
                    if decode(R.render_qr(o).image) == value:
                        ok += 1
                    else:
                        bad += 1
        check(f"décodage style {style} ({ok}/{ok + bad})", bad == 0)

    check("couleurs personnalisées", decode(R.render_qr(dict(base, value="color", fgColor="#103a8a", bgColor="#fff4c2")).image) == "color")
    check("fond transparent (sur blanc)", decode(R.render_qr(dict(base, value="alpha", transparentBg=True)).image) == "alpha")
    logo = os.path.join(tmp, "logo.png")
    _make_logo(logo)
    for style in R.STYLES:
        r = R.render_qr(dict(base, value="https://example.com/logo", moduleStyle=style, logoPath=logo, logoSizePct=0.25, size=600))
        check(f"logo 25 % style {style}", decode(r.image) == "https://example.com/logo" and r.ec_used == "H")
    check("marge forcée >= 4 pour les barres",
          R.render_qr(dict(base, value="x", moduleStyle="horizontal", marginSize=0)).warnings[0].startswith("Marge portée"))
    check("avertissement barres", any("barres" in w for w in R.render_qr(dict(base, value="x", moduleStyle="vertical")).warnings))
    try:
        R.render_qr(dict(base, value="x" * 5000))
        check("contenu trop long => erreur lisible", False)
    except R.QrRenderError:
        check("contenu trop long => erreur lisible", True)


# ── 3. SVG ───────────────────────────────────────────────────────────────────

def test_svg(tmp):
    import xml.dom.minidom as md
    logo = os.path.join(tmp, "logo.png")
    base = dict(value="https://example.com/svg", size=500, marginSize=4, errorCorrectionLevel="M")
    try:
        from PyQt6.QtGui import QGuiApplication, QImage, QPainter
        from PyQt6.QtSvg import QSvgRenderer
        from PyQt6.QtCore import QByteArray
    except ImportError:
        QSvgRenderer = None
    app = None
    if QSvgRenderer:
        app = QGuiApplication.instance() or QGuiApplication([])
    for style in R.STYLES:
        svg = R.render_svg(dict(base, moduleStyle=style, fgColor="#112233", bgColor="#ffeedd"))
        try:
            md.parseString(svg)
            valid = True
        except Exception as exc:
            valid = exc
        check(f"svg {style} : XML valide, couleurs, vectoriel",
              valid is True and "#112233" in svg and "#ffeedd" in svg and "<image" not in svg, valid)
        if QSvgRenderer and cv2 is not None:
            for opts, label in ((dict(), "fond"), (dict(transparentBg=True), "transparent"), (dict(logoPath=logo), "logo")):
                o = dict(base, moduleStyle=style, **opts)
                if "logoPath" in opts:
                    o["size"] = 600
                svg = R.render_svg(o)
                if label == "transparent":
                    check(f"svg {style} transparent : pas de rectangle de fond", "<rect" not in svg.split("<path")[0].split("viewBox")[1])
                if label == "logo":
                    check(f"svg {style} logo intégré", "<image" in svg and "data:image/png;base64," in svg)
                r = QSvgRenderer(QByteArray(svg.encode("utf-8")))
                s = o["size"]
                qi = QImage(s, s, QImage.Format.Format_ARGB32)
                qi.fill(0xFFFFFFFF)
                p = QPainter(qi)
                r.render(p)
                p.end()
                ptr = qi.constBits()
                ptr.setsize(qi.sizeInBytes())
                arr = np.frombuffer(ptr, np.uint8).reshape(s, s, 4)[:, :, :3].copy()
                im = Image.fromarray(arr[:, :, ::-1])
                check(f"svg {style} {label} : décodage après rastérisation", decode(im) == o["value"])
        elif style == "square":
            skip("svg décodage", "PyQt6.QtSvg ou OpenCV absent")


# ── 4. Interface : export et raccourcis ──────────────────────────────────────

def test_ui(tmp):
    from PyQt6.QtWidgets import QApplication, QLineEdit
    from PyQt6.QtTest import QTest
    from PyQt6.QtCore import Qt
    app = get_app()
    from ui.main_window import MainWindow
    w = MainWindow()
    w.show()
    app.processEvents()
    pv = w.qr_preview
    pv.render_now()
    folder = os.path.join(tmp, "out")
    os.makedirs(folder)
    pv.set_folder(folder)
    pv.save_file()                     # format courant : PNG
    pv.set_format("svg")
    pv.save_file()
    pv.save_file()                     # 2e SVG : suffixe, pas d'écrasement
    names = sorted(os.listdir(folder))
    check("export direct PNG + SVG sans écrasement",
          sum(n.endswith(".png") for n in names) == 1 and sum(n.endswith(".svg") for n in names) == 2, names)
    svgs = [n for n in names if n.endswith(".svg")]
    check("fichier SVG contient <svg", open(os.path.join(folder, svgs[0]), encoding="utf-8").read().lstrip().startswith("<?xml"))
    check("menu reflète le format", w._fmt_actions["svg"].isChecked() and pv.save_btn.text() == "Enregistrer SVG")
    check("libellé de copie documenté", "Ctrl+Maj+C" in w.act_copy.text() and "Ctrl+Maj+C" in pv.copy_btn.toolTip())

    # Ctrl+C : image si aucun texte sélectionné, texte si sélection ; Ctrl+Maj+C : toujours l'image
    cb = QApplication.clipboard()
    # champ de contenu réel (URL / texte) : QLineEdit ou QPlainTextEdit selon le type
    from PyQt6.QtWidgets import QPlainTextEdit, QTextEdit
    field = next(f for f in w.qr_input.findChildren((QLineEdit, QPlainTextEdit, QTextEdit))
                 if f.isVisible() and f.isEnabled() and not f.isReadOnly()
                 and f.objectName() != "qt_spinbox_lineedit")
    field.setFocus()
    field.setPlainText("texte-test") if hasattr(field, "setPlainText") else field.setText("texte-test")
    app.processEvents()

    def press(mods):
        QTest.keyClick(field, Qt.Key.Key_C, mods)
        app.processEvents()

    def _sel(all_=True):
        if hasattr(field, "selectAll"):
            field.selectAll() if all_ else (field.deselect() if hasattr(field, "deselect") else field.moveCursor(field.textCursor().MoveOperation.End))

    _sel(False)
    cb.clear(); press(Qt.KeyboardModifier.ControlModifier)
    check("Ctrl+C sans sélection : copie l'image", not cb.image().isNull())
    _sel()
    cb.clear(); press(Qt.KeyboardModifier.ControlModifier)
    check("Ctrl+C avec sélection : copie le texte", cb.text() == "texte-test" and cb.image().isNull(), (cb.text(), cb.image().isNull()))
    _sel()
    cb.clear(); press(Qt.KeyboardModifier.ControlModifier | Qt.KeyboardModifier.ShiftModifier)
    check("Ctrl+Maj+C avec sélection : copie l'image", not cb.image().isNull())
    w.close()


# ── 5. Thème : persistance, préférence du système, contrastes, widgets peints ───

def _lum(h):
    h = h.lstrip("#")
    r, g, b = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    f = lambda c: c / 12.92 if c <= .03928 else ((c + .055) / 1.055) ** 2.4
    return .2126 * f(r) + .7152 * f(g) + .0722 * f(b)


def _cr(a, b):
    x, y = sorted((_lum(a), _lum(b)), reverse=True)
    return (x + .05) / (y + .05)


def test_icons(tmp):
    """Aucune icône ne doit être plus petite que sa taille cible x devicePixelRatio (sinon pixellisée)."""
    import math, re, struct
    from PyQt6.QtCore import QSize
    from PyQt6.QtGui import QPixmap
    from ui import theme
    from ui.widgets import app_icon
    bad = []
    for name in theme._ICONS:
        for size in (14, 16, 18, 20, 22, 26):
            for dpr in (1, 1.25, 1.5, 2, 3):
                px = theme.icon_pixmap(name, "#112233", size, dpr)
                need = math.ceil(size * dpr)
                if px.width() < need or px.height() < need:
                    bad.append((name, size, dpr, px.width()))
                ic = theme.make_icon(name, "#112233", size)
                q = ic.pixmap(QSize(size, size), dpr)
                if q.width() < need or q.height() < need:
                    bad.append(("QIcon", name, size, dpr, q.width()))
    check("icônes : pixmap >= taille x devicePixelRatio (1, 1.25, 1.5, 2, 3)", not bad, bad[:5])
    d = theme.icon_pixmap("sun", "#112233", 18)
    check("icône par défaut : au moins 2x", d.width() >= 36 and d.devicePixelRatio() >= 2, d.width())
    src = "".join(open(os.path.join(ROOT, "ui", f), encoding="utf-8").read() for f in os.listdir(os.path.join(ROOT, "ui")) if f.endswith(".py"))
    check("aucune icône posée par drawPixmap(icon_pixmap) (utiliser draw_icon, vectoriel)",
          not re.search(r"drawPixmap\([^\n]*icon_pixmap", src))
    sizes = {s.width() for s in app_icon().availableSizes()}
    check("icône d'appli : 16 à 256 px", {16, 32, 48, 256} <= sizes, sorted(sizes))
    ico = open(os.path.join(ROOT, "assets", "icon.ico"), "rb").read()
    n = struct.unpack("<H", ico[4:6])[0]
    dims = sorted((ico[6 + 16 * i] or 256) for i in range(n))
    check("icon.ico : tailles 16 à 256", dims[0] == 16 and dims[-1] == 256 and n >= 6, dims)
    qss = theme.stylesheet()
    check("feuille de style : aucune image PNG", ".png" not in qss)


def test_theme(tmp):
    from PyQt6.QtWidgets import QApplication, QStyle
    from PyQt6.QtTest import QTest
    from PyQt6.QtCore import Qt
    app = get_app()
    from ui import theme
    from ui.main_window import MainWindow
    cfg = os.path.join(tmp, "cfg")
    os.environ["QR_MAKER_CONFIG"] = cfg
    theme.forget_theme_choice()
    check("sans choix mémorisé : thème = préférence du système", theme.initial_theme() == theme.os_theme())
    w = MainWindow()
    check("premier lancement suit le système", theme.T["name"] == theme.os_theme(), theme.T["name"])
    check("rien n'est écrit tant que l'utilisateur ne choisit pas", theme.saved_theme() == "")
    w.theme_actions["graphite"].trigger()   # menu Affichage > Thème > Sombre graphite
    check("menu : graphite appliqué et mémorisé", theme.T["name"] == "graphite" and theme.saved_theme() == "graphite")
    w.theme_actions["vert"].trigger()
    check("menu : vert encre appliqué et mémorisé", theme.T["name"] == "vert" and theme.saved_theme() == "vert")
    w.theme_actions["light"].trigger()
    check("menu : clair mémorisé", theme.T["name"] == "light" and theme.saved_theme() == "light")
    seq = []
    for _ in range(4):
        w.theme_btn.click()
        seq.append(theme.T["name"])
    check("bouton : clair -> vert -> graphite -> clair -> vert", seq == ["vert", "graphite", "light", "vert"], seq)
    check("bouton : info-bulle nomme le thème courant", "vert encre" in w.theme_btn.toolTip(), w.theme_btn.toolTip())
    check("bouton : choix mémorisé", theme.saved_theme() == "vert")
    w.theme_actions["auto"].trigger()
    check("menu : Suivre le système efface le choix", theme.saved_theme() == "" and theme.T["name"] == theme.os_theme()
          and w.theme_actions["auto"].isChecked())
    theme.settings().setValue("theme", "dark")
    check("ancien réglage « dark » -> vert encre", theme.saved_theme() == "vert" and theme.initial_theme() == "vert")
    check("OS sombre -> vert encre par défaut", theme.os_theme() in ("light", "vert"))
    w.theme_actions["graphite"].trigger()
    want = "graphite"
    w.close()
    w2 = MainWindow()                  # « redémarrage »
    check("thème restauré au redémarrage (graphite)", theme.T["name"] == "graphite"
          and w2.theme_actions["graphite"].isChecked())
    theme.set_theme("vert", persist=True)
    w2.close()
    w3 = MainWindow()
    check("dernier choix l'emporte au redémarrage (vert)", theme.T["name"] == "vert"
          and w3.theme_actions["vert"].isChecked())
    # aucune teinte prune dans les thèmes sombres
    import colorsys
    for pal in (theme.VERT, theme.GRAPHITE):
        offenders = []
        for k, v in pal.items():
            if isinstance(v, str) and v.startswith("#") and len(v) == 7:
                r, g, b_ = [int(v[i:i + 2], 16) / 255 for i in (1, 3, 5)]
                h, l, sat = colorsys.rgb_to_hls(r, g, b_)
                if sat > .12 and .70 <= h <= .92 and .08 < l < .98:  # violet / magenta
                    offenders.append((k, v))
        check(f"palette {pal['name']} : pas de violet", not offenders, offenders)
    import re as _re
    src = "".join(open(os.path.join(ROOT, "ui", f), encoding="utf-8").read().lower()
                  for f in ("widgets.py", "qr_preview.py", "main_window.py", "dialogs.py", "qr_customizer.py"))
    plum = [h for h in ("#3a1d4d", "#2a1639", "#1b1220", "#231829", "#2d2035", "#43304f", "#55306d")
            if h in src]
    check("aucun hex prune/souci codé en dur dans les widgets", not plum, plum)
    # puce de mot de passe : Figtree doit contenir le glyphe
    from PyQt6.QtGui import QFontMetrics, QFont
    ch = app.style().styleHint(QStyle.StyleHint.SH_LineEdit_PasswordCharacter)
    check("puce du mot de passe présente dans la police embarquée",
          QFontMetrics(QFont(theme.UI_FONT)).inFontUcs4(ch), hex(ch))
    # sélecteur de forme : clavier + valeur
    cu = w3.customizer
    seen = []
    cu.options_changed.connect(lambda o: seen.append(o["moduleStyle"]))
    cu.module_style.setFocus(Qt.FocusReason.TabFocusReason)
    QTest.keyClick(cu.module_style, Qt.Key.Key_Right)
    QTest.keyClick(cu.module_style, Qt.Key.Key_Down)
    check("sélecteur de forme : flèches changent la forme", seen[-2:] == ["rounded", "horizontal"]
          and cu.current_options()["moduleStyle"] == "horizontal", seen)
    QTest.keyClick(cu.module_style, Qt.Key.Key_Home)
    check("sélecteur de forme : Début", cu.current_options()["moduleStyle"] == "square")
    cu.reset()
    check("réinitialiser remet la forme par défaut", cu.module_style.current_key() == "square")
    w3.close()
    # contrastes (WCAG) des trois palettes
    for pal in (theme.LIGHT, theme.VERT, theme.GRAPHITE):
        n = pal["name"]
        pairs = [("ink", "ground", 7), ("ink", "panel", 7), ("muted", "ground", 4.5), ("muted", "panel", 4.5),
                 ("muted", "field", 4.5), ("muted", "accent_soft", 4.5), ("placeholder", "field", 4.5),
                 ("accent_text", "accent", 4.5), ("sun_text", "sun", 4.5), ("err", "err_bg", 4.5),
                 ("warn", "warn_bg", 4.5), ("stage_muted", "stage", 4.5), ("stage_text", "stage", 4.5),
                 ("toast_text", "toast_bg", 4.5), ("ok", "ground", 4.5), ("edge", "field", 3.0),
                 ("edge", "panel", 3.0), ("faint", "ground", 2.0),
                 ("accent", "ground", 3.0), ("accent", "panel", 3.0), ("sun", "stage", 3.0),
                 ("ink", "field", 7), ("ink", "accent_soft", 7), ("ok", "panel", 4.5),
                 ("stage_err_text", "stage", 4.5), ("stage_warn_text", "stage", 4.5),
                 ("err", "ground", 4.5), ("warn", "ground", 4.5), ("ink", "toast_bg", 1.0),
                 ("border_hi", "ground", 1.4)]
        bad = [(a, b, round(_cr(pal[a], pal[b]), 2)) for a, b, m in pairs if _cr(pal[a], pal[b]) < m]
        check(f"contrastes palette {n}", not bad, bad)
        if n != "light":
            sb = [(a, b) for a, b in (("muted", "stage"), ("ink", "stage")) if _cr(pal[a], pal[b]) < 4.5]
            check(f"palette {n} : texte sur la scène", not sb, sb)
            check(f"palette {n} : la scène est plus sombre que le fond, la carte QR blanche reste la plus claire",
                  _lum(pal["stage"]) < _lum(pal["ground"]) and _cr("#FFFFFF", pal["stage"]) > 15
                  and _cr("#FFFFFF", pal["ink"]) > 1.0)
    theme.set_theme("light")


def test_layout_and_dialogs(tmp):
    """Toast, tiroir (voile, Esc, focus), densité à 880x600 / 1100x680 / 1320x800, dialogues de fichiers thémés."""
    from PyQt6.QtWidgets import QApplication, QFileDialog
    from PyQt6.QtTest import QTest
    from PyQt6.QtCore import Qt, QPoint, QRect
    get_app()
    from ui import theme, dialogs
    from ui.main_window import MainWindow
    theme.set_theme("light")
    w = MainWindow()
    w.show()
    for size in ((880, 600), (1100, 680), (1320, 800), (1000, 640)):
        w.resize(*size)
        QTest.qWait(300)
        c = w._central

        def rect(wd):
            return QRect(wd.mapTo(c, QPoint(0, 0)), wd.size())
        w._status("Enregistré : C:\\Users\\nom\\Pictures\\qr_20261213_141500.png")
        QTest.qWait(350)
        tr = w.toast.geometry()
        prim = [w.qr_preview.save_btn, w.qr_preview.copy_btn, w.qr_preview.format_toggle]
        if w._narrow:
            prim.append(w.qr_preview.customize_btn)
        hit = [p.objectName() or type(p).__name__ for p in prim if tr.intersects(rect(p))]
        check(f"toast ne couvre aucun contrôle principal ({size[0]}x{size[1]})", not hit, hit)
        check(f"toast reste dans la fenêtre ({size[0]}x{size[1]})", c.rect().contains(tr), tr)
        w.toast.hide()
        vh = w.qr_input.stack.height()
        want = 250 if size[1] <= 680 else 300
        check(f"formulaire confortable à {size[0]}x{size[1]}", vh >= want, vh)
        QTest.qWait(50)
    # tiroir
    w.resize(900, 620)
    QTest.qWait(300)
    btn = w.qr_preview.customize_btn
    btn.click()
    QTest.qWait(350)
    check("tiroir ouvert : voile visible", w._drawer_open and w.scrim.isVisible())
    QTest.mouseClick(w.scrim, Qt.MouseButton.LeftButton, pos=QPoint(40, 200))
    QTest.qWait(350)
    check("clic sur le voile ferme le tiroir", not w._drawer_open and not w._panel.isVisible() and not w.scrim.isVisible())
    check("focus rendu au bouton Personnaliser (voile)", QApplication.focusWidget() is btn, QApplication.focusWidget())
    btn.click()
    QTest.qWait(350)
    QTest.keyClick(w, Qt.Key.Key_Escape)
    QTest.qWait(350)
    check("Esc ferme le tiroir", not w._drawer_open and not w._panel.isVisible())
    check("focus rendu au bouton Personnaliser (Esc)", QApplication.focusWidget() is btn)
    w.resize(1320, 800)
    QTest.qWait(300)
    check("large : pas de voile ni de tiroir", not w.scrim.isVisible() and w._panel.isVisible())
    w.close()
    # dialogues de fichiers : Qt (non natifs), filtres, répertoire de départ, protection contre l'écrasement
    filters = {"png": "Images PNG (*.png)", "svg": "Vectoriel SVG (*.svg)"}
    existing = os.path.join(tmp, "deja.png")
    open(existing, "wb").close()
    for name in ("light", "vert", "graphite"):
        theme.set_theme(name)
        d = dialogs.build_save_dialog(None, tmp, "qr.png", filters, "png")
        check(f"dialogue enregistrer non natif ({name})", d.testOption(QFileDialog.Option.DontUseNativeDialog))
        check(f"dialogue enregistrer : thème appliqué ({name})", theme.T["ground"].lower() in d.styleSheet().lower())
        check(f"dialogue enregistrer : filtres PNG/SVG ({name})", d.nameFilters() == list(filters.values()))
        check(f"dialogue enregistrer : dossier par défaut ({name})", os.path.normpath(d.directory().path()) == os.path.normpath(tmp))
        check(f"dialogue enregistrer : confirmation d'écrasement active ({name})",
              not d.testOption(QFileDialog.Option.DontConfirmOverwrite))
        check(f"dialogue enregistrer : barre latérale ({name})", len(d.sidebarUrls()) >= 3)
        d.selectNameFilter(filters["svg"])
        d.filterSelected.emit(filters["svg"])
        check(f"filtre SVG : suffixe et nom suivent ({name})", d.defaultSuffix() == "svg"
              and d.selectedFiles() and d.selectedFiles()[0].endswith("qr.svg"), d.selectedFiles())
        o = dialogs.build_open_image_dialog(None, "", "Images (*.png *.jpg)")
        f = dialogs.build_folder_dialog(None, tmp)
        check(f"dialogues logo et dossier non natifs ({name})", o.testOption(QFileDialog.Option.DontUseNativeDialog)
              and f.testOption(QFileDialog.Option.DontUseNativeDialog)
              and f.fileMode() == QFileDialog.FileMode.Directory)
        d.close(); o.close(); f.close()
    theme.set_theme("light")


def _edge_alpha(widget, scale, skip_left=False):
    """Rend le widget (focus clavier forcé) à l'échelle `scale` ; renvoie le nombre de pixels non transparents sur le bord."""
    from PyQt6.QtGui import QImage, QPainter, QColor
    w, h = widget.width(), widget.height()
    img = QImage(round(w * scale), round(h * scale), QImage.Format.Format_ARGB32_Premultiplied)
    img.setDevicePixelRatio(scale)
    img.fill(QColor(0, 0, 0, 0))
    p = QPainter(img)
    widget.render(p)
    p.end()
    W, H = img.width(), img.height()
    ref = img.pixel(0, 0)  # fond du widget (le coin ne porte jamais d'anneau)
    bad = 0
    for x in range(W):
        for y in (0, H - 1):
            bad += img.pixel(x, y) != ref
    for y in range(H):
        for x in ((W - 1,) if skip_left else (0, W - 1)):
            bad += img.pixel(x, y) != ref
    return bad


def test_paint_margins(tmp):
    """Anneaux de sélection / focus et ombres des contrôles peints : aucun pixel ne touche le bord du widget (échelles 1 à 2, clair/sombre)."""
    from PyQt6.QtWidgets import QApplication
    from PyQt6.QtTest import QTest
    get_app()
    from ui import theme
    from ui.main_window import MainWindow
    w = MainWindow()
    w.show()
    cu = w.customizer
    QTest.qWait(600)
    for name in ("light", "vert", "graphite"):
        theme.set_theme(name)
        for width in (880, 1000, 1320, 1700):
            w.resize(width, 700)
            QTest.qWait(350)
            if w._narrow:
                w._open_drawer()
                QTest.qWait(400)
            cases = []
            for pick in (cu.fg_color, cu.bg_color):
                n = len(pick._presets) + 1
                for idx in (0, 3, n - 1):
                    cases.append((pick, f"swatch idx{idx}", lambda p=pick, i=idx: (p.set_color(p._presets[min(i, n - 2)][0]) if i < n - 1 else p.set_color("#123456"), setattr(p, "_focus", i)))) 
            for i in range(len(cu.module_style._shapes)):
                cases.append((cu.module_style, f"shape {i}", lambda i=i: (cu.module_style.set_key(cu.module_style._shapes[i][0]), setattr(cu.module_style, "_cur", i))))
            cases.append((cu.transparent_bg, "switch off", lambda: cu.transparent_bg.setChecked(False)))
            cases.append((cu.transparent_bg, "switch on", lambda: cu.transparent_bg.setChecked(True)))
            bad = []
            for widget, label, setup in cases:
                setup()
                widget._kb = True
                widget.hasFocus = lambda: True
                for sc in (1.0, 1.25, 1.5, 2.0):
                    n_bad = _edge_alpha(widget, sc, skip_left=widget is cu.transparent_bg)  # à gauche : le texte du libellé
                    if n_bad:
                        bad.append((label, sc, n_bad))
                del widget.hasFocus
                widget._kb = False
            cu.transparent_bg.setChecked(False)
            check(f"aucun anneau/ombre ne touche le bord des contrôles ({name}, {width} px)", not bad, bad[:4])
    theme.set_theme("light")
    w.close()


def _text_field(w):
    from PyQt6.QtWidgets import QLineEdit, QPlainTextEdit, QTextEdit
    return next(f for f in w.qr_input.findChildren((QLineEdit, QPlainTextEdit, QTextEdit))
                if f.isVisible() and f.isEnabled() and not f.isReadOnly() and f.objectName() != "qt_spinbox_lineedit")


def test_panel_toggle(tmp):
    """Ctrl+P : large = replier/déplier (animé, mémorisé, aperçu recentré) ; étroit = tiroir ; menu coché ; focus dans un champ / une liste."""
    from PyQt6.QtWidgets import QApplication, QLineEdit, QComboBox
    from PyQt6.QtTest import QTest
    from PyQt6.QtCore import Qt, QPoint
    get_app()
    from ui import theme
    from ui.main_window import MainWindow, PANEL_W
    theme.settings().setValue("panel_collapsed", False)
    theme.set_theme("light")
    w = MainWindow()
    w.resize(1320, 800)
    w.show()
    w.activateWindow()
    QTest.qWait(300)
    C = Qt.KeyboardModifier.ControlModifier

    def center_x():
        pv = w.qr_preview
        return pv.mapTo(w._central, QPoint(pv.width() // 2, 0)).x()

    check("Ctrl+P : action cochable, présente dans Affichage", w.act_panel.isCheckable() and w.act_panel in w.menuBar().actions()[1].menu().actions())
    check("Ctrl+P : raccourci annoncé", w.act_panel.shortcut().toString() == "Ctrl+P")
    check("infobulle du bouton mentionne Ctrl+P", "Ctrl+P" in w.qr_preview.customize_btn.toolTip())
    check("large : panneau visible, case cochée", w._panel.isVisible() and w.act_panel.isChecked() and w._panel.width() == PANEL_W)
    cx0 = center_x()
    field = _text_field(w)
    field.setFocus()
    QTest.qWait(50)
    QTest.keyClick(field, Qt.Key.Key_P, C)
    QTest.qWait(80)
    check("Ctrl+P dans un champ texte : animation en cours ou panneau replié", w._collapsed is True)
    QTest.qWait(400)
    check("large : replié (panneau caché, case décochée)", not w._panel.isVisible() and not w.act_panel.isChecked())
    check("aperçu recentré après repli", center_x() > cx0 + PANEL_W / 2 - 4, (cx0, center_x()))
    check("état replié mémorisé (QSettings)", theme.settings().value("panel_collapsed", False, type=bool) is True)
    QTest.keyClick(field, Qt.Key.Key_P, C)
    QTest.qWait(450)
    check("large : redéplié (panneau visible, case cochée)", w._panel.isVisible() and w.act_panel.isChecked() and w._panel.width() == PANEL_W)
    check("aperçu recentré après dépliage", abs(center_x() - cx0) <= 2, (cx0, center_x()))
    check("état déplié mémorisé", theme.settings().value("panel_collapsed", True, type=bool) is False)
    combo = w.customizer.ec_combo
    combo.setFocus()
    QTest.qWait(50)
    QTest.keyClick(combo, Qt.Key.Key_P, C)
    QTest.qWait(450)
    check("Ctrl+P avec une liste déroulante au focus", w._collapsed and not w._panel.isVisible())
    QTest.keyClick(w.qr_preview.save_btn, Qt.Key.Key_P, C)
    QTest.qWait(450)
    check("Ctrl+P depuis un bouton", not w._collapsed and w._panel.isVisible())
    w.act_panel.trigger()
    QTest.qWait(450)
    check("menu Affichage > Panneau replie aussi", w._collapsed and not w.act_panel.isChecked())
    w.close()
    # l'état replié est restauré au lancement
    w = MainWindow()
    w.resize(1320, 800)
    w.show()
    w.activateWindow()
    QTest.qWait(300)
    check("état replié restauré au démarrage", w._collapsed and not w._panel.isVisible() and not w.act_panel.isChecked())
    QTest.keyClick(w, Qt.Key.Key_P, C)
    QTest.qWait(450)
    check("redéplié après redémarrage", w._panel.isVisible() and w._panel.width() == PANEL_W)
    # étroit : tiroir (indépendant de l'état replié)
    w.resize(900, 620)
    QTest.qWait(300)
    check("étroit : tiroir fermé, case décochée", not w._drawer_open and not w.act_panel.isChecked())
    field = _text_field(w)
    field.setFocus()
    QTest.keyClick(field, Qt.Key.Key_P, C)
    QTest.qWait(350)
    check("étroit : Ctrl+P ouvre le tiroir (focus dans un champ)", w._drawer_open and w._panel.isVisible() and w.act_panel.isChecked())
    QTest.keyClick(QApplication.focusWidget() or w, Qt.Key.Key_P, C)
    QTest.qWait(350)
    check("étroit : Ctrl+P referme le tiroir", not w._drawer_open and not w.act_panel.isChecked())
    w.resize(1320, 800)
    QTest.qWait(300)
    check("retour en large : panneau déplié", w._panel.isVisible() and w._panel.width() == PANEL_W and w.act_panel.isChecked())
    w.close()
    theme.settings().setValue("panel_collapsed", False)


def main():
    tmp = tempfile.mkdtemp(prefix="qrmaker_test_")
    os.environ["QR_MAKER_CONFIG"] = os.path.join(tmp, "cfg0")   # jamais le registre de l'utilisateur
    test_builders()
    if cv2 is None:
        skip("rendu/décodage/SVG", "installez opencv-python-headless")
    else:
        test_render_and_decode(tmp)
        test_svg(tmp)
    try:
        import PyQt6  # noqa: F401
        test_ui(tmp)
        test_icons(tmp)
        test_theme(tmp)
        test_layout_and_dialogs(tmp)
        test_paint_margins(tmp)
        test_panel_toggle(tmp)
    except ImportError:
        skip("interface", "PyQt6 absent")
    failed = [n for n, ok in RESULTS if not ok]
    print(f"\nTESTS: {len(RESULTS) - len(failed)}/{len(RESULTS)} PASS" + ("" if not failed else "  FAILED: " + ", ".join(failed)))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
