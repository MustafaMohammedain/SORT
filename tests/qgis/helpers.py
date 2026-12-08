# -*- coding: utf-8 -*-
"""Golden test datasets built in memory."""

import math

from qgis.core import QgsFeature, QgsGeometry, QgsPointXY, QgsVectorLayer


def memory_layer(geom_type, crs, fields, rows, name="test"):
    """rows: list of (wkt_or_None, [attrs])."""
    field_uri = "&".join("field=%s" % f for f in fields)
    layer = QgsVectorLayer("%s?crs=%s&%s" % (geom_type, crs, field_uri), name, "memory")
    feats = []
    for wkt, attrs in rows:
        f = QgsFeature(layer.fields())
        if wkt:
            f.setGeometry(QgsGeometry.fromWkt(wkt))
        f.setAttributes(attrs)
        feats.append(f)
    assert layer.dataProvider().addFeatures(feats)
    layer.updateExtents()
    return layer


def rotated_sheet_grid(rows=8, cols=12, size=100.0, rotation=25.0, ox=600000, oy=2600000):
    """Square map sheets in a grid rotated counter-clockwise; label 'r-c' (r=0 top)."""
    a = math.radians(rotation)

    def rot(x, y):
        return (ox + x * math.cos(a) - y * math.sin(a), oy + x * math.sin(a) + y * math.cos(a))

    out = []
    for r in range(rows):
        for c in range(cols):
            x0, y0 = c * size, -(r + 1) * size
            ring = [rot(x0, y0), rot(x0 + size, y0), rot(x0 + size, y0 + size),
                    rot(x0, y0 + size), rot(x0, y0)]
            wkt = "Polygon ((%s))" % ", ".join("%f %f" % p for p in ring)
            out.append((wkt, ["%d-%d" % (r, c)]))
    # shuffle deterministically so the input order is not already sorted
    out = out[::-1][::2] + out[::-1][1::2]
    return memory_layer("Polygon", "EPSG:32640", ["label:string"], out, "sheets")


def labels_in_order(layer, outcome, field="label"):
    by_fid = {f.id(): f[field] for f in layer.getFeatures()}
    return [by_fid[fid] for fid in outcome.fids_in_order]


def pt(x, y):
    return QgsPointXY(x, y)
