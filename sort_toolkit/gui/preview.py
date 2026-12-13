# -*- coding: utf-8 -*-
"""On-canvas preview of an order: path through the features plus numbers."""

from qgis.core import QgsCoordinateTransform, QgsCsException, QgsPointXY, QgsProject
from qgis.gui import QgsMapCanvasItem
from qgis.PyQt.QtCore import QPointF, QRectF, Qt
from qgis.PyQt.QtGui import QBrush, QColor, QFont, QPainterPath, QPen

PATH_COLOR = QColor(230, 85, 13)
DOT_COLOR = QColor(27, 127, 121)


class OrderPreview(QgsMapCanvasItem):
    """Draws runs of points (one per group) with order labels."""

    def __init__(self, canvas):
        super().__init__(canvas)
        self._canvas = canvas   # QgsMapCanvasItem.mapCanvas() is not exposed to Python
        self.runs = []          # list of lists of (QgsPointXY in map CRS, label)
        self.max_labels = 500
        self.setZValue(1000)
        self.updatePosition()

    def set_outcome(self, outcome, layer_crs, max_labels=500):
        canvas = self._canvas
        xf = QgsCoordinateTransform(layer_crs, canvas.mapSettings().destinationCrs(),
                                    QgsProject.instance())
        runs, key = [], object()
        for it in outcome.items:
            if it.group != key:
                runs.append([])
                key = it.group
            if it.point is None:
                continue
            try:
                p = xf.transform(QgsPointXY(it.point[0], it.point[1]))
            except (QgsCsException, RuntimeError):  # point outside the transform's domain
                continue
            runs[-1].append((p, str(it.label)))
        self.runs = runs
        self.max_labels = max_labels
        self.updatePosition()
        self.update()

    def clear(self):
        self.runs = []
        self.update()

    def updatePosition(self):
        # cover the whole visible extent; points are re-projected at paint time
        self.setRect(self._canvas.extent())

    def paint(self, painter, *args):
        if not self.runs:
            return
        origin = self.pos()

        def local(p):
            c = self.toCanvasCoordinates(p)
            return QPointF(c.x() - origin.x(), c.y() - origin.y())

        painter.setRenderHint(painter.RenderHint.Antialiasing, True)
        pen = QPen(PATH_COLOR)
        pen.setWidthF(2.0)
        painter.setPen(pen)
        painter.setBrush(Qt.BrushStyle.NoBrush)
        for run in self.runs:
            if len(run) < 2:
                continue
            path = QPainterPath(local(run[0][0]))
            for p, _ in run[1:]:
                path.lineTo(local(p))
            painter.drawPath(path)

        font = QFont()
        font.setPointSizeF(8.0)
        font.setBold(True)
        painter.setFont(font)
        drawn = 0
        for run in self.runs:
            for i, (p, label) in enumerate(run):
                q = local(p)
                painter.setPen(QPen(QColor(255, 255, 255), 1.0))
                painter.setBrush(QBrush(PATH_COLOR if i == 0 else DOT_COLOR))
                painter.drawEllipse(q, 4.0, 4.0)
                if drawn < self.max_labels:
                    rect = QRectF(q.x() + 5, q.y() - 16, 120, 14)
                    painter.setPen(QPen(QColor(255, 255, 255), 3.0))
                    for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                        painter.drawText(rect.translated(dx, dy), label)
                    painter.setPen(QPen(QColor(20, 20, 20)))
                    painter.drawText(rect, label)
                    drawn += 1
