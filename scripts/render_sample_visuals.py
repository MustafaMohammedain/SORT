# -*- coding: utf-8 -*-
"""Render reproducible sample-data visualizations and Light/Dark SORT Desktop screenshots.

Produces:
- docs/assets/img/sample-atlas.png          (2x4 contact sheet of all 8 showcase layers)
- docs/assets/img/compare-orders.png        (2x2 real-data order-path comparisons)
- docs/assets/img/desktop-preview.png       (Redesigned SORT Desktop — Light theme)
- docs/assets/img/desktop-preview-dark.png  (Redesigned SORT Desktop — Dark theme)

Run with:
    .venv-desktop\\Scripts\\python.exe scripts/render_sample_visuals.py
"""

import math
import os
import sys
import time

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, ROOT)

import numpy as np
import rasterio
import shapely
from PySide6.QtCore import QPointF, QRectF, QSettings, Qt
from PySide6.QtGui import (
    QBrush,
    QColor,
    QFont,
    QFontMetrics,
    QImage,
    QPainter,
    QPainterPath,
    QPen,
    QPolygonF,
)
from PySide6.QtWidgets import QApplication

from sort_desktop import theme
from sort_desktop.app import APP_NAME, ORG, MainWindow
from sort_desktop.data import read_vector
from sort_desktop.runner import run_sort
from sort_toolkit.core import spec as S

SIMPLE = os.path.join(ROOT, "sample_data", "points_simple.gpkg")
PACK = os.path.join(ROOT, "sample_data", "sort_demo_pack.gpkg")
DEM = os.path.join(ROOT, "sample_data", "sort_demo_dem.tif")
IMG_DIR = os.path.join(ROOT, "docs", "assets", "img")


def _geom_bounds(geoms):
    valid = [g for g in geoms if g is not None and not g.is_empty]
    b = shapely.total_bounds(np.array(valid, dtype=object))
    return tuple(float(v) for v in b)


def _draw_geoms(p, geoms, rect, fill_col, line_col, pt_radius=3.2):
    xmin, ymin, xmax, ymax = _geom_bounds(geoms)
    w = max(xmax - xmin, 1e-6)
    h = max(ymax - ymin, 1e-6)
    pad = 16.0
    scale = min((rect.width() - 2 * pad) / w, (rect.height() - 2 * pad) / h)
    cx, cy = (xmin + xmax) / 2.0, (ymin + ymax) / 2.0
    rcx, rcy = rect.center().x(), rect.center().y()

    def to_px(x, y):
        return QPointF(rcx + (x - cx) * scale, rcy - (y - cy) * scale)

    def draw_one(g):
        if g is None or g.is_empty:
            return
        t = g.geom_type
        if t == "Point":
            q = to_px(g.x, g.y)
            p.setPen(QPen(QColor("#ffffff"), 1.0))
            p.setBrush(QBrush(line_col))
            p.drawEllipse(q, pt_radius, pt_radius)
        elif t == "Polygon":
            path = QPainterPath()
            path.setFillRule(Qt.FillRule.OddEvenFill)
            ext = [to_px(x, y) for x, y in np.asarray(g.exterior.coords)[:, :2]]
            path.addPolygon(QPolygonF(ext))
            path.closeSubpath()
            for r in g.interiors:
                inn = [to_px(x, y) for x, y in np.asarray(r.coords)[:, :2]]
                path.addPolygon(QPolygonF(inn))
                path.closeSubpath()
            p.setPen(QPen(line_col, 1.1))
            p.setBrush(QBrush(fill_col))
            p.drawPath(path)
        elif t in ("LineString", "LinearRing"):
            pts = [to_px(x, y) for x, y in np.asarray(g.coords)[:, :2]]
            p.setPen(QPen(line_col, 2.2))
            p.setBrush(Qt.BrushStyle.NoBrush)
            p.drawPolyline(QPolygonF(pts))
        elif hasattr(g, "geoms"):
            for part in g.geoms:
                draw_one(part)

    for g in geoms:
        draw_one(g)
    return to_px


