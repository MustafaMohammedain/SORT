# -*- coding: utf-8 -*-
"""Map preview: the layer's features, the order path and order numbers.

Pan with the left mouse button, zoom with the wheel, double-click to fit.
"""

import math

import numpy as np
import shapely
from PySide6.QtCore import QPointF, QRectF, Qt, Signal
from PySide6.QtGui import (
    QBrush,
    QColor,
    QFont,
    QFontMetrics,
    QPainter,
    QPainterPath,
    QPen,
    QPolygonF,
    QTransform,
)
from PySide6.QtWidgets import QWidget

from . import theme

PATH_COLOR = QColor(212, 32, 41)
DOT_COLOR = QColor(14, 27, 36)
FEATURE_FILL = QColor(182, 192, 203, 95)
FEATURE_LINE = QColor(110, 122, 135)
FIRST_COLOR = QColor(250, 18, 40)
LAST_COLOR = QColor(29, 117, 67)
GROUP_COLORS_LIGHT = [
    QColor("#d42029"),  # GeoTools crimson
    QColor("#1b7f79"),  # teal
    QColor("#2b6cb0"),  # slate blue
    QColor("#c97a16"),  # amber
    QColor("#6d4aff"),  # violet
    QColor("#1d7543"),  # emerald
]
GROUP_COLORS_DARK = [
    QColor("#ff5a63"),
    QColor("#4fd1c5"),
    QColor("#63b3ed"),
    QColor("#f6ad55"),
    QColor("#a78bfa"),
    QColor("#63cf94"),
]
MAX_DRAW = 200000


def _ring_polygon(coords):
    return QPolygonF([QPointF(float(x), float(y)) for x, y in coords])


