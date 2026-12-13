#!/usr/bin/env python3
"""Régénère assets/icon.ico (16..256, chaque taille dessinée en vectoriel) et assets/icon.png (256) :
python tests/make_icon.py"""
import os, struct, sys, io
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from PyQt6.QtWidgets import QApplication
from PyQt6.QtGui import QImage, QPainter, QColor
from PyQt6.QtCore import QBuffer, QIODevice
app = QApplication([])
from ui.widgets import paint_brand
from ui.theme import APP_ICON_COLORS

SIZES = (16, 20, 24, 32, 40, 48, 64, 96, 128, 256)


def render(s):
    img = QImage(s, s, QImage.Format.Format_ARGB32)
    img.fill(QColor(0, 0, 0, 0))
    p = QPainter(img)
    paint_brand(p, s, *APP_ICON_COLORS)
    p.end()
    return img


def png_bytes(img):
    b = QBuffer()
    b.open(QIODevice.OpenModeFlag.WriteOnly)
    img.save(b, "PNG")
    return bytes(b.data())


frames = [(s, png_bytes(render(s))) for s in SIZES]
head = struct.pack("<HHH", 0, 1, len(frames))
off = 6 + 16 * len(frames)
entries, blobs = b"", b""
for s, data in frames:
    entries += struct.pack("<BBBBHHII", s % 256, s % 256, 0, 0, 1, 32, len(data), off + len(blobs))
    blobs += data
open(os.path.join(ROOT, "assets", "icon.ico"), "wb").write(head + entries + blobs)
render(256).save(os.path.join(ROOT, "assets", "icon.png"))
print("ok", [s for s, _ in frames])