def _draw_arrow(p, a, b, color):
    dx, dy = b.x() - a.x(), b.y() - a.y()
    length = math.hypot(dx, dy)
    if length < 16:
        return
    ux, uy = dx / length, dy / length
    mx, my = a.x() + dx * 0.54, a.y() + dy * 0.54
    sz = 5.5
    tip = QPointF(mx + ux * sz, my + uy * sz)
    left = QPointF(mx - uy * sz * 0.55, my + ux * sz * 0.55)
    right = QPointF(mx + uy * sz * 0.55, my - ux * sz * 0.55)
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(QBrush(color))
    p.drawPolygon(QPolygonF([tip, left, right]))


def _draw_outcome_path(p, outcome, to_px, show_labels=True, max_labels=48):
    gcolors = [QColor("#d42029"), QColor("#1b7f79"), QColor("#2b6cb0"), QColor("#c97a16")]
    runs, key = [], object()
    for it in outcome.items:
        if it.group != key:
            runs.append((it.group_label, []))
            key = it.group
        if it.point is not None:
            runs[-1][1].append((it.point[0], it.point[1], str(it.label)))
    multi = len(runs) > 1
    font = QFont(theme.load_fonts(), 8)
    font.setBold(True)
    fm = QFontMetrics(font)
    p.setFont(font)
    placed = []
    left_n = max_labels
    for ridx, (_, pts) in enumerate(runs):
        col = gcolors[ridx % len(gcolors)] if multi else QColor("#d42029")
        screen = [(to_px(x, y), lab) for x, y, lab in pts]
        if len(screen) > 1:
            pen = QPen(col, 2.0)
            pen.setCapStyle(Qt.PenCapStyle.RoundCap)
            pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
            p.setPen(pen)
            p.setBrush(Qt.BrushStyle.NoBrush)
            p.drawPolyline(QPolygonF([q for q, _ in screen]))
            for (a, _), (b, _) in zip(screen, screen[1:]):
                _draw_arrow(p, a, b, col)
        for i, (q, lab) in enumerate(screen):
            if i == 0:
                p.setPen(QPen(col, 2.0))
                p.setBrush(QBrush(QColor("#ffffff")))
                p.drawEllipse(q, 5.5, 5.5)
                p.setPen(Qt.PenStyle.NoPen)
                p.setBrush(QBrush(col))
                p.drawEllipse(q, 2.8, 2.8)
            elif i == len(screen) - 1:
                p.setPen(QPen(QColor("#ffffff"), 1.2))
                p.setBrush(QBrush(QColor("#1d7543")))
                p.drawRoundedRect(QRectF(q.x() - 3.6, q.y() - 3.6, 7.2, 7.2), 1.8, 1.8)
            else:
                p.setPen(QPen(QColor("#ffffff"), 1.0))
                p.setBrush(QBrush(col if multi else QColor("#0e1b24")))
                p.drawEllipse(q, 2.8, 2.8)
            if show_labels and left_n > 0:
                w = fm.horizontalAdvance(lab) + 7
                h = fm.height() + 2
                box = None
                for dx, dy in ((5, -h - 2), (5, 4), (-w - 5, -h - 2), (-w - 5, 4)):
                    cand = QRectF(q.x() + dx, q.y() + dy, w, h)
                    if not any(cand.intersects(r) for r in placed):
                        box = cand
                        break
                if box is not None:
                    placed.append(box)
                    left_n -= 1
                    p.setPen(QPen(QColor("#cfd8de"), 0.8))
                    p.setBrush(QBrush(QColor(255, 255, 255, 232)))
                    p.drawRoundedRect(box, 3.5, 3.5)
                    p.setPen(QColor("#0e1b24"))
                    p.drawText(box, Qt.AlignmentFlag.AlignCenter, lab)