class MapCanvas(QWidget):
    pointPicked = Signal(float, float)
    mouseMoved = Signal(float, float)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMouseTracking(True)
        self.setMinimumSize(320, 260)
        self.setAutoFillBackground(True)
        self.polys = QPainterPath()
        self.lines = QPainterPath()
        self.points = np.empty((0, 2))
        self.extent = None
        self.runs = []            # [(group_label, [(x, y, label)])]
        self.max_labels = 400
        self.show_path = True
        self.show_labels = True
        self._scale = 1.0
        self._center = (0.0, 0.0)
        self._drag = None
        self._pick = None
        self._theme_name = "light"
        self.message = "Open a vector file to start."

    def set_theme(self, theme_name):
        self._theme_name = theme_name
        self.update()

    # -- data -------------------------------------------------------------------
    def set_geometries(self, geoms):
        self.polys = QPainterPath()
        self.polys.setFillRule(Qt.FillRule.OddEvenFill)
        self.lines = QPainterPath()
        pts = []
        drawn = 0
        for g in geoms:
            if g is None or g.is_empty:
                continue
            drawn += 1
            if drawn > MAX_DRAW:
                break
            self._add(g, pts)
        self.points = np.array(pts, dtype=float).reshape(-1, 2)
        valid = [g for g in geoms if g is not None and not g.is_empty]
        if valid:
            b = shapely.total_bounds(np.array(valid, dtype=object))
            self.extent = tuple(float(v) for v in b)
            self.message = ""
        else:
            self.extent = None
            self.message = "This layer has no geometry to draw."
        self.runs = []
        self.zoom_full()

    def _add(self, g, pts):
        t = g.geom_type
        if t == "Point":
            pts.append((g.x, g.y))
        elif t == "Polygon":
            self.polys.addPolygon(_ring_polygon(np.asarray(g.exterior.coords)[:, :2]))
            self.polys.closeSubpath()
            for r in g.interiors:
                self.polys.addPolygon(_ring_polygon(np.asarray(r.coords)[:, :2]))
                self.polys.closeSubpath()
        elif t in ("LineString", "LinearRing"):
            self.lines.addPolygon(_ring_polygon(np.asarray(g.coords)[:, :2]))
        elif hasattr(g, "geoms"):
            for part in g.geoms:
                self._add(part, pts)

    def clear(self, message="Open a vector file to start."):
        self.polys = QPainterPath()
        self.lines = QPainterPath()
        self.points = np.empty((0, 2))
        self.extent = None
        self.runs = []
        self.message = message
        self.update()

    def set_order(self, outcome, max_labels=400):
        runs, key = [], object()
        for it in outcome.items:
            if it.group != key:
                runs.append((it.group_label, []))
                key = it.group
            if it.point is not None:
                runs[-1][1].append((it.point[0], it.point[1], str(it.label)))
        self.runs = runs
        self.max_labels = max_labels
        self.update()

    def clear_order(self):
        self.runs = []
        self.update()

    # -- view -------------------------------------------------------------------
    def zoom_full(self):
        if self.extent is None:
            self.update()
            return
        xmin, ymin, xmax, ymax = self.extent
        w = max(xmax - xmin, 1e-9)
        h = max(ymax - ymin, 1e-9)
        self._center = ((xmin + xmax) / 2.0, (ymin + ymax) / 2.0)
        margin = 0.84
        self._scale = min(self.width() * margin / w, self.height() * margin / h)
        if not math.isfinite(self._scale) or self._scale <= 0:
            self._scale = 1.0
        self.update()

    def _transform(self):
        t = QTransform()
        t.translate(self.width() / 2.0, self.height() / 2.0)
        t.scale(self._scale, -self._scale)
        t.translate(-self._center[0], -self._center[1])
        return t

    def to_map(self, pos):
        x = (pos.x() - self.width() / 2.0) / self._scale + self._center[0]
        y = -(pos.y() - self.height() / 2.0) / self._scale + self._center[1]
        return x, y

    def start_pick(self, callback):
        self._pick = callback
        self.setCursor(Qt.CursorShape.CrossCursor)

    # -- painting ---------------------------------------------------------------
    def paintEvent(self, event):  # noqa: N802
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        th = theme.palette(self._theme_name)
        p.fillRect(self.rect(), QColor(th["map_bg"]))
        # Subtle drafting dot grid for cartographic depth
        grid_col = QColor(th["map_grid"])
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QBrush(grid_col))
        step = 36
        for gx in range(step // 2, self.width(), step):
            for gy in range(step // 2, self.height(), step):
                p.drawEllipse(QPointF(gx, gy), 1.1, 1.1)
        if self.extent is None:
            p.setPen(QColor(th["muted"]))
            p.drawText(self.rect(), Qt.AlignmentFlag.AlignCenter, self.message)
            p.end()
            return
        t = self._transform()
        p.setTransform(t)
        feat_line = QColor(th["feat_line"])
        feat_fill = QColor(*th["feat_fill"])
        pen = QPen(feat_line)
        pen.setCosmetic(True)
        pen.setWidthF(0.9)
        p.setPen(pen)
        p.setBrush(QBrush(feat_fill))
        p.drawPath(self.polys)
        p.setBrush(Qt.BrushStyle.NoBrush)
        pen.setWidthF(1.3)
        p.setPen(pen)
        p.drawPath(self.lines)
        p.resetTransform()
        if len(self.points):
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QBrush(feat_line))
            for x, y in self.points[:MAX_DRAW]:
                q = t.map(QPointF(x, y))
                p.drawEllipse(q, 2.8, 2.8)
        if self.runs:
            self._paint_order(p, t, th)
        p.end()

    def _paint_order(self, p, t, th):
        font = QFont(self.font())
        font.setPointSizeF(max(7.5, font.pointSizeF() - 1))
        font.setBold(True)
        fm = QFontMetrics(font)
        p.setFont(font)
        labels_left = self.max_labels
        placed = []
        gcolors = GROUP_COLORS_DARK if self._theme_name == "dark" else GROUP_COLORS_LIGHT
        multi_group = len(self.runs) > 1
        label_bg = QColor(*th["label_bg"])
        label_border = QColor(th["label_border"])
        label_text = QColor(th["label_text"])
        dot_col = QColor(th["dot_color"])
        first_col = QColor(th["first_color"])
        last_col = QColor(th["last_color"])
        ring_pen = QPen(QColor(th["surface"]), 1.4)

        for ridx, (_, run) in enumerate(self.runs):
            path_col = gcolors[ridx % len(gcolors)] if multi_group else QColor(th["path_color"])
            screen = [(t.map(QPointF(x, y)), lab) for x, y, lab in run]
            if self.show_path and len(screen) > 1:
                pen = QPen(path_col, 2.1)
                pen.setCapStyle(Qt.PenCapStyle.RoundCap)
                pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
                p.setPen(pen)
                p.setBrush(Qt.BrushStyle.NoBrush)
                p.drawPolyline(QPolygonF([q for q, _ in screen]))
                p.setBrush(QBrush(path_col))
                p.setPen(Qt.PenStyle.NoPen)
                for (a, _), (b, _) in zip(screen, screen[1:]):
                    self._arrow(p, a, b)
            last_i = len(screen) - 1
            for i, (q, lab) in enumerate(screen):
                if i == 0:
                    # Start marker: crimson ring + solid core
                    p.setPen(QPen(path_col if multi_group else first_col, 2.0))
                    p.setBrush(QBrush(QColor(th["surface"])))
                    p.drawEllipse(q, 6.2, 6.2)
                    p.setPen(Qt.PenStyle.NoPen)
                    p.setBrush(QBrush(path_col if multi_group else first_col))
                    p.drawEllipse(q, 3.2, 3.2)
                elif i == last_i and last_i > 0:
                    # End marker: distinct green rounded square
                    p.setPen(ring_pen)
                    p.setBrush(QBrush(last_col))
                    p.drawRoundedRect(QRectF(q.x() - 4.0, q.y() - 4.0, 8.0, 8.0), 2.0, 2.0)
                else:
                    p.setPen(ring_pen)
                    p.setBrush(QBrush(path_col if multi_group else dot_col))
                    p.drawEllipse(q, 3.3, 3.3)
                if self.show_labels and labels_left > 0:
                    w = fm.horizontalAdvance(lab) + 10
                    h = fm.height() + 3
                    box = None
                    for dx, dy in ((7, -h - 3), (7, 5), (-w - 7, -h - 3), (-w - 7, 5)):
                        cand = QRectF(q.x() + dx, q.y() + dy, w, h)
                        if not any(cand.intersects(r) for r in placed[-400:]):
                            box = cand
                            break
                    if box is None or not self.rect().intersects(box.toRect()):
                        continue
                    placed.append(box)
                    labels_left -= 1
                    p.setPen(QPen(label_border, 0.8))
                    p.setBrush(QBrush(label_bg))
                    p.drawRoundedRect(box, 4.5, 4.5)
                    p.setPen(label_text)
                    p.drawText(box, Qt.AlignmentFlag.AlignCenter, lab)

    @staticmethod
    def _arrow(p, a, b):
        dx, dy = b.x() - a.x(), b.y() - a.y()
        length = math.hypot(dx, dy)
        if length < 18:
            return
        ux, uy = dx / length, dy / length
        mx, my = a.x() + dx * 0.55, a.y() + dy * 0.55
        size = 6.0
        tip = QPointF(mx + ux * size, my + uy * size)
        left = QPointF(mx - uy * size * 0.6, my + ux * size * 0.6)
        right = QPointF(mx + uy * size * 0.6, my - ux * size * 0.6)
        p.drawPolygon(QPolygonF([tip, left, right]))

    # -- interaction --------------------------------------------------------------
    def resizeEvent(self, event):  # noqa: N802
        super().resizeEvent(event)
        if event.oldSize().width() <= 0:
            self.zoom_full()

    def wheelEvent(self, event):  # noqa: N802
        if self.extent is None:
            return
        steps = event.angleDelta().y() / 120.0
        factor = 1.25 ** steps
        before = self.to_map(event.position())
        self._scale *= factor
        after = self.to_map(event.position())
        self._center = (self._center[0] + before[0] - after[0],
                        self._center[1] + before[1] - after[1])
        self.update()

    def mousePressEvent(self, event):  # noqa: N802
        if event.button() == Qt.MouseButton.LeftButton:
            if self._pick is not None:
                x, y = self.to_map(event.position())
                cb, self._pick = self._pick, None
                self.unsetCursor()
                cb(x, y)
                self.pointPicked.emit(x, y)
                return
            self._drag = (event.position(), self._center)
            self.setCursor(Qt.CursorShape.ClosedHandCursor)

    def mouseMoveEvent(self, event):  # noqa: N802
        if self.extent is not None:
            self.mouseMoved.emit(*self.to_map(event.position()))
        if self._drag is not None:
            start, center = self._drag
            d = event.position() - start
            self._center = (center[0] - d.x() / self._scale, center[1] + d.y() / self._scale)
            self.update()

    def mouseReleaseEvent(self, event):  # noqa: N802
        if self._drag is not None:
            self._drag = None
            self.unsetCursor()

    def mouseDoubleClickEvent(self, event):  # noqa: N802
        self.zoom_full()

    def keyPressEvent(self, event):  # noqa: N802
        if event.key() == Qt.Key.Key_Escape and self._pick is not None:
            self._pick = None
            self.unsetCursor()
        super().keyPressEvent(event)
