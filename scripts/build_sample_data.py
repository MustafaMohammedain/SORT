# -*- coding: utf-8 -*-
"""Build the SORT Showcase sample pack:
- sample_data/sort_demo_pack.gpkg (6 pre-shuffled vector layers in EPSG:32640)
- sample_data/sort_demo_dem.tif (aligned Float32 DEM + corner NoData patch)

Run with OSGeo4W Python:
    set QT_QPA_PLATFORM=offscreen
    C:\\OSGeo4W\\bin\\python-qgis.bat scripts/build_sample_data.py
"""

import math
import os
import random
import sys

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from osgeo import gdal
from qgis.core import (
    QgsApplication,
    QgsCoordinateReferenceSystem,
    QgsFeature,
    QgsField,
    QgsFields,
    QgsGeometry,
    QgsProject,
    QgsVectorFileWriter,
    QgsVectorLayer,
)

try:
    from qgis.PyQt.QtCore import QMetaType
    def _field(name, kind):
        if kind == "int":
            return QgsField(name, QMetaType.Type.Int)
        if kind == "double":
            return QgsField(name, QMetaType.Type.Double)
        return QgsField(name, QMetaType.Type.QString)
except Exception:
    from qgis.PyQt.QtCore import QVariant
    def _field(name, kind):
        if kind == "int":
            return QgsField(name, QVariant.Int)
        if kind == "double":
            return QgsField(name, QVariant.Double)
        return QgsField(name, QVariant.String)


ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
OUT_DIR = os.path.join(ROOT, "sample_data")
GPKG_PATH = os.path.join(OUT_DIR, "sort_demo_pack.gpkg")
DEM_PATH = os.path.join(OUT_DIR, "sort_demo_dem.tif")
CRS_AUTH = "EPSG:32640"

OX = 600000.0
OY = 2600000.0


def _elev(x, y):
    dx = (x - OX) / 1000.0
    dy = (y - OY) / 1000.0
    return round(75.0 + 48.0 * math.sin(0.85 * dx) * math.cos(0.75 * dy) + 18.0 * dx - 12.0 * dy, 2)


def _write_gpkg_layer(gpkg_path, layer_name, geom_uri, field_defs, rows, append=False):
    crs = QgsCoordinateReferenceSystem(CRS_AUTH)
    uri = "%s?crs=%s" % (geom_uri, CRS_AUTH)
    mem = QgsVectorLayer(uri, layer_name, "memory")
    pr = mem.dataProvider()
    pr.addAttributes([_field(n, k) for n, k in field_defs])
    mem.updateFields()
    feats = []
    for wkt, attrs in rows:
        f = QgsFeature(mem.fields())
        if wkt:
            f.setGeometry(QgsGeometry.fromWkt(wkt))
        f.setAttributes(attrs)
        feats.append(f)
    assert pr.addFeatures(feats)
    mem.updateExtents()

    opts = QgsVectorFileWriter.SaveVectorOptions()
    opts.driverName = "GPKG"
    opts.layerName = layer_name
    opts.fileEncoding = "UTF-8"
    if append:
        opts.actionOnExistingFile = QgsVectorFileWriter.ActionOnExistingFile.CreateOrOverwriteLayer
    else:
        opts.actionOnExistingFile = QgsVectorFileWriter.ActionOnExistingFile.CreateOrOverwriteFile
    res = QgsVectorFileWriter.writeAsVectorFormatV3(mem, gpkg_path, QgsProject.instance().transformContext(), opts)
    if res[0] != QgsVectorFileWriter.WriterError.NoError:
        raise RuntimeError("Failed writing %s: %s" % (layer_name, res[1]))
    print("Wrote layer %-22s (%d features)" % (layer_name, len(feats)))


def build_rotated_map_sheets():
    rows, cols, size, rot = 6, 8, 120.0, 25.0
    a = math.radians(rot)
    ox, oy = OX - 400.0, OY + 900.0

    def rpt(x, y):
        return (ox + x * math.cos(a) - y * math.sin(a), oy + x * math.sin(a) + y * math.cos(a))

    items = []
    for r in range(rows):
        for c in range(cols):
            x0, y0 = c * size, -(r + 1) * size
            ring = [rpt(x0, y0), rpt(x0 + size, y0), rpt(x0 + size, y0 + size),
                    rpt(x0, y0 + size), rpt(x0, y0)]
            wkt = "Polygon ((%s))" % ", ".join("%.3f %.3f" % p for p in ring)
            items.append((wkt, ["S-%02d-%02d" % (r + 1, c + 1), r + 1, c + 1]))
    rng = random.Random(42)
    rng.shuffle(items)
    return ("Polygon", [("sheet_code", "str"), ("row_hint", "int"), ("col_hint", "int")], items)