def render_sample_atlas():
    W, H = 1480, 780
    img = QImage(W, H, QImage.Format.Format_ARGB32)
    img.fill(QColor("#e6ebee"))
    p = QPainter(img)
    p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
    fam = theme.load_fonts()

    # Header
    p.setPen(QColor("#0e1b24"))
    p.setFont(QFont(fam, 16, QFont.Weight.Bold))
    p.drawText(QRectF(28, 18, W - 56, 32), Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter,
               "SORT Sample Data  —  points_simple.gpkg, sort_demo_pack.gpkg & sort_demo_dem.tif (EPSG:32640)")
    p.setPen(QColor("#56636c"))
    p.setFont(QFont(fam, 10))
    p.drawText(QRectF(28, 48, W - 56, 22), Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter,
               "1 starter file + 6 showcase layers, each in its own zone, plus an elevation raster")

    tiles = [
        ("__simple__", "points_simple.gpkg", "20 well-spaced points · East / North & Grid"),
        ("parcels", "parcels", "24 parcels in 3 blocks · Group & ID templates"),
        ("rotated_map_sheets", "rotated_map_sheets", "48 tilted sheets (25°) · Grid zig-zag"),
        ("survey_points_3d", "road_corridor + survey_points_3d", "1.8 km road + 36 stations · Chainage"),
        ("flight_strips", "flight_strips", "30 UAV frames (18°) · Columns zig-zag"),
        ("landmarks_radial", "landmarks_radial", "16 radial landmarks · Clockwise angle"),
        ("__all_zones__", "All 6 layers together", "Non-overlapping zones when opened in QGIS"),
        ("__dem__", "sort_demo_dem.tif", "188×152 Float32 DEM · Elevation sampling"),
    ]

    cols, rows = 4, 2
    gap = 16
    top = 82
    cw = (W - 56 - gap * (cols - 1)) / cols
    ch = (H - top - 24 - gap * (rows - 1)) / rows

    for idx, (layer, title, sub) in enumerate(tiles):
        r, c = divmod(idx, cols)
        x = 28 + c * (cw + gap)
        y = top + r * (ch + gap)
        card = QRectF(x, y, cw, ch)
        p.setPen(QPen(QColor("#d7dfe4"), 1.0))
        p.setBrush(QBrush(QColor("#fbfcfc")))
        p.drawRoundedRect(card, 16, 16)

        map_rect = QRectF(x + 12, y + 12, cw - 24, ch - 68)
        p.setPen(QPen(QColor("#e8ecef"), 1.0))
        p.setBrush(QBrush(QColor("#f3f5f7")))
        p.drawRoundedRect(map_rect, 11, 11)

        if layer == "__simple__":
            src = read_vector(SIMPLE, "points_simple")
            _draw_geoms(p, src.geometries, map_rect, QColor(182, 192, 203, 120), QColor("#d42029"), pt_radius=4.0)
        elif layer == "__all_zones__":
            all_g = []
            for lname in ("rotated_map_sheets", "parcels", "road_corridor", "survey_points_3d", "flight_strips", "landmarks_radial"):
                all_g.extend(read_vector(PACK, lname).geometries)
            _draw_geoms(p, all_g, map_rect, QColor(182, 192, 203, 120), QColor("#344550"), pt_radius=2.2)
        elif layer == "__dem__":
            with rasterio.open(DEM) as src:
                arr = src.read(1)
                nodata = src.nodata
            valid = arr[arr != nodata]
            lo, hi = float(valid.min()), float(valid.max())
            dimg = QImage(arr.shape[1], arr.shape[0], QImage.Format.Format_ARGB32)
            for rr in range(arr.shape[0]):
                for cc in range(arr.shape[1]):
                    v = float(arr[rr, cc])
                    if v == nodata:
                        dimg.setPixelColor(cc, rr, QColor("#d42029"))
                    else:
                        t = (v - lo) / max(hi - lo, 1e-6)
                        g = int(42 + t * 188)
                        b = int(58 + t * 165)
                        rcol = int(28 + t * 195)
                        dimg.setPixelColor(cc, rr, QColor(rcol, g, b))
            p.drawImage(map_rect.adjusted(8, 8, -8, -8), dimg)
        elif layer == "survey_points_3d":
            road = read_vector(PACK, "road_corridor")
            pts = read_vector(PACK, "survey_points_3d")
            combined = list(road.geometries) + list(pts.geometries)
            to_px = _draw_geoms(p, combined, map_rect, QColor(182, 192, 203, 120), QColor("#56636c"), pt_radius=3.0)
            # Highlight road in crimson
            for g in road.geometries:
                coords = [to_px(px, py) for px, py in np.asarray(g.coords)[:, :2]]
                p.setPen(QPen(QColor("#d42029"), 2.4))
                p.drawPolyline(QPolygonF(coords))
        else:
            src = read_vector(PACK, layer)
            _draw_geoms(p, src.geometries, map_rect, QColor(182, 192, 203, 120), QColor("#344550"), pt_radius=3.4)

        p.setPen(QColor("#0e1b24"))
        p.setFont(QFont(fam, 10, QFont.Weight.DemiBold))
        p.drawText(QRectF(x + 14, y + ch - 48, cw - 28, 20), Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter, title)
        p.setPen(QColor("#56636c"))
        p.setFont(QFont(fam, 8.5))
        p.drawText(QRectF(x + 14, y + ch - 27, cw - 28, 18), Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter, sub)

    p.end()
    out = os.path.join(IMG_DIR, "sample-atlas.png")
    img.save(out)
    print("Saved", out)


