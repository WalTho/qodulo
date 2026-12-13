"""Contrôles sur mesure de QR Maker : sélecteur de type, segments, pastilles de couleur,
zone de dépôt du logo, interrupteur, notices et notification (toast)."""
from PyQt6.QtWidgets import (
    QWidget, QPushButton, QComboBox, QCheckBox, QFrame, QLabel, QHBoxLayout,
    QColorDialog, QGraphicsOpacityEffect, QSizePolicy
)
from PyQt6.QtCore import (
    Qt, QRectF, QPointF, QSize, QVariantAnimation, QEasingCurve, pyqtSignal, QTimer, QEvent
)
from PyQt6.QtGui import (
    QPainter, QColor, QPen, QBrush, QFont, QFontMetrics, QPixmap, QConicalGradient, QPainterPath, QIcon
)

from ui import theme
from ui.theme import T, icon_pixmap, draw_icon, make_icon, with_alpha

KEY_REASONS = (Qt.FocusReason.TabFocusReason, Qt.FocusReason.BacktabFocusReason,
               Qt.FocusReason.ShortcutFocusReason)


def mix(c1: str, c2: str, a: float) -> str:
    """Mélange c1 (poids a) sur c2 : sert aux icônes désactivées."""
    x, y = QColor(c1), QColor(c2)
    return QColor(round(x.red() * a + y.red() * (1 - a)), round(x.green() * a + y.green() * (1 - a)),
                  round(x.blue() * a + y.blue() * (1 - a))).name()


def ui_font(px: int, weight: int = 500) -> QFont:
    f = QFont(theme.UI_FONT)
    f.setPixelSize(px)
    f.setWeight(QFont.Weight(weight))
    f.setHintingPreference(QFont.HintingPreference.PreferNoHinting)
    return f


def disp_font(px: int, weight: int = 600) -> QFont:
    f = QFont(theme.DISPLAY_FONT)
    f.setPixelSize(px)
    f.setWeight(QFont.Weight(weight))
    f.setHintingPreference(QFont.HintingPreference.PreferNoHinting)
    return f


# ── boutons avec icône qui suit le thème ────────────────────────────────────

class IconButton(QPushButton):
    """role : couleur de l'icône (clé de palette) ; 'bg' : fond pour griser l'icône désactivée."""
    def __init__(self, icon_name: str, text: str = "", role: str = "muted", bg: str = "ground",
                 size: int = 18, parent=None):
        super().__init__(text, parent)
        self._name, self._role, self._bg, self._size = icon_name, role, bg, size
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setIconSize(QSize(size, size))
        theme.hub.changed.connect(self.refresh_icon)
        self.refresh_icon()

    def set_icon_name(self, name: str):
        self._name = name
        self.refresh_icon()

    def refresh_icon(self):
        col = T[self._role] if self._role in T else self._role
        bgc = T[self._bg] if self._bg in T else self._bg
        self.setIcon(make_icon(self._name, col, self._size, disabled_color=mix(col, bgc, .38)))


class _IconLabel(QWidget):
    """Petite icône vectorielle peinte (nette à toutes les densités d'écran)."""
    def __init__(self, size: int, parent=None):
        super().__init__(parent)
        self.setFixedSize(size, size)
        self._spec = None

    def set_icon(self, name: str, color: str, width: float = 1.8):
        self._spec = (name, color, width)
        self.update()

    def paintEvent(self, e):
        if self._spec:
            p = QPainter(self)
            draw_icon(p, self._spec[0], self._spec[1], QRectF(self.rect()), self._spec[2])


