# -*- coding: utf-8 -*-
"""Build the SORT Showcase sample pack (clean, well-spaced, non-overlapping zones):
- sample_data/points_simple.gpkg   (20 well-spaced survey points for instant East/North & Grid trials)
- sample_data/sort_demo_pack.gpkg  (6 pre-shuffled showcase layers in non-overlapping zones, EPSG:32640)
- sample_data/sort_demo_dem.tif    (aligned Float32 DEM covering all zones + corner NoData patch)
- sample_data/recipes/*.json       (4 simple ready-to-load JSON recipes)

Run with:
    .venv-desktop\\Scripts\\python.exe scripts/build_sample_data.py
"""

import json
import math
import os
import random

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
OUT_DIR = os.path.join(ROOT, "sample_data")
RECIPES_DIR = os.path.join(OUT_DIR, "recipes")
SIMPLE_PATH = os.path.join(OUT_DIR, "points_simple.gpkg")
GPKG_PATH = os.path.join(OUT_DIR, "sort_demo_pack.gpkg")
DEM_PATH = os.path.join(OUT_DIR, "sort_demo_dem.tif")
CRS_AUTH = "EPSG:32640"

OX = 600000.0
OY = 2600000.0


def _elev(x, y):
    dx = (x - OX) / 1200.0
    dy = (y - OY) / 1200.0
    return round(80.0 + 42.0 * math.sin(0.8 * dx) * math.cos(0.7 * dy) + 14.0 * dx - 10.0 * dy, 2)


def build_points_simple():
    """20 well-spaced survey points in 5 clean columns x 4 rows (120 m spacing).

    Columns share the same Easting so East / North sorting reads cleanly:
    West → East by column, then North → South inside each column.
    """
    rng = random.Random(2026)
    ox, oy = OX + 200.0, OY + 400.0
    dx, dy = 120.0, 110.0
    zones = ["North", "North", "South", "South"]
    rows = []
    idx = 0
    for r in range(4):
        for c in range(5):
            idx += 1
            px = ox + c * dx
            py = oy - r * dy + rng.uniform(-6.0, 6.0)
            elev = _elev(px, py)
            wkt = "Point (%.2f %.2f)" % (px, py)
            rows.append((wkt, ["PT-%02d" % idx, zones[r], elev]))
    rng.shuffle(rows)
    return ("Point", [("point_id", "str"), ("zone", "str"), ("elev_m", "double")], rows)


def build_rotated_map_sheets():
    """Zone 1 (Top-Left): 48 map sheets (6x8 grid, 25 deg CCW)."""
    rows, cols, size, rot = 6, 8, 130.0, 25.0
    a = math.radians(rot)
    ox, oy = OX - 550.0, OY + 1450.0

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
    """Zone 2 (Top-Right): 24 generously spaced parcels in BLK1-BLK3 so labels never overlap."""
    specs = [
        ("BLK1", "Nizwa", 120.0, 1.0, 1.0),
        ("BLK1", "Salalah", 90.0, 1.3, 0.9),
        ("BLK1", "Muscat", 90.0, 0.85, 1.15),
        ("BLK1", "Sohar", 145.0, 1.1, 1.05),
        ("BLK1", "Sur", 75.0, 1.25, 0.85),
        ("BLK1", "A10", 60.0, 0.9, 1.0),
        ("BLK1", "A2", None, 1.15, 1.15),
        ("BLK1", "A1", 110.0, 1.0, 0.75),
        ("BLK2", "Barka", 50.0, 1.25, 1.05),
        ("BLK2", "B10", 60.0, 0.9, 1.25),
        ("BLK2", "B2", None, 1.1, 0.85),
        ("BLK2", "Seeb", 130.0, 1.4, 1.0),
        ("BLK2", "Muttrah", 85.0, 0.85, 0.9),
        ("BLK2", "Bawshar", 105.0, 1.15, 1.15),
        ("BLK2", "Amerat", 70.0, 1.0, 1.3),
        ("BLK2", "Quriyat", 95.0, 0.9, 0.85),
        ("BLK3", "Ibri", 115.0, 1.1, 1.05),
        ("BLK3", "Bahla", 80.0, 1.25, 0.9),
        ("BLK3", "Ibra", 140.0, 1.35, 1.25),
        ("BLK3", "Samail", 90.0, 0.9, 1.0),
        ("BLK3", "Shinas", 65.0, 1.0, 0.85),
        ("BLK3", "Liwa", 125.0, 1.15, 1.15),
        ("BLK3", "Musannah", 100.0, 1.1, 1.0),
        ("BLK3", "Suwaiq", 150.0, 1.4, 1.15),
    ]
    items = []
    for idx, (blk, name, score, sx, sy) in enumerate(specs):
        b_idx = int(blk[-1]) - 1
        local_i = idx % 8
        col = local_i % 4
        row = local_i // 4
        # Generous spacing: 155 m between columns, 175 m between rows, 760 m between blocks
        x0 = OX + 1250.0 + b_idx * 760.0 + col * 155.0
        y0 = OY + 1250.0 - row * 175.0
        w = 88.0 * sx
        h = 92.0 * sy
        ring = [(x0, y0), (x0 + w, y0), (x0 + w, y0 + h), (x0, y0 + h), (x0, y0)]
        wkt = "Polygon ((%s))" % ", ".join("%.3f %.3f" % p for p in ring)
        items.append((wkt, [blk, name, score]))
    rng = random.Random(7)
    rng.shuffle(items)
    return ("Polygon", [("block", "str"), ("name", "str"), ("score", "double")], items)


