"""Rendu d'un QR code en image PIL (aucune dépendance à Qt, donc testable seul).

Le rendu passe par un masque noir/blanc généré par `qrcode`, puis est colorisé
avec Pillow. Cela garantit que les couleurs personnalisées, la transparence et
les styles de modules produisent toujours un code lisible (la méthode
`SolidFillColorMask` avec fond RGBA de `qrcode` produit une image blanche).
"""
import base64
import io
import math
import os
from dataclasses import dataclass, field

import qrcode
from qrcode.constants import (ERROR_CORRECT_L, ERROR_CORRECT_M,
                              ERROR_CORRECT_Q, ERROR_CORRECT_H)
from qrcode.exceptions import DataOverflowError
from PIL import Image, ImageDraw

STYLES = ("square", "rounded", "circle", "gapped-square", "horizontal", "vertical")
# Styles en barres : rendus avec repères carrés et zone de silence imposée,
# mais restent un peu moins tolérants que les autres (voir README).
FRAGILE_STYLES = {"horizontal", "vertical"}
BAR_THICKNESS = 0.8      # épaisseur d'une barre, en modules
MIN_BAR_MARGIN = 4       # zone de silence minimale imposée aux styles en barres

EC_LEVELS = {"L": ERROR_CORRECT_L, "M": ERROR_CORRECT_M,
             "Q": ERROR_CORRECT_Q, "H": ERROR_CORRECT_H}

MAX_LOGO_PCT = 0.30
RESAMPLE = Image.BOX


class QrRenderError(Exception):
    """Erreur de rendu avec message lisible par l'utilisateur."""


@dataclass
class QrResult:
    image: Image.Image
    modules: int
    version: int
    ec_used: str
    transparent: bool
    warnings: list = field(default_factory=list)
    options: dict = field(default_factory=dict)


def hex_to_rgb(color: str) -> tuple:
    h = (color or "").strip().lstrip("#")
    if len(h) == 3:
        h = "".join(c * 2 for c in h)
    try:
        if len(h) != 6:
            raise ValueError
        return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))
    except ValueError:
        raise QrRenderError(f"Couleur invalide : « {color} ».") from None


def _luminance(rgb) -> float:
    def ch(c):
        c /= 255
        return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4
    r, g, b = (ch(c) for c in rgb)
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contrast_ratio(a, b) -> float:
    la, lb = _luminance(a), _luminance(b)
    hi, lo = max(la, lb), min(la, lb)
    return (hi + 0.05) / (lo + 0.05)


def color_warnings(fg_rgb, bg_rgb, transparent: bool) -> list:
    if transparent:
        return ["Fond transparent : placez le QR sur un fond uni et clair, "
                "sinon il ne sera pas lisible."]
    out = []
    ratio = contrast_ratio(fg_rgb, bg_rgb)
    if ratio < 3:
        out.append(f"Contraste insuffisant ({ratio:.1f}:1) : le QR risque de ne pas se scanner. "
                   "Visez au moins 4:1.")
    elif ratio < 4.5:
        out.append(f"Contraste moyen ({ratio:.1f}:1) : testez le scan avant impression.")
    if _luminance(fg_rgb) > _luminance(bg_rgb):
        out.append("Couleurs inversées (modules plus clairs que le fond) : "
                   "certains lecteurs ne les reconnaissent pas.")
    return out


def _load_logo(path: str):
    if not path:
        return None, None
    if not os.path.isfile(path):
        return None, "Logo introuvable : le fichier a été déplacé ou supprimé."
    try:
        with Image.open(path) as im:
            return im.convert("RGBA"), None
    except Exception:
        return None, "Logo illisible (formats pris en charge : PNG, JPG, WEBP, BMP, GIF)."




# ── Préparation commune (raster + SVG) ───────────────────────────────────────

@dataclass
class _Prep:
    matrix: list          # booléens, zone de silence incluse
    modules: int
    margin: int
    total: int
    version: int
    ec_key: str
    size: int
    fg: tuple
    bg: tuple
    transparent: bool
    style: str
    logo: object          # Image RGBA déjà dimensionnée (ou None)
    logo_box: tuple       # (px, py, lw, lh, pad) en pixels de l'image finale
    warnings: list