def build_parcels():
    specs = [
        # block 1
        ("BLK1", "Nizwa", 120.0, 1.0, 1.0),
        ("BLK1", "Salalah", 90.0, 1.4, 0.9),
        ("BLK1", "Muscat", 90.0, 0.8, 1.2),
        ("BLK1", "Sohar", 145.0, 1.1, 1.1),
        ("BLK1", "Sur", 75.0, 1.3, 0.8),
        ("BLK1", "A10", 60.0, 0.9, 1.0),
        ("BLK1", "A2", None, 1.2, 1.2),
        ("BLK1", "A1", 110.0, 1.0, 0.7),
        # block 2
        ("BLK2", "Barka", 50.0, 1.3, 1.1),
        ("BLK2", "B10", 60.0, 0.9, 1.3),
        ("BLK2", "B2", None, 1.1, 0.8),
        ("BLK2", "Seeb", 130.0, 1.5, 1.0),
        ("BLK2", "Muttrah", 85.0, 0.8, 0.9),
        ("BLK2", "Bawshar", 105.0, 1.2, 1.2),
        ("BLK2", "Amerat", 70.0, 1.0, 1.4),
        ("BLK2", "Quriyat", 95.0, 0.9, 0.8),
        # block 3
        ("BLK3", "Ibri", 115.0, 1.1, 1.1),
        ("BLK3", "Bahla", 80.0, 1.3, 0.9),
        ("BLK3", "Ibra", 140.0, 1.4, 1.3),
        ("BLK3", "Samail", 90.0, 0.9, 1.0),
        ("BLK3", "Shinas", 65.0, 1.0, 0.8),
        ("BLK3", "Liwa", 125.0, 1.2, 1.2),
        ("BLK3", "Musannah", 100.0, 1.1, 1.0),
        ("BLK3", "Suwaiq", 150.0, 1.5, 1.2),
    ]
    items = []
    for idx, (blk, name, score, sx, sy) in enumerate(specs):
        b_idx = int(blk[-1]) - 1
        local_i = idx % 8
        col = local_i % 4
        row = local_i // 4
        x0 = OX + 650.0 + b_idx * 480.0 + col * 95.0
        y0 = OY + 400.0 - row * 110.0
        w = 60.0 * sx
        h = 65.0 * sy
        ring = [(x0, y0), (x0 + w, y0), (x0 + w, y0 + h), (x0, y0 + h), (x0, y0)]
        wkt = "Polygon ((%s))" % ", ".join("%.3f %.3f" % p for p in ring)
        items.append((wkt, [blk, name, score]))
    rng = random.Random(7)
    rng.shuffle(items)
    return ("Polygon", [("block", "str"), ("name", "str"), ("score", "double")], items)


def build_road_and_survey():
    # Curved 1.8 km road corridor with Z elevation
    road_pts = []
    for i in range(19):
        t = i / 18.0
        x = OX - 500.0 + t * 1800.0
        y = OY - 500.0 + 180.0 * math.sin(t * math.pi * 1.4) + 120.0 * t
        z = _elev(x, y)
        road_pts.append((x, y, z))
    road_wkt = "LineStringZ (%s)" % ", ".join("%.3f %.3f %.2f" % p for p in road_pts)
    road_layer = ("LineStringZ", [("road_name", "str"), ("highway_cls", "str")],
                  [(road_wkt, ["Sultan Qaboos Corridor", "Primary"])])

    priorities = ["Critical", "High", "Medium", "Low", "Archive"]
    rng = random.Random(99)
    survey_rows = []
    for i in range(36):
        t = (i + 0.3) / 36.0
        cx = OX - 500.0 + t * 1800.0
        cy = OY - 500.0 + 180.0 * math.sin(t * math.pi * 1.4) + 120.0 * t
        # tangent approx
        dx = 1800.0
        dy = 180.0 * math.pi * 1.4 * math.cos(t * math.pi * 1.4) + 120.0
        norm = math.hypot(dx, dy)
        nx, ny = -dy / norm, dx / norm  # left normal
        side = -1.0 if (i % 2 == 0) else 1.0
        off = side * (12.0 + (i % 5) * 9.0)
        px = cx + nx * off
        py = cy + ny * off
        pz = _elev(px, py)
        pm = round(t * 1850.0, 1)
        prio = priorities[i % len(priorities)]
        wkt = "PointZM (%.3f %.3f %.2f %.1f)" % (px, py, pz, pm)
        survey_rows.append((wkt, ["STN-%02d" % (i + 1), prio, round(off, 2)]))
    rng.shuffle(survey_rows)
    survey_layer = ("PointZM", [("station_tag", "str"), ("priority", "str"), ("design_off", "double")], survey_rows)
    return road_layer, survey_layer