def build_road_and_survey():
    """Zone 3 (Middle-Left): 1.8 km curved road corridor + 36 well-spaced 3D stations."""
    road_pts = []
    for i in range(19):
        t = i / 18.0
        x = OX - 650.0 + t * 1800.0
        y = OY - 200.0 + 180.0 * math.sin(t * math.pi * 1.4) + 120.0 * t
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
        cx = OX - 650.0 + t * 1800.0
        cy = OY - 200.0 + 180.0 * math.sin(t * math.pi * 1.4) + 120.0 * t
        dx = 1800.0
        dy = 180.0 * math.pi * 1.4 * math.cos(t * math.pi * 1.4) + 120.0
        norm = math.hypot(dx, dy)
        nx, ny = -dy / norm, dx / norm
        side = -1.0 if (i % 2 == 0) else 1.0
        off = side * (16.0 + (i % 5) * 11.0)
        px = cx + nx * off
        py = cy + ny * off
        pz = _elev(px, py)
        prio = priorities[i % len(priorities)]
        wkt = "PointZ (%.3f %.3f %.2f)" % (px, py, pz)
        survey_rows.append((wkt, ["STN-%02d" % (i + 1), prio, round(off, 2)]))
    rng.shuffle(survey_rows)
    survey_layer = ("PointZ", [("station_tag", "str"), ("priority", "str"), ("design_off", "double")], survey_rows)
    return road_layer, survey_layer


def build_flight_strips():
    """Zone 4 (Bottom-Left): 30 UAV frames (18 deg tilt), cleanly separated below road."""
    strips, frames, fw, fh, rot = 5, 6, 130.0, 95.0, 18.0
    a = math.radians(rot)
    ox, oy = OX - 550.0, OY - 1550.0

    def rpt(x, y):
        return (ox + x * math.cos(a) - y * math.sin(a), oy + x * math.sin(a) + y * math.cos(a))

    items = []
    for s in range(strips):
        for f in range(frames):
            x0, y0 = s * (fw * 1.18), f * (fh * 0.90)
            ring = [rpt(x0, y0), rpt(x0 + fw, y0), rpt(x0 + fw, y0 + fh),
                    rpt(x0, y0 + fh), rpt(x0, y0)]
            wkt = "Polygon ((%s))" % ", ".join("%.3f %.3f" % p for p in ring)
            items.append((wkt, ["L%02d-F%02d" % (s + 1, f + 1), s + 1]))
    rng = random.Random(13)
    rng.shuffle(items)
    return ("Polygon", [("frame_id", "str"), ("strip_hint", "int")], items)


def build_landmarks_radial():
    """Zone 5 (Middle-Right): 16 radial landmarks in an open circular plaza."""
    cx, cy = OX + 2250.0, OY - 350.0
    names = [
        "North Gate", "Al Mina", "East Tower", "Harbor Point", "Corniche", "South Park",
        "Clock Roundabout", "Old Souq", "West Ridge", "Fort Hill", "Oasis Well",
        "Civic Hall", "North Mosque", "Market Square", "Falaj Spring", "Hilltop Beacon",
    ]
    rows = []
    for i, en in enumerate(names):
        az = math.radians(i * (360.0 / len(names)) + 7.5)
        rad = 220.0 + (i % 3) * 110.0
        px = cx + rad * math.sin(az)
        py = cy + rad * math.cos(az)
        wkt = "Point (%.3f %.3f)" % (px, py)
        rows.append((wkt, [en, round(rad, 1)]))
    rng = random.Random(55)
    rng.shuffle(rows)
    return ("Point", [("name_en", "str"), ("radius_m", "double")], rows)