def _prepare(options: dict) -> _Prep:
    value = options.get("value", "")
    if not value:
        raise QrRenderError("Contenu vide.")

    size = int(max(64, min(4096, options.get("size", 300))))
    margin = int(max(0, min(30, options.get("marginSize", 4))))
    ec_key = str(options.get("errorCorrectionLevel", "M")).upper()
    ec_key = ec_key if ec_key in EC_LEVELS else "M"
    fg_rgb = hex_to_rgb(options.get("fgColor", "#000000"))
    bg_rgb = hex_to_rgb(options.get("bgColor", "#FFFFFF"))
    transparent = bool(options.get("transparentBg", False))
    style = options.get("moduleStyle", "square")
    if style not in STYLES:
        style = "square"
    warnings = []

    logo, logo_err = _load_logo(options.get("logoPath", ""))
    if logo_err:
        warnings.append(logo_err)
    if logo is not None and ec_key != "H":
        ec_key = "H"
        warnings.append("Niveau de correction H appliqué automatiquement (nécessaire avec un logo).")

    if style in FRAGILE_STYLES and margin < MIN_BAR_MARGIN:
        margin = MIN_BAR_MARGIN
        warnings.append(f"Marge portée à {MIN_BAR_MARGIN} modules : indispensable avec les styles en barres.")

    qr = qrcode.QRCode(error_correction=EC_LEVELS[ec_key], box_size=10, border=margin)
    try:
        qr.add_data(value)
        qr.make(fit=True)
    except (DataOverflowError, ValueError):
        raise QrRenderError(
            "Contenu trop long pour un QR code. Raccourcissez le texte "
            "ou baissez le niveau de correction d'erreur (L = capacité maximale)."
        ) from None

    modules = qr.modules_count
    total = modules + 2 * margin
    matrix = [[bool(c) for c in row] for row in qr.get_matrix()]

    logo_box = None
    if logo is not None:
        pct = max(0.05, min(MAX_LOGO_PCT, float(options.get("logoSizePct", 0.2))))
        opacity = max(0.0, min(1.0, float(options.get("logoOpacity", 1.0))))
        logo.thumbnail((max(1, int(size * pct)),) * 2, Image.LANCZOS)
        if opacity < 1.0:
            a = logo.getchannel("A").point(lambda p: int(p * opacity))
            logo.putalpha(a)
        lw, lh = logo.size
        pad = max(2, int(max(lw, lh) * 0.08))
        logo_box = ((size - lw) // 2, (size - lh) // 2, lw, lh, pad)

    warnings += color_warnings(fg_rgb, bg_rgb, transparent)
    if margin < 4:
        warnings.append(f"Marge de {margin} module(s) : la norme recommande au moins 4 "
                        "pour un scan fiable.")
    px_per_module = size / total
    if px_per_module < 4:
        warnings.append(f"Taille trop petite pour ce contenu ({px_per_module:.1f} px par module) : "
                        "augmentez la taille ou raccourcissez le contenu.")
    if style in FRAGILE_STYLES:
        warnings.append("Style en barres : moins tolérant que les autres styles (surtout avec un "
                        "logo ou un fond coloré). Testez le scan avant impression ; "
                        "le style carré reste le plus sûr.")
    return _Prep(matrix, modules, margin, total, qr.version, ec_key, size, fg_rgb, bg_rgb,
                 transparent, style, logo, logo_box, warnings)


# ── Géométrie des modules (unités = modules) ─────────────────────────────────
# Primitives : ("rect", x, y, w, h)
#              ("rrect", x, y, w, h, r, (tl, tr, br, bl))
#              ("circle", cx, cy, r)

def _in_finder(r, c, margin, modules):
    lo, hi = margin, margin + modules
    for (r0, c0) in ((lo, lo), (lo, hi - 7), (hi - 7, lo)):
        if r0 <= r < r0 + 7 and c0 <= c < c0 + 7:
            return True
    return False


def _runs(cells, vertical=False):
    """Regroupe des cellules (r, c) adjacentes en segments (r, c, longueur)."""
    cells = set(cells)
    out = []
    for (r, c) in sorted(cells, key=(lambda t: (t[1], t[0])) if vertical else None):
        prev = (r - 1, c) if vertical else (r, c - 1)
        if prev in cells:
            continue
        n = 1
        while ((r + n, c) if vertical else (r, c + n)) in cells:
            n += 1
        out.append((r, c, n))
    return out


def build_shapes(matrix, margin, modules, style, skip=None):
    """Formes vectorielles d'un QR code. `skip(r, c)` exclut des modules (logo)."""
    total = len(matrix)
    dark = set()
    for r in range(total):
        row = matrix[r]
        for c in range(total):
            if row[c] and not (skip and skip(r, c)):
                dark.add((r, c))

    shapes = []

    def square_runs(cells):
        for r, c, n in _runs(cells):
            shapes.append(("rect", c, r, n, 1))

    # Les trois repères carrés restent pleins dans TOUS les styles (lisibilité du scan).
    finder = {rc for rc in dark if _in_finder(rc[0], rc[1], margin, modules)}
    square_runs(finder)
    body = dark - finder

    if style == "square":
        square_runs(body)
    elif style == "gapped-square":
        d = 0.06
        for r, c in sorted(body):
            shapes.append(("rect", c + d, r + d, 1 - 2 * d, 1 - 2 * d))
    elif style == "circle":
        for r, c in sorted(body):
            shapes.append(("circle", c + .5, r + .5, .5))
    elif style == "rounded":
        for r, c in sorted(body):
            up, dn = (r - 1, c) in body, (r + 1, c) in body
            lf, rt = (r, c - 1) in body, (r, c + 1) in body
            corners = (not up and not lf, not up and not rt, not dn and not rt, not dn and not lf)
            if any(corners):
                shapes.append(("rrect", c, r, 1, 1, .5, corners))
            else:
                shapes.append(("rect", c, r, 1, 1))
    else:  # horizontal / vertical : barres jointes
        vertical = style == "vertical"
        t = BAR_THICKNESS
        o = (1 - t) / 2
        for r, c, n in _runs(body, vertical):
            if vertical:
                shapes.append(("rrect", c + o, r, t, n, t / 2, (True,) * 4))
            else:
                shapes.append(("rrect", c, r + o, n, t, t / 2, (True,) * 4))
    return shapes


# ── Rendu raster ─────────────────────────────────────────────────────────────

def _rrect(d, x0, y0, x1, y1, r, corners):
    """Rectangle dont seuls certains coins sont arrondis (ImageDraw.rounded_rectangle
    échoue quand le rayon vaut la moitié de la hauteur avec des coins partiels)."""
    x0, y0, x1, y1, r = round(x0), round(y0), round(x1), round(y1), round(r)
    d.rectangle((x0, y0, x1 - 1, y1 - 1), fill=255)
    for flag, cx, cy in zip(corners, (x0, x1 - r, x1 - r, x0), (y0, y0, y1 - r, y1 - r)):
        if flag:
            d.rectangle((cx, cy, cx + r - 1, cy + r - 1), fill=0)
    for flag, ex, ey in zip(corners, (x0, x1 - 2 * r, x1 - 2 * r, x0), (y0, y0, y1 - 2 * r, y1 - 2 * r)):
        if flag:
            d.ellipse((ex, ey, ex + 2 * r - 1, ey + 2 * r - 1), fill=255)


def render_qr(options: dict) -> QrResult:
    p = _prepare(options)
    size, total = p.size, p.total
    # Dessin natif >= taille demandée (et >= 16 px/module pour lisser les courbes), puis réduction.
    k = max(16, math.ceil(size / total))
    big = total * k
    mask = Image.new("L", (big, big), 0)
    d = ImageDraw.Draw(mask)
    for sh in build_shapes(p.matrix, p.margin, p.modules, p.style):
        if sh[0] == "rect":
            _, x, y, w, h = sh
            d.rectangle((round(x * k), round(y * k), round((x + w) * k) - 1, round((y + h) * k) - 1), fill=255)
        elif sh[0] == "circle":
            _, cx, cy, rad = sh
            d.ellipse(((cx - rad) * k, (cy - rad) * k, (cx + rad) * k - 1, (cy + rad) * k - 1), fill=255)
        else:
            _, x, y, w, h, rad, corners = sh
            _rrect(d, x * k, y * k, (x + w) * k, (y + h) * k, rad * k, corners)
    mask = mask.resize((size, size), RESAMPLE)  # 255 = module

    fg_layer = Image.new("RGBA", (size, size), p.fg + (255,))
    fg_layer.putalpha(mask)
    if p.transparent:
        img = fg_layer
    else:
        img = Image.alpha_composite(Image.new("RGBA", (size, size), p.bg + (255,)), fg_layer)

    if p.logo is not None:
        px, py, lw, lh, pad = p.logo_box
        plate = Image.new("L", (size, size), 0)
        ImageDraw.Draw(plate).rounded_rectangle(
            (px - pad, py - pad, px + lw + pad, py + lh + pad), radius=pad * 2, fill=255)
        clear = (0, 0, 0, 0) if p.transparent else p.bg + (255,)
        img.paste(clear, (0, 0), plate)
        img.alpha_composite(p.logo, (px, py))

    return QrResult(image=img, modules=p.modules, version=p.version, ec_used=p.ec_key,
                    transparent=p.transparent, warnings=p.warnings, options=dict(options))


# ── Rendu SVG (vectoriel) ────────────────────────────────────────────────────

def _n(v: float) -> str:
    return f"{v:.4f}".rstrip("0").rstrip(".") or "0"


def _shape_path(sh) -> str:
    if sh[0] == "rect":
        _, x, y, w, h = sh
        return f"M{_n(x)} {_n(y)}h{_n(w)}v{_n(h)}h{_n(-w)}z"
    if sh[0] == "circle":
        _, cx, cy, r = sh
        return (f"M{_n(cx - r)} {_n(cy)}a{_n(r)} {_n(r)} 0 1 0 {_n(2 * r)} 0"
                f"a{_n(r)} {_n(r)} 0 1 0 {_n(-2 * r)} 0z")
    _, x, y, w, h, r, (tl, tr, br, bl) = sh
    rtl, rtr, rbr, rbl = (r if f else 0 for f in (tl, tr, br, bl))
    parts = [f"M{_n(x + rtl)} {_n(y)}", f"H{_n(x + w - rtr)}"]
    if rtr:
        parts.append(f"a{_n(rtr)} {_n(rtr)} 0 0 1 {_n(rtr)} {_n(rtr)}")
    parts.append(f"V{_n(y + h - rbr)}")
    if rbr:
        parts.append(f"a{_n(rbr)} {_n(rbr)} 0 0 1 {_n(-rbr)} {_n(rbr)}")
    parts.append(f"H{_n(x + rbl)}")
    if rbl:
        parts.append(f"a{_n(rbl)} {_n(rbl)} 0 0 1 {_n(-rbl)} {_n(-rbl)}")
    parts.append(f"V{_n(y + rtl)}")
    if rtl:
        parts.append(f"a{_n(rtl)} {_n(rtl)} 0 0 1 {_n(rtl)} {_n(-rtl)}")
    parts.append("z")
    return "".join(parts)


def _hex(rgb) -> str:
    return "#%02x%02x%02x" % tuple(rgb)


def render_svg(options: dict) -> str:
    """QR code vectoriel : un seul tracé, fond optionnel, logo intégré (PNG base64).

    Les modules situés sous le logo sont retirés (au lieu d'être masqués), pour
    rester compatible avec tous les logiciels de dessin et d'impression.
    """
    p = _prepare(options)
    total, size = p.total, p.size
    skip = None
    if p.logo is not None:
        px, py, lw, lh, pad = p.logo_box
        u = total / size
        x0, y0 = (px - pad) * u, (py - pad) * u
        x1, y1 = (px + lw + pad) * u, (py + lh + pad) * u
        skip = lambda r, c: c < x1 and c + 1 > x0 and r < y1 and r + 1 > y0  # noqa: E731
    path = "".join(_shape_path(s) for s in build_shapes(p.matrix, p.margin, p.modules, p.style, skip))

    out = [f'<?xml version="1.0" encoding="UTF-8"?>\n'
           f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" '
           f'width="{size}" height="{size}" viewBox="0 0 {total} {total}">']
    if not p.transparent:
        out.append(f'<rect width="{total}" height="{total}" fill="{_hex(p.bg)}"/>')
    out.append(f'<path fill="{_hex(p.fg)}" d="{path}"/>')
    if p.logo is not None:
        buf = io.BytesIO()
        p.logo.save(buf, "PNG")
        data = base64.b64encode(buf.getvalue()).decode("ascii")
        u = total / size
        href = f"data:image/png;base64,{data}"
        out.append(f'<image x="{_n(px * u)}" y="{_n(py * u)}" width="{_n(lw * u)}" height="{_n(lh * u)}" '
                   f'xlink:href="{href}"/>')
    out.append("</svg>\n")
    return "\n".join(out)