def render_order_comparisons():
    W, H = 1480, 920
    img = QImage(W, H, QImage.Format.Format_ARGB32)
    img.fill(QColor("#e6ebee"))
    p = QPainter(img)
    p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
    fam = theme.load_fonts()

    p.setPen(QColor("#0e1b24"))
    p.setFont(QFont(fam, 16, QFont.Weight.Bold))
    p.drawText(QRectF(28, 18, W - 56, 32), Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter,
               "Real-Data Order Comparisons  —  Computed Directly by SORT Core")
    p.setPen(QColor("#56636c"))
    p.setFont(QFont(fam, 10))
    p.drawText(QRectF(28, 48, W - 56, 22), Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter,
               "Crimson ring = start · Green square = end · Multi-group runs use distinct path colors")

    panels = [
        (
            "__simple__",
            S.normalize({"levels": [S.new_level("coordinate", axis="x"),
                                    S.new_level("coordinate", descending=True, axis="y")]}),
            "1. East / North Sort  (points_simple.gpkg)",
            "West → East, then North → South inside each column — 1 click in Simple mode",
        ),
        (
            "rotated_map_sheets",
            S.normalize({"levels": [S.new_level("reading_order", start_corner="TL", serpentine=True, rotation=25.0)],
                         "numbering": {"field": "sheet_no", "template": "S{n:02d}"}}),
            "2. Tilted Grid Zig-Zag  (rotated_map_sheets)",
            "Grid order rotated 25° with S01–S48 sheet IDs",
        ),
        (
            "survey_points_3d",
            S.normalize({"levels": [S.new_level("nn_chain", start="TL", two_opt=True, time_budget=2.0)],
                         "numbering": {"field": "visit_no", "template": "V{n:02d}"}}),
            "3. Shortest Field Tour  (survey_points_3d)",
            "Nearest-neighbour path + 2-opt refinement minimizing travel distance",
        ),
        (
            "parcels",
            S.normalize({"levels": [S.new_level("reading_order", start_corner="TL", serpentine=True, point_mode="point_on_surface")],
                         "partition": {"fields": ["block"]},
                         "numbering": {"field": "parcel_id", "template": "{@block}-P{n:02d}", "restart_per_group": True}}),
            "4. Grouped by Block  (parcels)",
            "Each block sorts & restarts independently with {@block}-P{n:02d} IDs",
        ),
    ]

    gap = 18
    top = 84
    cw = (W - 56 - gap) / 2
    ch = (H - top - 24 - gap) / 2

    for idx, (layer, spec, title, sub) in enumerate(panels):
        r, c = divmod(idx, 2)
        x = 28 + c * (cw + gap)
        y = top + r * (ch + gap)
        card = QRectF(x, y, cw, ch)
        p.setPen(QPen(QColor("#d7dfe4"), 1.0))
        p.setBrush(QBrush(QColor("#fbfcfc")))
        p.drawRoundedRect(card, 18, 18)

        src = read_vector(SIMPLE, "points_simple") if layer == "__simple__" else read_vector(PACK, layer)
        out = run_sort(src, spec)

        map_rect = QRectF(x + 14, y + 58, cw - 28, ch - 72)
        p.setPen(QPen(QColor("#e8ecef"), 1.0))
        p.setBrush(QBrush(QColor("#f5f7f9")))
        p.drawRoundedRect(map_rect, 12, 12)

        to_px = _draw_geoms(p, src.geometries, map_rect, QColor(182, 192, 203, 105), QColor("#6e7a87"), pt_radius=3.0)
        _draw_outcome_path(p, out, to_px, show_labels=True, max_labels=48)

        p.setPen(QColor("#0e1b24"))
        p.setFont(QFont(fam, 11.5, QFont.Weight.DemiBold))
        p.drawText(QRectF(x + 16, y + 12, cw - 32, 22), Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter, title)
        p.setPen(QColor("#56636c"))
        p.setFont(QFont(fam, 9))
        p.drawText(QRectF(x + 16, y + 34, cw - 32, 18), Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter, sub)

    p.end()
    out_path = os.path.join(IMG_DIR, "compare-orders.png")
    img.save(out_path)
    print("Saved", out_path)