def write_recipes():
    os.makedirs(RECIPES_DIR, exist_ok=True)
    # Remove any old recipe files so the folder stays clean
    for f in os.listdir(RECIPES_DIR):
        if f.endswith(".json"):
            os.remove(os.path.join(RECIPES_DIR, f))
    recipes = {
        "01_simple_points_east_north.json": {
            "name": "Simple points: Easting (West → East), then Northing",
            "levels": [
                {"criterion": "coordinate", "descending": False, "params": {"axis": "x", "point_mode": "centroid", "crs": ""}},
                {"criterion": "coordinate", "descending": True, "params": {"axis": "y", "point_mode": "centroid", "crs": ""}},
            ],
            "numbering": {"field": "sort_order", "template": "P{n:02d}"},
        },
        "02_map_sheets_grid_zigzag.json": {
            "name": "Map sheets: 25° tilted grid (zig-zag)",
            "levels": [
                {"criterion": "reading_order", "params": {"start_corner": "TL", "axis": "rows", "serpentine": True, "rotation": 25.0}}
            ],
            "numbering": {"field": "sheet_no", "template": "S{n:02d}"},
        },
        "03_parcels_by_block.json": {
            "name": "Parcels: grid order inside each block",
            "levels": [
                {"criterion": "reading_order", "params": {"start_corner": "TL", "serpentine": True, "point_mode": "point_on_surface"}}
            ],
            "partition": {"fields": ["block"]},
            "numbering": {"field": "parcel_id", "template": "{@block}-P{n:02d}", "restart_per_group": True},
        },
        "04_survey_points_visit_tour.json": {
            "name": "Survey stations: shortest visit tour",
            "levels": [
                {"criterion": "nn_chain", "params": {"start": "TL", "two_opt": True, "time_budget": 3.0}}
            ],
            "numbering": {"field": "visit_no", "template": "V{n:02d}"},
        },
    }
    for fname, data in recipes.items():
        with open(os.path.join(RECIPES_DIR, fname), "w", encoding="utf-8") as fh:
            json.dump(data, fh, indent=2, ensure_ascii=False)
    print("Wrote %d sample recipes" % len(recipes))


def _write_gpkg(path, layers):
    import geopandas as gpd
    import pandas as pd
    import shapely

    if os.path.exists(path):
        os.remove(path)
    for idx, (name, (_geom, fields, rows)) in enumerate(layers):
        geoms = [shapely.from_wkt(wkt) if wkt else None for wkt, _ in rows]
        cols = {fn: [r[1][i] for r in rows] for i, (fn, _) in enumerate(fields)}
        gdf = gpd.GeoDataFrame(pd.DataFrame(cols), geometry=geoms, crs=CRS_AUTH)
        gdf.to_file(path, layer=name, driver="GPKG", mode="w" if idx == 0 else "a")
        print("Wrote %-20s -> %-22s (%d features)" % (os.path.basename(path), name, len(gdf)))


def _write_dem():
    import numpy as np
    import rasterio
    from rasterio.transform import from_origin

    xmin, ymax = OX - 900.0, OY + 1900.0
    px_size = 25.0
    cols, rows_n = 188, 152
    arr = np.empty((rows_n, cols), dtype=np.float32)
    for r in range(rows_n):
        y = ymax - (r + 0.5) * px_size
        for c in range(cols):
            x = xmin + (c + 0.5) * px_size
            arr[r, c] = -9999.0 if (r < 6 and c < 6) else _elev(x, y)
    transform = from_origin(xmin, ymax, px_size, px_size)
    with rasterio.open(
        DEM_PATH, "w", driver="GTiff", height=rows_n, width=cols, count=1,
        dtype="float32", crs=CRS_AUTH, transform=transform, nodata=-9999.0, compress="deflate"
    ) as dst:
        dst.write(arr, 1)
    print("Wrote raster %-22s (%dx%d, %.1f KB)" % ("sort_demo_dem.tif", cols, rows_n, os.path.getsize(DEM_PATH) / 1024.0))


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    _write_gpkg(SIMPLE_PATH, [("points_simple", build_points_simple())])

    road_layer, survey_layer = build_road_and_survey()
    pack_layers = [
        ("rotated_map_sheets", build_rotated_map_sheets()),
        ("parcels", build_parcels()),
        ("road_corridor", road_layer),
        ("survey_points_3d", survey_layer),
        ("flight_strips", build_flight_strips()),
        ("landmarks_radial", build_landmarks_radial()),
    ]
    _write_gpkg(GPKG_PATH, pack_layers)
    _write_dem()
    write_recipes()


if __name__ == "__main__":
    main()