class SoftCombo(QComboBox):
    """QComboBox dont le chevron est dessiné ici (suit le thème, net en haute densité)."""
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setSizeAdjustPolicy(QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon)
        self.setMinimumContentsLength(8)
        theme.hub.changed.connect(self.update)

    def paintEvent(self, e):
        super().paintEvent(e)
        p = QPainter(self)
        col = T["muted"] if self.isEnabled() else T["faint"]
        draw_icon(p, "chevron", T["accent"] if self.hasFocus() else col,
                  QRectF(self.width() - 28, (self.height() - 16) // 2, 16, 16), 2.2)


class Switch(QCheckBox):
    """Interrupteur animé (remplace la case à cocher)."""
    TW, TH = 40, 24
    M = 5  # marge droite : l'anneau de focus dépasse la piste de 4 px + lissage

    def __init__(self, text="", parent=None):
        super().__init__(text, parent)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self._pos = 0.0
        self._anim = QVariantAnimation(self)
        self._anim.setDuration(160)
        self._anim.setEasingCurve(QEasingCurve.Type.OutCubic)
        self._anim.valueChanged.connect(self._set_pos)
        self.toggled.connect(self._animate)
        self._kb = False
        theme.hub.changed.connect(self.update)

    def _set_pos(self, v):
        self._pos = float(v)
        self.update()

    def _animate(self, on):
        self._anim.stop()
        self._anim.setStartValue(self._pos)
        self._anim.setEndValue(1.0 if on else 0.0)
        self._anim.start()

    def setChecked(self, on):  # pas d'animation quand l'état est restauré par le code
        super().setChecked(on)
        self._anim.stop()
        self._pos = 1.0 if on else 0.0

    def sizeHint(self):
        fm = QFontMetrics(ui_font(14))
        return QSize(fm.horizontalAdvance(self.text()) + self.TW + 16 + self.M, 36)

    def minimumSizeHint(self):
        return self.sizeHint()

    def hitButton(self, pos):
        return self.rect().contains(pos)

    def focusInEvent(self, e):
        self._kb = e.reason() in KEY_REASONS
        super().focusInEvent(e)

    def paintEvent(self, e):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setOpacity(1.0 if self.isEnabled() else .45)
        p.setPen(QColor(T["ink"]))
        p.setFont(ui_font(14))
        p.drawText(QRectF(0, 0, self.width() - self.TW - self.M - 12, self.height()),
                   Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft, self.text())
        track = QRectF(self.width() - self.TW - self.M, (self.height() - self.TH) / 2, self.TW, self.TH)
        off, on = QColor(T["border_hi"]), QColor(T["accent"])
        c = QColor(round(off.red() + (on.red() - off.red()) * self._pos),
                   round(off.green() + (on.green() - off.green()) * self._pos),
                   round(off.blue() + (on.blue() - off.blue()) * self._pos))
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(c)
        p.drawRoundedRect(track, self.TH / 2, self.TH / 2)
        r = self.TH - 8
        x = track.left() + 4 + (self.TW - 8 - r) * self._pos
        p.setBrush(QColor(T["accent_text"] if self._pos > .5 else "#FFFFFF"))
        p.drawEllipse(QRectF(x, track.top() + 4, r, r))
        if self.hasFocus() and self._kb:
            p.setBrush(Qt.BrushStyle.NoBrush)
            p.setPen(QPen(QColor(T["accent"]), 2))
            p.drawRoundedRect(track.adjusted(-3, -3, 3, 3), self.TH / 2 + 3, self.TH / 2 + 3)


# ── sélecteur de type (grille d'onglets avec icônes) ────────────────────────

class TypeSelector(QWidget):
    changed = pyqtSignal(int)
    CELL_H, GAP = 66, 6

    def __init__(self, items, cols=4, parent=None):
        """items : liste de (clé, libellé, nom d'icône)."""
        super().__init__(parent)
        self._items, self._cols = items, cols
        self._rows = -(-len(items) // cols)
        self._compact = False
        self._cur, self._hover, self._kb = 0, -1, False
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.setMouseTracking(True)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self._apply_height()
        self._hl = QRectF()
        self._anim = QVariantAnimation(self)
        self._anim.setDuration(200)
        self._anim.setEasingCurve(QEasingCurve.Type.OutCubic)
        self._anim.valueChanged.connect(self._on_anim)
        self._sync_name()
        theme.hub.changed.connect(self.update)

    @property
    def _cell_h(self) -> int:
        return 46 if self._compact else self.CELL_H

    def _apply_height(self):
        gap = 5 if self._compact else self.GAP
        self.setFixedHeight(self._rows * self._cell_h + (self._rows - 1) * gap + 6)

    def set_compact(self, on: bool):
        """Mode bas de fenêtre : tuiles plus basses (icône + libellé resserrés)."""
        if on == self._compact:
            return
        self._compact = on
        self._apply_height()
        self._hl = self._cell(self._cur)
        self.update()

    def _cell(self, i) -> QRectF:
        gap = 5 if self._compact else self.GAP
        w = (self.width() - (self._cols - 1) * gap) / self._cols
        c, r = i % self._cols, i // self._cols
        return QRectF(c * (w + gap), r * (self._cell_h + gap) + 3, w, self._cell_h)

    def _on_anim(self, v):
        self._hl = v
        self.update()

    def _sync_name(self):
        self.setAccessibleName("Type de contenu")
        self.setAccessibleDescription(self._items[self._cur][1])

    def current_index(self) -> int:
        return self._cur

    def set_current(self, i: int, animate=True, emit=True):
        i = max(0, min(len(self._items) - 1, i))
        if i == self._cur:
            return
        old = self._cell(self._cur)
        self._cur = i
        self._sync_name()
        if animate and self.isVisible():
            self._anim.stop()
            self._anim.setStartValue(old)
            self._anim.setEndValue(self._cell(i))
            self._anim.start()
        else:
            self._anim.stop()
            self._hl = self._cell(i)
        self.update()
        if emit:
            self.changed.emit(i)

    def resizeEvent(self, e):
        self._hl = self._cell(self._cur)

    def _index_at(self, pos) -> int:
        for i in range(len(self._items)):
            if self._cell(i).adjusted(-self.GAP / 2, -self.GAP / 2, self.GAP / 2, self.GAP / 2).contains(QPointF(pos)):
                return i
        return -1

    def mouseMoveEvent(self, e):
        h = self._index_at(e.position())
        if h != self._hover:
            self._hover = h
            self.update()

    def leaveEvent(self, e):
        self._hover = -1
        self.update()

    def mousePressEvent(self, e):
        i = self._index_at(e.position())
        if i >= 0:
            self._kb = False
            self.set_current(i)
            self.setFocus(Qt.FocusReason.MouseFocusReason)

    def focusInEvent(self, e):
        self._kb = e.reason() in KEY_REASONS
        super().focusInEvent(e)
        self.update()

    def focusOutEvent(self, e):
        super().focusOutEvent(e)
        self.update()

    def keyPressEvent(self, e):
        k, n = e.key(), self._cur
        step = {Qt.Key.Key_Left: -1, Qt.Key.Key_Right: 1,
                Qt.Key.Key_Up: -self._cols, Qt.Key.Key_Down: self._cols}.get(k)
        if k == Qt.Key.Key_Home:
            n = 0
        elif k == Qt.Key.Key_End:
            n = len(self._items) - 1
        elif step is not None:
            n = self._cur + step
        else:
            return super().keyPressEvent(e)
        self._kb = True
        self.set_current(n)

    def paintEvent(self, e):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        for i, (_, label, icon) in enumerate(self._items):
            r = self._cell(i)
            sel = i == self._cur
            if not sel:
                hov = i == self._hover
                p.setPen(QPen(QColor(T["border_hi"] if hov else T["border"]), 1))
                p.setBrush(QColor(T["field_hover"] if hov else T["field"]))
                p.drawRoundedRect(r.adjusted(.5, .5, -.5, -.5), 14, 14)
        # pastille de sélection (glisse d'une case à l'autre)
        hl = self._hl if not self._hl.isNull() else self._cell(self._cur)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(T["accent"]))
        p.drawRoundedRect(hl, 14, 14)
        for i, (_, label, icon) in enumerate(self._items):
            r = self._cell(i)
            sel = i == self._cur
            col = T["accent_text"] if sel else (T["ink"] if i == self._hover else T["muted"])
            ic, iy, ty = (18, 6, 25) if self._compact else (22, 12, 38)
            draw_icon(p, icon, col, QRectF(r.center().x() - ic / 2, r.top() + iy, ic, ic), 1.7)
            p.setPen(QColor(col))
            p.setFont(ui_font(13, 650 if sel else 560))
            p.drawText(QRectF(r.left(), r.top() + ty, r.width(), 20 if self._compact else 22),
                       Qt.AlignmentFlag.AlignCenter, label)
        if self.hasFocus() and self._kb:
            p.setBrush(Qt.BrushStyle.NoBrush)
            p.setPen(QPen(QColor(T["sun_lo"] if theme.is_dark() else T["accent"]), 2))
            p.drawRoundedRect(self._cell(self._cur).adjusted(-2, -2, 2, 2), 16, 16)


# ── choix de la forme des modules (tuiles avec aperçu dessiné) ──────────────

class ShapePicker(QWidget):
    """Tuiles qui montrent chaque forme de module sur un petit motif de QR code.
    Flèches / Début / Fin pour changer, Tab pour sortir ; une info-bulle décrit chaque forme."""
    changed = pyqtSignal(str)
    GAP, TILE_H = 8, 78
    M = 6  # marge de dessin pour l'anneau de focus (dépasse la tuile de 4,5 px) + lissage
    # motif 6 x 5 (1 = module plein) : assez de voisins pour que barres et arrondis se voient
    PATTERN = ("110110", "101100", "011011", "110110", "101111")

    def __init__(self, shapes, cols=3, parent=None):
        """shapes : liste de (clé, libellé court, description)."""
        super().__init__(parent)
        self._shapes, self._cols = shapes, cols
        self._rows = -(-len(shapes) // cols)
        self._cur, self._hover, self._kb = 0, -1, False
        self._fg, self._bg = "#000000", "#FFFFFF"
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.setMouseTracking(True)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self.setFixedHeight(self._rows * self.TILE_H + (self._rows - 1) * self.GAP + 2 * self.M)
        self.setAccessibleName("Forme des modules")
        self._sync_name()
        theme.hub.changed.connect(self.update)

    # -- API --------------------------------------------------------------
    def current_key(self) -> str:
        return self._shapes[self._cur][0]

    def set_key(self, key: str, emit=False):
        i = next((n for n, s in enumerate(self._shapes) if s[0] == key), 0)
        if i == self._cur:
            return
        self._cur = i
        self._sync_name()
        self.update()
        if emit:
            self.changed.emit(key)

    def set_colors(self, fg: str, bg: str):
        self._fg, self._bg = fg, bg
        self.update()

    def _sync_name(self):
        self.setAccessibleDescription(self._shapes[self._cur][2])

    # -- géométrie --------------------------------------------------------
    def _cell(self, i) -> QRectF:
        w = (self.width() - 2 * self.M - (self._cols - 1) * self.GAP) / self._cols
        c, r = i % self._cols, i // self._cols
        return QRectF(self.M + c * (w + self.GAP), r * (self.TILE_H + self.GAP) + self.M, w, self.TILE_H)

    def _index_at(self, pos) -> int:
        for i in range(len(self._shapes)):
            if self._cell(i).adjusted(-self.GAP / 2, -self.GAP / 2, self.GAP / 2, self.GAP / 2).contains(QPointF(pos)):
                return i
        return -1

    # -- événements -------------------------------------------------------
    def event(self, e):
        if e.type() == QEvent.Type.ToolTip:
            i = self._index_at(e.pos())
            if i >= 0:
                from PyQt6.QtWidgets import QToolTip
                QToolTip.showText(e.globalPos(), f"{self._shapes[i][1]} : {self._shapes[i][2]}", self)
            else:
                from PyQt6.QtWidgets import QToolTip
                QToolTip.hideText()
            return True
        return super().event(e)

    def mouseMoveEvent(self, e):
        h = self._index_at(e.position())
        if h != self._hover:
            self._hover = h
            self.update()

    def leaveEvent(self, e):
        self._hover = -1
        self.update()

    def mousePressEvent(self, e):
        i = self._index_at(e.position())
        if i >= 0:
            self._kb = False
            self.setFocus(Qt.FocusReason.MouseFocusReason)
            self.set_key(self._shapes[i][0], emit=True)

    def focusInEvent(self, e):
        self._kb = e.reason() in KEY_REASONS
        super().focusInEvent(e)
        self.update()

    def focusOutEvent(self, e):
        super().focusOutEvent(e)
        self.update()

    def keyPressEvent(self, e):
        k, n = e.key(), self._cur
        step = {Qt.Key.Key_Left: -1, Qt.Key.Key_Right: 1,
                Qt.Key.Key_Up: -self._cols, Qt.Key.Key_Down: self._cols}.get(k)
        if k == Qt.Key.Key_Home:
            n = 0
        elif k == Qt.Key.Key_End:
            n = len(self._shapes) - 1
        elif step is not None:
            n = self._cur + step
        else:
            return super().keyPressEvent(e)
        self._kb = True
        self.set_key(self._shapes[max(0, min(len(self._shapes) - 1, n))][0], emit=True)
        self.update()

    # -- dessin -----------------------------------------------------------
    def _draw_modules(self, p: QPainter, key: str, area: QRectF):
        rows, cols = len(self.PATTERN), len(self.PATTERN[0])
        u = min(area.width() / cols, area.height() / rows)
        ox = area.center().x() - u * cols / 2
        oy = area.center().y() - u * rows / 2
        on = {(r, c) for r in range(rows) for c in range(cols) if self.PATTERN[r][c] == "1"}
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(self._fg))

        def box(r, c, w=1, h=1, inset=0.0):
            return QRectF(ox + c * u + inset * u, oy + r * u + inset * u, w * u - 2 * inset * u, h * u - 2 * inset * u)
        if key in ("horizontal", "vertical"):
            vert = key == "vertical"
            for (r, c) in sorted(on):
                prev = (r - 1, c) if vert else (r, c - 1)
                if prev in on:
                    continue
                n = 1
                while ((r + n, c) if vert else (r, c + n)) in on:
                    n += 1
                rect = box(r, c, 1 if vert else n, n if vert else 1, .12)
                rr = u * .38
                p.drawRoundedRect(rect, rr, rr)
            return
        for (r, c) in sorted(on):
            if key == "square":
                p.drawRect(box(r, c))
            elif key == "rounded":
                p.drawRoundedRect(box(r, c), u * .34, u * .34)
            elif key == "circle":
                p.drawEllipse(box(r, c, inset=.04))
            else:  # gapped-square
                p.drawRect(box(r, c, inset=.14))

    def paintEvent(self, e):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setOpacity(1.0 if self.isEnabled() else .45)
        for i, (key, label, _desc) in enumerate(self._shapes):
            r = self._cell(i)
            sel, hov = i == self._cur, i == self._hover
            p.setPen(QPen(QColor(T["accent"] if sel else (T["border_hi"] if hov else T["border"])), 2 if sel else 1))
            p.setBrush(QColor(T["accent_soft"] if sel else (T["field_hover"] if hov else T["field"])))
            p.drawRoundedRect(r.adjusted(1, 1, -1, -1), 12, 12)
            card = QRectF(r.center().x() - 23, r.top() + 9, 46, 40)
            p.setPen(QPen(QColor(T["border_hi"]), 1))
            p.setBrush(QColor(self._bg))
            p.drawRoundedRect(card, 7, 7)
            self._draw_modules(p, key, card.adjusted(6, 5, -6, -5))
            p.setPen(QColor(T["ink"] if sel else T["muted"]))
            p.setFont(ui_font(13, 650 if sel else 560))
            p.drawText(QRectF(r.left(), r.top() + 51, r.width(), 22), Qt.AlignmentFlag.AlignCenter, label)
        if self.hasFocus() and self._kb:
            p.setBrush(Qt.BrushStyle.NoBrush)
            p.setPen(QPen(QColor(T["ink"]), 2))
            p.drawRoundedRect(self._cell(self._cur).adjusted(-3.5, -3.5, 3.5, 3.5), 15, 15)


# ── segments (PNG | SVG) ─────────────────────────────────────────────────────

class Segmented(QWidget):
    """Deux (ou plus) segments, fond sombre de scène ; pastille qui glisse."""
    changed = pyqtSignal(str)

    def __init__(self, options, parent=None):
        super().__init__(parent)
        self._opts = options
        self._cur, self._kb, self._hover = 0, False, -1
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.setMouseTracking(True)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setFixedSize(len(options) * 56 + 8, 34)
        self._x = 0.0
        self._anim = QVariantAnimation(self)
        self._anim.setDuration(180)
        self._anim.setEasingCurve(QEasingCurve.Type.OutCubic)
        self._anim.valueChanged.connect(self._set_x)
        self.setAccessibleName("Format d'enregistrement")
        self._x = self._seg_x(0)

    def _seg_x(self, i):
        return 4 + i * 56

    def _set_x(self, v):
        self._x = float(v)
        self.update()

    def current(self) -> str:
        return self._opts[self._cur][0]

    def set_current(self, key: str, emit=False):
        idx = next((i for i, o in enumerate(self._opts) if o[0] == key), 0)
        if idx == self._cur:
            return
        self._cur = idx
        if self.isVisible():
            self._anim.stop()
            self._anim.setStartValue(self._x)
            self._anim.setEndValue(float(self._seg_x(idx)))
            self._anim.start()
        else:
            self._x = float(self._seg_x(idx))
        self.update()
        if emit:
            self.changed.emit(key)

    def mouseMoveEvent(self, e):
        h = int((e.position().x() - 4) // 56)
        h = h if 0 <= h < len(self._opts) else -1
        if h != self._hover:
            self._hover = h
            self.update()

    def leaveEvent(self, e):
        self._hover = -1
        self.update()

    def mousePressEvent(self, e):
        i = int((e.position().x() - 4) // 56)
        if 0 <= i < len(self._opts):
            self._kb = False
            self.set_current(self._opts[i][0], emit=True)

    def focusInEvent(self, e):
        self._kb = e.reason() in KEY_REASONS
        super().focusInEvent(e)
        self.update()

    def focusOutEvent(self, e):
        super().focusOutEvent(e)
        self.update()

    def keyPressEvent(self, e):
        d = {Qt.Key.Key_Left: -1, Qt.Key.Key_Right: 1, Qt.Key.Key_Up: -1, Qt.Key.Key_Down: 1}.get(e.key())
        if d is None:
            return super().keyPressEvent(e)
        self._kb = True
        i = max(0, min(len(self._opts) - 1, self._cur + d))
        self.set_current(self._opts[i][0], emit=True)

    def paintEvent(self, e):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setPen(QPen(with_alpha("#FFFFFF", .22), 1))
        p.setBrush(with_alpha("#FFFFFF", .08))
        p.drawRoundedRect(QRectF(.5, .5, self.width() - 1, self.height() - 1), 17, 17)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(T["sun"]))
        p.drawRoundedRect(QRectF(self._x, 4, 56, 26), 13, 13)
        for i, (_, label) in enumerate(self._opts):
            sel = i == self._cur
            p.setPen(QColor(T["sun_text"] if sel else (T["stage_text"] if i == self._hover else T["stage_muted"])))
            p.setFont(ui_font(13, 700))
            p.drawText(QRectF(self._seg_x(i), 4, 56, 26), Qt.AlignmentFlag.AlignCenter, label)
        if self.hasFocus() and self._kb:
            p.setBrush(Qt.BrushStyle.NoBrush)
            p.setPen(QPen(QColor("#FFFFFF"), 2))
            p.drawRoundedRect(QRectF(1, 1, self.width() - 2, self.height() - 2), 16, 16)


# ── pastilles de couleur ─────────────────────────────────────────────────────

class SwatchPicker(QWidget):
    """Pastilles prédéfinies + une pastille « personnalisée » (sélecteur système)."""
    color_changed = pyqtSignal(str)
    D, GAP = 28, 9
    M = 9  # marge de dessin : anneau de sélection (r+5) et anneau de focus (r+7,5) + 1 px de lissage restent dans le widget

    def __init__(self, presets, initial, title="Choisir une couleur", parent=None):
        """presets : liste de (hex, nom)."""
        super().__init__(parent)
        self._presets, self._title = presets, title
        self._color = initial.lower()
        self._focus, self._hover, self._kb = 0, -1, False
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.setMouseTracking(True)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setFixedHeight(self.D + 2 * self.M)
        self.setMinimumWidth(2 * self.M + (len(presets) + 1) * self.D + len(presets) * self.GAP)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self.setAccessibleName(title)
        self._sync_tip()
        theme.hub.changed.connect(self.update)

    def _sync_tip(self):
        self.setToolTip(f"{self._title} : {self._color.upper()}")

    def color(self) -> str:
        return self._color

    def set_color(self, color: str):
        self._color = color.lower()
        self._sync_tip()
        self.update()

    def _is_custom(self) -> bool:
        return self._color not in [c.lower() for c, _ in self._presets]

    def _rect(self, i) -> QRectF:
        return QRectF(self.M + i * (self.D + self.GAP), self.M, self.D, self.D)

    def _index_at(self, pos) -> int:
        for i in range(len(self._presets) + 1):
            if self._rect(i).adjusted(-3, -4, 3, 4).contains(QPointF(pos)):
                return i
        return -1

    def _activate(self, i):
        if i < len(self._presets):
            self.set_color(self._presets[i][0])
            self.color_changed.emit(self._color)
        else:
            c = QColorDialog.getColor(QColor(self._color), self, self._title)
            if c.isValid():
                self.set_color(c.name())
                self.color_changed.emit(self._color)

    def mouseMoveEvent(self, e):
        h = self._index_at(e.position())
        if h != self._hover:
            self._hover = h
            if h >= 0:
                self.setToolTip(self._presets[h][1] if h < len(self._presets) else "Autre couleur…")
            else:
                self._sync_tip()
            self.update()

    def leaveEvent(self, e):
        self._hover = -1
        self._sync_tip()
        self.update()

    def mousePressEvent(self, e):
        i = self._index_at(e.position())
        if i >= 0:
            self._focus, self._kb = i, False
            self.setFocus(Qt.FocusReason.MouseFocusReason)
            self._activate(i)

    def focusInEvent(self, e):
        self._kb = e.reason() in KEY_REASONS
        super().focusInEvent(e)
        self.update()

    def focusOutEvent(self, e):
        super().focusOutEvent(e)
        self.update()

    def keyPressEvent(self, e):
        n = len(self._presets) + 1
        k = e.key()
        if k in (Qt.Key.Key_Left, Qt.Key.Key_Up):
            self._focus = max(0, self._focus - 1)
        elif k in (Qt.Key.Key_Right, Qt.Key.Key_Down):
            self._focus = min(n - 1, self._focus + 1)
        elif k in (Qt.Key.Key_Space, Qt.Key.Key_Return, Qt.Key.Key_Enter):
            self._activate(self._focus)
        else:
            return super().keyPressEvent(e)
        self._kb = True
        self.update()

    def paintEvent(self, e):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setOpacity(1.0 if self.isEnabled() else .35)
        n = len(self._presets)
        for i in range(n + 1):
            r = self._rect(i)
            custom = i == n
            sel = (self._is_custom() if custom else self._color == self._presets[i][0].lower())
            hov = i == self._hover and self.isEnabled()
            rr = r.adjusted(-1, -1, 1, 1) if hov else r
            if custom and not self._is_custom():
                g = QConicalGradient(rr.center(), 90)
                for stop, col in ((0, "#FF6B6B"), (.2, "#FFC43D"), (.4, "#5FD3A1"), (.6, "#4DA3FF"),
                                  (.8, "#B26BFF"), (1, "#FF6B6B")):
                    g.setColorAt(stop, QColor(col))
                p.setPen(Qt.PenStyle.NoPen)
                p.setBrush(g)
                p.drawEllipse(rr)
                p.setBrush(QColor(T["panel"]))
                p.drawEllipse(rr.adjusted(5, 5, -5, -5))
                draw_icon(p, "plus", T["muted"], QRectF(r.center().x() - 7, r.center().y() - 7, 14, 14), 2.4)
            else:
                fill = QColor(self._color if custom else self._presets[i][0])
                p.setPen(QPen(QColor(T["border_hi"]), 1))
                p.setBrush(fill)
                p.drawEllipse(rr)
                if sel:
                    chk = "#FFFFFF" if fill.lightnessF() < .62 else T["swatch_check"]
                    draw_icon(p, "check", chk, QRectF(r.center().x() - 8, r.center().y() - 8, 16, 16), 2.6)
            if sel:
                p.setPen(QPen(QColor(T["accent"]), 2))
                p.setBrush(Qt.BrushStyle.NoBrush)
                p.drawEllipse(r.adjusted(-4, -4, 4, 4))
            if self.hasFocus() and self._kb and i == self._focus:
                p.setPen(QPen(QColor(T["ink"]), 2, Qt.PenStyle.DotLine))
                p.setBrush(Qt.BrushStyle.NoBrush)
                p.drawEllipse(r.adjusted(-6.5, -6.5, 6.5, 6.5))


# ── zone de dépôt du logo ────────────────────────────────────────────────────

class DropZone(QWidget):
    clicked = pyqtSignal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self._px = None
        self._drag = self._hover = self._kb = False
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setFixedHeight(104)
        self.setMouseTracking(True)
        self.setAccessibleName("Logo : cliquer pour choisir une image")
        theme.hub.changed.connect(self.update)

    def set_logo_pixmap(self, px):
        self._px = px
        self.update()

    def set_drag(self, on: bool):
        if on != self._drag:
            self._drag = on
            self.update()

    def enterEvent(self, e):
        self._hover = True
        self.update()

    def leaveEvent(self, e):
        self._hover = False
        self.update()

    def mouseReleaseEvent(self, e):
        if e.button() == Qt.MouseButton.LeftButton and self.rect().contains(e.position().toPoint()):
            self.clicked.emit()

    def focusInEvent(self, e):
        self._kb = e.reason() in KEY_REASONS
        super().focusInEvent(e)
        self.update()

    def focusOutEvent(self, e):
        super().focusOutEvent(e)
        self.update()

    def keyPressEvent(self, e):
        if e.key() in (Qt.Key.Key_Space, Qt.Key.Key_Return, Qt.Key.Key_Enter):
            self.clicked.emit()
        else:
            super().keyPressEvent(e)

    def paintEvent(self, e):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        r = QRectF(self.rect()).adjusted(1.5, 1.5, -1.5, -1.5)
        active = self._drag or self._hover
        p.setBrush(QColor(T["accent_soft"]) if active else Qt.BrushStyle.NoBrush)
        if self._px is not None and not self._drag:
            pen = QPen(QColor(T["border_hi"] if self._hover else T["border"]), 1)
        else:
            pen = QPen(QColor(T["accent"] if active else T["border_hi"]), 1.6, Qt.PenStyle.CustomDashLine)
            pen.setDashPattern([4, 3.2])
        p.setPen(pen)
        p.drawRoundedRect(r, 16, 16)
        if self._px is not None:
            sz = self._px.deviceIndependentSize()
            p.drawPixmap(QPointF((self.width() - sz.width()) / 2, (self.height() - sz.height()) / 2), self._px)
            if self._hover or self._drag:
                lab = "Déposer pour remplacer" if self._drag else "Remplacer"
                p.setFont(ui_font(13, 650))
                fm = QFontMetrics(p.font())
                w = fm.horizontalAdvance(lab) + 22
                pill = QRectF((self.width() - w) / 2, self.height() - 30, w, 22)
                p.setPen(Qt.PenStyle.NoPen)
                p.setBrush(QColor(T["accent"]))
                p.drawRoundedRect(pill, 11, 11)
                p.setPen(QColor(T["accent_text"]))
                p.drawText(pill, Qt.AlignmentFlag.AlignCenter, lab)
        else:
            draw_icon(p, "image", T["accent"] if active else T["muted"], QRectF(self.width() / 2 - 13, 16, 26, 26))
            p.setPen(QColor(T["ink"]))
            p.setFont(ui_font(14, 650))
            p.drawText(QRectF(0, 46, self.width(), 22), Qt.AlignmentFlag.AlignCenter,
                       "Déposez l'image ici" if self._drag else "Glissez votre logo ici")
            p.setPen(QColor(T["muted"]))
            p.setFont(ui_font(13, 500))
            p.drawText(QRectF(0, 67, self.width(), 20), Qt.AlignmentFlag.AlignCenter, "ou cliquez pour parcourir")
        if self.hasFocus() and self._kb:
            p.setBrush(Qt.BrushStyle.NoBrush)
            p.setPen(QPen(QColor(T["accent"]), 2))
            p.drawRoundedRect(QRectF(self.rect()).adjusted(0, 0, -1, -1), 17, 17)


# ── notices ──────────────────────────────────────────────────────────────────

class Notice(QFrame):
    """Bandeau d'information : kind = 'error' | 'warn' | 'hint'. Masqué quand le texte est vide."""
    def __init__(self, stage=False, parent=None):
        super().__init__(parent)
        self._stage = stage
        self.setObjectName("stageNotice" if stage else "notice")
        self._kind = "hint"
        self.setProperty("kind", "hint")
        lay = QHBoxLayout(self)
        lay.setContentsMargins(11, 8, 12, 8)
        lay.setSpacing(9)
        self._icon = _IconLabel(18)
        self._icon.setFixedSize(18, 18)
        self._label = QLabel()
        self._label.setWordWrap(True)
        self._label.setTextInteractionFlags(Qt.TextInteractionFlag.NoTextInteraction)
        lay.addWidget(self._icon, 0, Qt.AlignmentFlag.AlignTop)
        lay.addWidget(self._label, 1)
        self.setVisible(False)
        theme.hub.changed.connect(self._refresh_icon)

    def kind(self):
        return self._kind

    def set_kind(self, kind: str):
        if kind != self._kind:
            self._kind = kind
            self.setProperty("kind", kind)
            self.style().unpolish(self)
            self.style().polish(self)
            self._label.style().unpolish(self._label)
            self._label.style().polish(self._label)
        self._refresh_icon()

    def _refresh_icon(self):
        if self._stage:
            col = {"error": T["stage_err_text"], "warn": T["stage_warn_text"]}.get(self._kind, T["stage_muted"])
        else:
            col = {"error": T["err"], "warn": T["warn"]}.get(self._kind, T["muted"])
        name = {"error": "alert", "warn": "alert"}.get(self._kind, "info")
        self._icon.set_icon(name, col, 1.9)

    def setText(self, text: str):
        self._label.setText(text)
        self.setVisible(bool(text))

    def text(self) -> str:
        return self._label.text()


# ── notification (toast) ─────────────────────────────────────────────────────

class Toast(QWidget):
    """Pastille de confirmation : apparaît en fondu, en bas de la scène juste au-dessus des boutons, puis disparaît."""
    def __init__(self, parent):
        super().__init__(parent)
        self._title, self._detail, self._kind = "", "", "ok"
        self._fx = QGraphicsOpacityEffect(self)
        self._fx.setOpacity(0.0)
        self.setGraphicsEffect(self._fx)
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        self._base = QPointF(0, 0)
        self._in = QVariantAnimation(self)
        self._in.setDuration(260)
        self._in.setEasingCurve(QEasingCurve.Type.OutCubic)
        self._in.setStartValue(0.0)
        self._in.setEndValue(1.0)
        self._in.valueChanged.connect(self._on_in)
        self._out = QVariantAnimation(self)
        self._out.setDuration(320)
        self._out.setEasingCurve(QEasingCurve.Type.InCubic)
        self._out.setStartValue(1.0)
        self._out.setEndValue(0.0)
        self._out.valueChanged.connect(self._on_out)
        self._out.finished.connect(self.hide)
        self._hold = QTimer(self)
        self._hold.setSingleShot(True)
        self._hold.timeout.connect(self._out.start)
        self.hide()

    def _on_in(self, v):
        self._fx.setOpacity(float(v))
        self.move(int(self._base.x()), int(self._base.y() - 14 * (1 - float(v))))

    def _on_out(self, v):
        self._fx.setOpacity(float(v))

    def show_message(self, title: str, detail: str, kind: str, anchor: QRectF, hold_ms: int = 2800):
        self._title, self._detail, self._kind = title, detail, kind
        fm_t, fm_d = QFontMetrics(ui_font(14, 700)), QFontMetrics(ui_font(13, 500))
        maxw = max(220, int(anchor.width()) - 40)
        d = fm_d.elidedText(detail, Qt.TextElideMode.ElideMiddle, maxw - 80) if detail else ""
        self._detail = d
        w = 20 + 28 + 12 + max(fm_t.horizontalAdvance(title), fm_d.horizontalAdvance(d)) + 22
        h = 56 if d else 46
        self.setFixedSize(int(min(w, maxw)), h)
        # `anchor` : zone de la scène dont le bas est le haut des boutons d'action ; la pastille s'y pose,
        # centrée, juste au-dessus des boutons (jamais sur un contrôle principal)
        self._base = QPointF(anchor.center().x() - self.width() / 2, anchor.bottom() - self.height() - 8)
        self._out.stop()
        self._hold.stop()
        self.raise_()
        self.show()
        self._in.stop()
        self._in.start()
        self._hold.start(hold_ms)
        self.update()

    def paintEvent(self, e):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        r = QRectF(self.rect())
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(T["toast_bg"]))
        rad = r.height() / 2 if r.height() < 50 else 24
        p.drawRoundedRect(r, rad, rad)
        ok = self._kind == "ok"
        circ = QRectF(14, (r.height() - 28) / 2, 28, 28)
        p.setBrush(QColor(T["toast_ok"] if ok else T["toast_err"]) if self._kind != "info" else QColor(T["sun"]))
        p.drawEllipse(circ)
        name = "check" if ok else ("alert" if self._kind == "error" else "info")
        draw_icon(p, name, T["toast_icon"], QRectF(circ.center().x() - 8, circ.center().y() - 8, 16, 16), 2.4)
        tx = 14 + 28 + 12
        p.setPen(QColor(T["toast_text"]))
        if self._detail:
            p.setFont(ui_font(14, 700))
            p.drawText(QRectF(tx, 8, r.width() - tx - 12, 20), Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft, self._title)
            p.setFont(ui_font(13, 500))
            c = QColor(T["toast_text"])
            c.setAlphaF(.72)
            p.setPen(c)
            p.drawText(QRectF(tx, 28, r.width() - tx - 12, 18), Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft, self._detail)
        else:
            p.setFont(ui_font(14, 700))
            p.drawText(QRectF(tx, 0, r.width() - tx - 12, r.height()), Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft, self._title)


# ── voile du tiroir ──────────────────────────────────────────────────────────

class Scrim(QWidget):
    """Voile sombre derrière le tiroir : un clic dessus le ferme."""
    clicked = pyqtSignal()

    def __init__(self, parent):
        super().__init__(parent)
        self.setCursor(Qt.CursorShape.ArrowCursor)
        self.hide()

    def paintEvent(self, e):
        p = QPainter(self)
        p.fillRect(self.rect(), QColor(*T["scrim"]))

    def mousePressEvent(self, e):
        self.clicked.emit()
        e.accept()


# ── marque ───────────────────────────────────────────────────────────────────

def paint_brand(p: QPainter, size: float, tile: str, fg: str, dots: str):
    """Dessine la marque (carré arrondi + motif de QR) dans un carré de côté `size`."""
    s = size / 36.0
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(QColor(tile))
    p.drawRoundedRect(QRectF(0, 0, size, size), 10 * s, 10 * s)
    pen = QPen(QColor(fg), 2.4 * s)
    pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
    for (x, y) in ((6, 6), (20, 6), (6, 20)):
        p.setPen(pen)
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.drawRoundedRect(QRectF((x + 1.2) * s, (y + 1.2) * s, 7.6 * s, 7.6 * s), 2.2 * s, 2.2 * s)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(fg))
        p.drawRoundedRect(QRectF((x + 3.6) * s, (y + 3.6) * s, 2.8 * s, 2.8 * s), 1 * s, 1 * s)
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(QColor(dots))
    for (x, y) in ((20.5, 20.5), (26, 20.5), (20.5, 26), (26, 26)):
        p.drawRoundedRect(QRectF(x * s, y * s, 3.8 * s, 3.8 * s), 1.2 * s, 1.2 * s)


def app_icon() -> QIcon:
    """Icône de l'application : la marque dessinée en vectoriel à chaque taille (16 à 256), pas réduite d'un PNG."""
    ic = QIcon()
    for s in (16, 20, 24, 32, 40, 48, 64, 96, 128, 256):
        px = QPixmap(s, s)
        px.fill(Qt.GlobalColor.transparent)
        p = QPainter(px)
        paint_brand(p, s, *theme.APP_ICON_COLORS)
        p.end()
        ic.addPixmap(px)
    return ic


class BrandMark(QWidget):
    def __init__(self, size=38, parent=None):
        super().__init__(parent)
        self.setFixedSize(size, size)
        theme.hub.changed.connect(self.update)

    def paintEvent(self, e):
        p = QPainter(self)
        paint_brand(p, self.width(), T["accent"], T["accent_text"], T["brand_dots"])