def build_flight_strips():
    strips, frames, fw, fh, rot = 5, 6, 130.0, 95.0, 18.0
    a = math.radians(rot)
    ox, oy = OX - 450.0, OY - 1050.0

    def rpt(x, y):
        return (ox + x * math.cos(a) - y * math.sin(a), oy + x * math.sin(a) + y * math.cos(a))

    items = []
    for s in range(strips):
        for f in range(frames):
            x0, y0 = s * (fw * 1.12), f * (fh * 0.82)
            ring = [rpt(x0, y0), rpt(x0 + fw, y0), rpt(x0 + fw, y0 + fh),
                    rpt(x0, y0 + fh), rpt(x0, y0)]
            wkt = "Polygon ((%s))" % ", ".join("%.3f %.3f" % p for p in ring)
            items.append((wkt, ["L%02d-F%02d" % (s + 1, f + 1), s + 1]))
    rng = random.Random(13)
    rng.shuffle(items)
    return ("Polygon", [("frame_id", "str"), ("strip_hint", "int")], items)


def build_landmarks_radial():
    cx, cy = OX + 150.0, OY - 150.0
    names = [
        "North Gate", "Al Mina", "East Tower", "Harbor Point", "Corniche", "South Park",
        "Clock Roundabout", "Old Souq", "West Ridge", "Fort Hill", "Oasis Well",
        "Civic Hall", "North Mosque", "Market Square", "Falaj Spring", "Hilltop Beacon",
    ]
    rows = []
    for i, en in enumerate(names):
        az = math.radians(i * (360.0 / len(names)) + 7.5)
        rad = 180.0 + (i % 3) * 85.0
        px = cx + rad * math.sin(az)
        py = cy + rad * math.cos(az)
        wkt = "Point (%.3f %.3f)" % (px, py)
        rows.append((wkt, [en, round(rad, 1)]))
    rng = random.Random(55)
    rng.shuffle(rows)
    return ("Point", [("name_en", "str"), ("radius_m", "double")], rows)


def build_dem():
    # Cover [OX - 900, OX + 2200] x [OY - 1400, OY + 1300] at 20 m pixel size
    xmin, ymax = OX - 900.0, OY + 1300.0
    px_size = 20.0
    cols, rows = 160, 140
    drv = gdal.GetDriverByName("GTiff")
    ds = drv.Create(DEM_PATH, cols, rows, 1, gdal.GDT_Float32, ["COMPRESS=DEFLATE"])
    ds.SetGeoTransform([xmin, px_size, 0.0, ymax, 0.0, -px_size])
    srs_wkt = QgsCoordinateReferenceSystem(CRS_AUTH).toWkt()
    ds.SetProjection(srs_wkt)
    band = ds.GetRasterBand(1)
    band.SetNoDataValue(-9999.0)

    import struct
    buf = bytearray()
    for r in range(rows):
        y = ymax - (r + 0.5) * px_size
        for c in range(cols):
            x = xmin + (c + 0.5) * px_size
            # Tiny intentional NoData corner patch to test NoData handling
            val = -9999.0 if (r < 6 and c < 6) else _elev(x, y)
            buf.extend(struct.pack("<f", val))
    band.WriteRaster(0, 0, cols, rows, bytes(buf), buf_type=gdal.GDT_Float32)
    band.FlushCache()
    ds = None
    print("Wrote raster %-22s (%dx%d, %.1f KB)" % ("sort_demo_dem.tif", cols, rows, os.path.getsize(DEM_PATH) / 1024.0))


def main():
    qgs = QgsApplication([], False)
    qgs.initQgis()
    try:
        os.makedirs(OUT_DIR, exist_ok=True)
        if os.path.exists(GPKG_PATH):
            os.remove(GPKG_PATH)

        road_layer, survey_layer = build_road_and_survey()
        layers = [
            ("rotated_map_sheets", build_rotated_map_sheets()),
            ("parcels", build_parcels()),
            ("road_corridor", road_layer),
            ("survey_points_3d", survey_layer),
            ("flight_strips", build_flight_strips()),
            ("landmarks_radial", build_landmarks_radial()),
        ]
        for idx, (name, (geom, fields, rows)) in enumerate(layers):
            _write_gpkg_layer(GPKG_PATH, name, geom, fields, rows, append=(idx > 0))
        build_dem()
    finally:
        qgs.exitQgis()


if __name__ == "__main__":
    main()
