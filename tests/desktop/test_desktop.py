# -*- coding: utf-8 -*-
"""Tests for SORT Desktop (no QGIS needed).

Needs the desktop requirements: pip install -r requirements-desktop.txt pytest
"""

import os
import sys

import pytest

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, ROOT)

pytest.importorskip("geopandas")
pytest.importorskip("pyogrio")
pytest.importorskip("rasterio")

import shapely  # noqa: E402

from sort_desktop import expressions as E  # noqa: E402
from sort_desktop import writers  # noqa: E402
from sort_desktop.data import list_layers, read_vector  # noqa: E402
from sort_desktop.keys import measure_value, representative_point  # noqa: E402
from sort_desktop.runner import SortSetupError, run_sort  # noqa: E402
from sort_toolkit.core import spec as S  # noqa: E402

PACK = os.path.join(ROOT, "sample_data", "sort_demo_pack.gpkg")
DEM = os.path.join(ROOT, "sample_data", "sort_demo_dem.tif")
COUNTRIES = os.path.join(ROOT, "sample_data", "natural_earth", "ne_110m_admin_0_countries.geojson")
ROAD = PACK + "|layername=road_corridor"


def level(criterion, descending=False, **params):
    lv = S.new_level(criterion, **params)
    lv["descending"] = descending
    return lv


def make_spec(levels, partition=None, **num):
    s = S.new_spec()
    s["levels"] = levels
    if partition:
        s["partition"].update(partition)
    s["numbering"].update(num)
    return s


def names(src, outcome, field):
    return [src.attributes.loc[it.fid, field] for it in outcome.items]


# ---------------------------------------------------------------- expressions
def ev(text, **attrs):
    return E.Expression(text).evaluate({"attrs": attrs, "fid": 7, "geom": None, "row_number": 1})


def test_expression_basics():
    assert ev("1 + 2 * 3") == 7
    assert ev("'a' || 'b' || 3") == "ab3"
    assert ev('upper("name")', name="nizwa") == "NIZWA"
    assert ev("substr('abcdef', 2, 3)") == "bcd"
    assert ev("lpad(5, 3, '0')") == "005"
    assert ev("CASE WHEN x > 10 THEN 'big' WHEN x > 5 THEN 'mid' ELSE 'small' END", x=7) == "mid"
    assert ev("if(x IS NULL, 'none', 'set')", x=None) == "none"
    assert ev("x IN (1, 2, 3)", x=2) is True
    assert ev("'Muscat' LIKE 'Mus%'") is True
    assert ev("'muscat' ILIKE 'MUS%'") is True
    assert ev("round(2.5)") == 3 and ev("round(-2.5)") == -3
    assert ev("coalesce(NULL, NULL, 'x')") == "x"
    assert ev("$id") == 7


def test_expression_null_logic():
    assert ev("NULL + 1") is None
    assert ev("NULL = 1") is None
    assert ev("NULL AND FALSE") is False
    assert ev("NULL OR TRUE") is True
    assert ev("NOT NULL") is None


def test_expression_errors():
    with pytest.raises(E.ExpressionError):
        E.Expression("1 +")
    with pytest.raises(E.ExpressionError):
        E.Expression("nosuchfunc(1)")
    assert "not found" in E.validate('"missing" + 1', ["a", "b"])
    assert E.validate('"a" + 1', ["a"]) == ""


# ---------------------------------------------------------------- geometry helpers
def test_representative_points_and_measures():
    square = shapely.Polygon([(0, 0), (10, 0), (10, 10), (0, 10)])
    assert representative_point(square, "centroid")[:2] == (5.0, 5.0)
    # closing vertex is not counted twice in the vertex mean
    assert representative_point(square, "vertex_mean")[:2] == (5.0, 5.0)
    assert representative_point(square, "first_vertex")[:2] == (0.0, 0.0)
    assert measure_value(square, "area") == 100.0
    assert measure_value(square, "perimeter") == 40.0
    assert measure_value(square, "vertex_count") == 5
    line = shapely.LineString([(0, 0), (3, 4)])
    assert measure_value(line, "length") == 5.0
    assert abs(measure_value(line, "orientation") - 36.8699) < 1e-3
    assert representative_point(line, "midpoint")[:2] == (1.5, 2.0)


