# -*- coding: utf-8 -*-
"""Render SORT brand assets: assets/icon.png, assets/sort.ico, and assets/logo_concepts.png.

Run with OSGeo4W Python (offscreen):
    set QT_QPA_PLATFORM=offscreen
    C:\\OSGeo4W\\bin\\python-qgis.bat scripts/build_brand_assets.py
"""

import os
import re
import struct
import sys

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from qgis.PyQt.QtCore import QBuffer, QByteArray, QIODevice, QRectF, Qt
from qgis.PyQt.QtGui import QColor, QFont, QFontDatabase, QGuiApplication, QImage, QPainter, QPen
from qgis.PyQt.QtSvg import QSvgRenderer

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
ASSETS = os.path.join(ROOT, "assets")


def render_svg(svg_bytes, size):
    img = QImage(size, size, QImage.Format.Format_ARGB32)
    img.fill(Qt.GlobalColor.transparent)
    renderer = QSvgRenderer(QByteArray(svg_bytes))
    p = QPainter(img)
    p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
    renderer.render(p, QRectF(0, 0, size, size))
    p.end()
    return img


def qimage_to_png_bytes(img):
    ba = QByteArray()
    buf = QBuffer(ba)
    buf.open(QIODevice.OpenModeFlag.WriteOnly)
    img.save(buf, "PNG")
    buf.close()
    return bytes(ba)


def write_ico(svg_bytes, out_path, sizes=(16, 20, 24, 32, 40, 48, 64, 128, 256)):
    frames = []
    for sz in sizes:
        png = qimage_to_png_bytes(render_svg(svg_bytes, sz))
        frames.append((sz, png))
    header = struct.pack("<HHH", 0, 1, len(frames))
    offset = 6 + 16 * len(frames)
    entries = []
    blobs = []
    for sz, png in frames:
        w_byte = 0 if sz >= 256 else sz
        h_byte = 0 if sz >= 256 else sz
        entries.append(struct.pack("<BBBBHHII", w_byte, h_byte, 0, 0, 1, 32, len(png), offset))
        blobs.append(png)
        offset += len(png)
    with open(out_path, "wb") as f:
        f.write(header)
        for e in entries:
            f.write(e)
        for b in blobs:
            f.write(b)


def load_studio_svgs():
    studio_path = os.path.join(ASSETS, "logo-studio.html")
    with open(studio_path, "r", encoding="utf-8") as f:
        text = f.read()
    concepts = re.findall(
        r"id:\s*'([^']+)',.*?title:\s*'([^']+)'.*?svg:\s*`(<svg[\s\S]*?</svg>)`",
        text,
        re.DOTALL,
    )
    siblings = re.findall(
        r"name:\s*'([^']+)',\s*svg:\s*`(<svg[\s\S]*?</svg>)`",
        text,
        re.DOTALL,
    )
    return concepts, siblings


def load_system_font():
    family = "Segoe UI"
    for fname in ("segoeui.ttf", "segoeuib.ttf", "arial.ttf", "arialbd.ttf"):
        fpath = os.path.join(r"C:\Windows\Fonts", fname)
        if os.path.isfile(fpath):
            fid = QFontDatabase.addApplicationFont(fpath)
            fams = QFontDatabase.applicationFontFamilies(fid)
            if fams:
                family = fams[0]
    return family


def render_concept_sheet(out_path):
    font_family = load_system_font()
    concepts, siblings = load_studio_svgs()
    w, h = 1140, 470
    canvas = QImage(w, h, QImage.Format.Format_ARGB32)
    canvas.fill(QColor("#eef1f5"))
    p = QPainter(canvas)
    p.setRenderHint(QPainter.RenderHint.Antialiasing, True)

    p.setPen(QColor("#0f1722"))
    p.setFont(QFont(font_family, 14, QFont.Weight.Bold))
    p.drawText(24, 34, "SORT — GeoTools Logo Finalists (Dark & Light · 64 / 32 / 16 px)")

    pad_x, pad_y = 24, 54
    card_w, card_h, gap = 348, 250, 24
    for idx, (cid, title, svg) in enumerate(concepts):
        x = pad_x + idx * (card_w + gap)
        y = pad_y
        is_primary = cid == "V3-N1"
        p.setPen(QPen(QColor("#fa1228" if is_primary else "#d4dbe4"), 2.0 if is_primary else 1.0))
        p.setBrush(QColor("#ffffff"))
        p.drawRoundedRect(x, y, card_w, card_h, 10, 10)

        p.setPen(QColor("#0f1722"))
        p.setFont(QFont(font_family, 10, QFont.Weight.Bold))
        tag = " [PRIMARY]" if cid == "V3-N1" else (" [ALT]" if cid == "V5-N2B" else "")
        p.drawText(x + 14, y + 24, title + tag)

        svg_bytes = svg.encode("utf-8")
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor("#13161b"))
        p.drawRoundedRect(x + 14, y + 36, card_w - 28, 92, 8, 8)
        for sx, sz in ((32, 64), (126, 32), (186, 16)):
            p.drawImage(x + sx, y + 36 + (92 - sz) // 2, render_svg(svg_bytes, sz))

        p.setBrush(QColor("#eef1f5"))
        p.drawRoundedRect(x + 14, y + 138, card_w - 28, 92, 8, 8)
        for sx, sz in ((32, 64), (126, 32), (186, 16)):
            p.drawImage(x + sx, y + 138 + (92 - sz) // 2, render_svg(svg_bytes, sz))

    ly = pad_y + card_h + 18
    p.setPen(QPen(QColor("#2a303b"), 1.0))
    p.setBrush(QColor("#13161b"))
    p.drawRoundedRect(24, ly, w - 48, 130, 10, 10)
    p.setPen(QColor("#b6c0cb"))
    p.setFont(QFont(font_family, 10, QFont.Weight.Bold))
    p.drawText(42, ly + 28, "GeoTools Family Lineup (48 px on Dark Studio Header):")

    primary_svg = next(svg for cid, _, svg in concepts if cid == "V3-N1").encode("utf-8")
    all_apps = [(n, s.encode("utf-8")) for n, s in siblings] + [("SORT", primary_svg)]
    sx = 48
    for name, sbytes in all_apps:
        p.drawImage(sx, ly + 44, render_svg(sbytes, 48))
        p.setPen(QColor("#fa1228" if name == "SORT" else "#9aa5b4"))
        p.setFont(QFont(font_family, 8, QFont.Weight.Bold if name == "SORT" else QFont.Weight.Normal))
        p.drawText(QRectF(sx - 34, ly + 96, 116, 24), Qt.AlignmentFlag.AlignCenter, name)
        sx += 130

    p.end()
    canvas.save(out_path, "PNG")


def main():
    _app = QGuiApplication(sys.argv)
    icon_svg_path = os.path.join(ASSETS, "icon.svg")
    with open(icon_svg_path, "rb") as f:
        svg_bytes = f.read()

    icon_png = os.path.join(ASSETS, "icon.png")
    render_svg(svg_bytes, 256).save(icon_png, "PNG")

    ico_path = os.path.join(ASSETS, "sort.ico")
    write_ico(svg_bytes, ico_path)

    sheet_path = os.path.join(ASSETS, "logo_concepts.png")
    render_concept_sheet(sheet_path)
    print("Generated:", icon_png, ico_path, sheet_path)


if __name__ == "__main__":
    main()