def _wait_sort(app, win):
    t = time.time()
    while (win.outcome is None or win.thread is not None) and time.time() - t < 15.0:
        app.processEvents()
        time.sleep(0.01)
    for _ in range(10):
        app.processEvents()


def render_desktop_screenshots(app):
    QSettings(ORG, APP_NAME).clear()
    win = MainWindow()
    win.resize(1340, 820)
    win.live_check.setChecked(False)
    win.show()
    app.processEvents()

    # 1. Dark theme (primary hero): points_simple with East / North sort
    win._apply_theme("dark")
    win.open_path(SIMPLE, "points_simple")
    win.load_spec(S.normalize({
        "levels": [S.new_level("coordinate", axis="x"),
                   S.new_level("coordinate", descending=True, axis="y")],
        "numbering": {"field": "sort_order"},
    }))
    win.preview()
    _wait_sort(app, win)
    win.out_path.blockSignals(True)
    win.out_path.setText(r"C:\Projects\points_simple_sorted.gpkg")
    win.out_path.blockSignals(False)
    win.live_check.blockSignals(True)
    win.live_check.setChecked(True)
    win.live_check.blockSignals(False)
    win.canvas.zoom_full()
    app.processEvents()
    dark_path = os.path.join(IMG_DIR, "desktop-preview-dark.png")
    win.grab().save(dark_path)
    print("Saved", dark_path)

    # 2. Light theme: points_simple with Grid zig-zag sort
    win._apply_theme("light")
    win.open_path(SIMPLE, "points_simple")
    win.load_spec(S.normalize({
        "levels": [S.new_level("reading_order", start_corner="TL", axis="rows", serpentine=True, rotation=0.0)],
        "numbering": {"field": "sort_order"},
    }))
    win.preview()
    _wait_sort(app, win)
    win.out_path.blockSignals(True)
    win.out_path.setText(r"C:\Projects\points_simple_grid.gpkg")
    win.out_path.blockSignals(False)
    win.live_check.blockSignals(True)
    win.live_check.setChecked(True)
    win.live_check.blockSignals(False)
    win.canvas.zoom_full()
    app.processEvents()
    light_path = os.path.join(IMG_DIR, "desktop-preview.png")
    win.grab().save(light_path)
    print("Saved", light_path)

    win.close()


def main():
    os.makedirs(IMG_DIR, exist_ok=True)
    app = QApplication([])
    theme.load_fonts()
    render_sample_atlas()
    render_order_comparisons()
    render_desktop_screenshots(app)


if __name__ == "__main__":
    main()