# ---------------------------------------------------------------- sample data runs
def test_sample_pack_layers():
    layers = [n for n, _ in list_layers(PACK)]
    assert layers == ["rotated_map_sheets", "parcels", "road_corridor", "survey_points_3d",
                      "flight_strips", "landmarks_radial"]
    simple = os.path.join(ROOT, "sample_data", "points_simple.gpkg")
    assert [n for n, _ in list_layers(simple)] == ["points_simple"]


def test_new_level_descending_is_a_level_option():
    lv = S.new_level("measure", descending=True, measure="area")
    assert lv["descending"] is True
    assert "descending" not in lv["params"]


def test_groups_natural_text_and_template():
    src = read_vector(PACK, "parcels")
    spec = make_spec([level("attribute", field="name")], {"fields": ["block"]},
                     field="parcel_id", template="{@block}-P{n:02d}")
    out = run_sort(src, spec)
    blk1 = [n for n, it in zip(names(src, out, "name"), out.items) if it.group == ("BLK1",)]
    assert blk1[:3] == ["A1", "A2", "A10"]           # natural sort: 2 before 10
    assert out.items[0].label == "BLK1-P01"
    assert out.stats["groups"] == 3


def test_rank_modes_with_ties_and_nulls():
    src = read_vector(PACK, "parcels")
    out = run_sort(src, make_spec([level("attribute", descending=True, field="score")],
                                  mode="dense"))
    scores = names(src, out, "score")
    # NULL scores go last even when descending
    assert all(s != s or s is None for s in scores[-2:])
    ns = [it.n for it in out.items]
    for i in range(1, len(ns)):
        if scores[i] == scores[i - 1]:
            assert ns[i] == ns[i - 1]


def test_rotated_serpentine_reads_true_rows():
    src = read_vector(PACK, "rotated_map_sheets")
    spec = make_spec([level("reading_order", start_corner="TL", serpentine=True, rotation=25.0)])
    codes = names(src, run_sort(src, spec), "sheet_code")
    assert codes[:8] == ["S-01-%02d" % c for c in range(1, 9)]
    assert codes[8:16] == ["S-02-%02d" % c for c in range(8, 0, -1)]


def test_chainage_offset_and_raster():
    src = read_vector(PACK, "survey_points_3d")
    spec = make_spec([level("chainage", layer=ROAD), level("offset", layer=ROAD)],
                     field="station", write_value_field=True, value_field="chainage")
    out = run_sort(src, spec)
    chain = [it.value for it in out.items]
    assert chain == sorted(chain)
    assert names(src, out, "station_tag")[0] == "STN-01"
    # DEM value and Z agree closely (the sample DEM was built from the Z values)
    zs = run_sort(src, make_spec([level("coordinate", axis="z")]))
    dem = run_sort(src, make_spec([level("raster", layer=DEM, band=1)]))
    by_z = {it.fid: it.value for it in zs.items}
    diffs = [abs(it.value - by_z[it.fid]) for it in dem.items if it.value is not None]
    assert diffs and max(diffs) < 5.0


def test_angle_nn_and_curves_cover_every_feature():
    src = read_vector(PACK, "landmarks_radial")
    for crit in ("angle", "nn_chain", "hilbert", "morton", "corner_distance"):
        out = run_sort(src, make_spec([level(crit)]))
        assert sorted(it.fid for it in out.items) == sorted(src.fids)
    out = run_sort(src, make_spec([level("nn_chain")]))
    assert out.stats["path_length"] > 0


def test_ellipsoidal_area_on_geographic_crs():
    src = read_vector(COUNTRIES)
    spec = make_spec([level("measure", descending=True, measure="area")])
    out = run_sort(src, spec)
    assert names(src, out, "NAME")[0] == "Russia"
    assert 1.5e13 < out.items[0].value < 1.8e13    # m², not square degrees
    assert not out.warnings


def test_setup_errors_are_clear():
    src = read_vector(PACK, "parcels")
    with pytest.raises(SortSetupError):
        run_sort(src, make_spec([level("attribute", field="nope")]))
    with pytest.raises(SortSetupError):
        run_sort(src, make_spec([level("expression", expression='"nope" + 1')]))


# ---------------------------------------------------------------- writers
@pytest.mark.parametrize("ext", [".gpkg", ".geojson", ".fgb", ".csv"])
def test_save_sorted_copy(tmp_path, ext):
    import pyogrio
    src = read_vector(PACK, "parcels")
    spec = S.normalize(make_spec([level("attribute", field="name")], field="ord"))
    out = run_sort(src, spec)
    path = str(tmp_path / ("out" + ext))
    writers.save_result(src, spec, out, path, "sorted")
    if ext == ".csv":
        import pandas as pd
        df = pd.read_csv(path)
        assert list(df["ord"]) == list(range(1, 25))
        assert "point_x" in df.columns
        return
    df = pyogrio.read_dataframe(path, layer="sorted" if ext == ".gpkg" else None)
    assert list(df["ord"]) == list(range(1, 25))
    assert list(df["orig_fid"]) == [it.fid for it in out.items]


def test_keep_original_row_order(tmp_path):
    import pyogrio
    src = read_vector(PACK, "parcels")
    spec = S.normalize(make_spec([level("attribute", field="name")], field="ord"))
    out = run_sort(src, spec)
    path = str(tmp_path / "keep.gpkg")
    writers.save_result(src, spec, out, path, "keep", sorted_rows=False)
    df = pyogrio.read_dataframe(path)
    assert list(df["orig_fid"]) == src.fids


def test_refuses_to_overwrite_input_and_long_shapefile_names(tmp_path):
    src = read_vector(PACK, "parcels")
    spec = S.normalize(make_spec([level("fid")], field="a_very_long_name"))
    out = run_sort(src, spec)
    with pytest.raises(writers.WriteError):
        writers.save_result(src, spec, out, PACK, "parcels")
    with pytest.raises(writers.WriteError):
        writers.save_result(src, spec, out, str(tmp_path / "x.shp"))


def test_sequence_path(tmp_path):
    import pyogrio
    src = read_vector(PACK, "parcels")
    spec = S.normalize(make_spec([level("reading_order")], {"fields": ["block"]}))
    out = run_sort(src, spec)
    path = str(tmp_path / "res.gpkg")
    writers.save_sequence_path(out, src.crs, path, "path")
    df = pyogrio.read_dataframe(path, layer="path")
    assert len(df) == 3 and list(df["n_points"]) == [8, 8, 8]


# ---------------------------------------------------------------- GUI smoke test
def test_window_runs_a_sort(qapp_offscreen, tmp_path):
    from PySide6.QtCore import QSettings
    from sort_desktop.app import APP_NAME, ORG, MainWindow

    QSettings(ORG, APP_NAME).clear()
    win = MainWindow()
    win.live_check.setChecked(False)
    win.open_path(PACK, "parcels")
    win.load_spec(make_spec([level("attribute", field="name")], {"fields": ["block"]},
                            field="parcel_id", template="{@block}-{n}"))
    win.preview()
    _wait(qapp_offscreen, lambda: win.outcome is not None)
    assert win.outcome.items[0].label == "BLK1-1"
    assert win.model.rowCount() == 24
    win.out_path.setText(str(tmp_path / "gui.gpkg"))
    win.save_result()
    assert os.path.exists(str(tmp_path / "gui.gpkg"))
    win.close()


def _wait(app, cond, timeout=20.0):
    import time
    t = time.time()
    while not cond():
        app.processEvents()
        if time.time() - t > timeout:
            raise AssertionError("timed out")


@pytest.fixture(scope="module")
def qapp_offscreen():
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    pytest.importorskip("PySide6")
    from PySide6.QtWidgets import QApplication
    app = QApplication.instance() or QApplication([])
    app.setOrganizationName("GeoTools-test")
    yield app
