# -*- coding: utf-8 -*-
"""Integration tests: SORT on real QGIS layers."""

import os
import tempfile

import pytest
from helpers import labels_in_order, memory_layer, rotated_sheet_grid
from qgis.core import (
    QgsCoordinateReferenceSystem,
    QgsProject,
    QgsRasterLayer,
    QgsVectorLayer,
)

from sort_toolkit.core import spec as S
from sort_toolkit.qgis_bridge import layer_actions, writers
from sort_toolkit.qgis_bridge.keys import (
    FeatureInput,
    SortSetupError,
    representative_point,
    vertex_list,
)
from sort_toolkit.qgis_bridge.runner import run_sort


def make_spec(levels, **kw):
    spec = S.new_spec()
    spec["levels"] = levels
    for k, v in kw.items():
        if k in spec["numbering"]:
            spec["numbering"][k] = v
        elif k == "partition":
            spec["partition"].update(v)
        else:
            spec[k] = v
    return spec


def level(criterion, descending=False, nulls_first=False, text_mode="natural", locale="", **params):
    lv = S.new_level(criterion, **params)
    lv.update(descending=descending, nulls_first=nulls_first, text_mode=text_mode, locale=locale)
    return lv


def run(layer, spec, **kw):
    return run_sort(FeatureInput.from_layer(layer, spec.get("selected_only", False)), spec, **kw)


# ---------------------------------------------------------------- 1 map sheets
def test_rotated_sheets_serpentine_from_top_left():
    layer = rotated_sheet_grid(rows=8, cols=12, rotation=25.0)
    spec = make_spec([level("reading_order", start_corner="TL", serpentine=True, rotation=25.0)])
    out = run(layer, spec)
    expected = []
    for r in range(8):
        cols = range(12) if r % 2 == 0 else range(11, -1, -1)
        expected += ["%d-%d" % (r, c) for c in cols]
    assert labels_in_order(layer, out) == expected
    assert [it.n for it in out.items] == list(range(1, 97))


def test_unrotated_reading_on_rotated_grid_is_not_rows():
    # sanity check: without the rotation the bands are not the true rows
    layer = rotated_sheet_grid(rows=4, cols=6, rotation=25.0)
    spec = make_spec([level("reading_order", start_corner="TL")])
    out = run(layer, spec)
    assert labels_in_order(layer, out)[:6] != ["0-%d" % c for c in range(6)]


# ---------------------------------------------------------------- 2 parcels in blocks, language rules
PARCELS = [
    ("Polygon ((0 0, 10 0, 10 10, 0 10, 0 0))", [1, "Åre", 120.0]),
    ("Polygon ((20 0, 30 0, 30 10, 20 10, 20 0))", [1, "Malmö", 90.0]),
    ("Polygon ((40 0, 50 0, 50 10, 40 10, 40 0))", [1, "Zebra", 90.0]),
    ("Polygon ((0 100, 10 100, 10 110, 0 110, 0 100))", [2, "Bergen", 50.0]),
    ("Polygon ((20 100, 30 100, 30 110, 20 110, 20 100))", [2, "b10", 60.0]),
    ("Polygon ((40 100, 50 100, 50 110, 40 110, 40 100))", [2, "b2", None]),
]


def parcels():
    return memory_layer("Polygon", "EPSG:32640",
                        ["block:integer", "name:string", "value:double"], PARCELS, "parcels")


def test_partition_locale_template_in_place_and_undo():
    layer = parcels()
    spec = make_spec([level("attribute", field="name", text_mode="locale", locale="sv")],
                     partition={"fields": ["block"]}, template="BLK{@block}-P{n:03d}",
                     field="parcel_id")
    out = run(layer, spec)
    names = labels_in_order(layer, out, "name")
    assert names == ["Malmö", "Zebra", "Åre", "b2", "b10", "Bergen"]
    msg = writers.write_in_place(layer, spec, out)
    assert "undo" in msg.lower()
    assert layer.isEditable()
    ids = {f["name"]: f["parcel_id"] for f in layer.getFeatures()}
    assert ids["Malmö"] == "BLK1-P001" and ids["Åre"] == "BLK1-P003"
    assert ids["b2"] == "BLK2-P001" and ids["Bergen"] == "BLK2-P003"
    # one undo step removes the field and the values
    layer.undoStack().undo()
    assert layer.fields().indexOf("parcel_id") < 0
    layer.rollBack()


def test_rank_modes_and_nulls():
    layer = parcels()
    spec = make_spec([level("attribute", field="value", descending=True)], mode="competition")
    out = run(layer, spec)
    assert [it.value for it in out.items] == [120.0, 90.0, 90.0, 60.0, 50.0, None]
    assert [it.n for it in out.items] == [1, 2, 2, 4, 5, 6]


def test_commit_in_place():
    layer = parcels()
    spec = make_spec([level("measure", measure="area")], write_value_field=True)
    out = run(layer, spec)
    writers.write_in_place(layer, spec, out, commit=True)
    assert not layer.isEditable()
    assert layer.fields().indexOf("sort_order") >= 0
    assert layer.fields().indexOf("sort_value") >= 0


def test_existing_edit_session_is_respected():
    layer = parcels()
    layer.startEditing()
    f = next(layer.getFeatures())
    layer.changeAttributeValue(f.id(), layer.fields().indexOf("value"), 999.0)
    spec = make_spec([level("fid")])
    out = run(layer, spec)
    writers.write_in_place(layer, spec, out, commit=True)  # commit ignored: user owns the session
    assert layer.isEditable()
    assert layer.getFeature(f.id())["value"] == 999.0
    layer.rollBack()


def test_direct_write():
    layer = parcels()
    spec = make_spec([level("fid", descending=True)])
    out = run(layer, spec)
    writers.write_in_place(layer, spec, out, direct=True)
    assert not layer.isEditable()
    vals = sorted((f.id(), f["sort_order"]) for f in layer.getFeatures())
    assert [v for _, v in vals] == [6, 5, 4, 3, 2, 1]


# ---------------------------------------------------------------- 3 road chainage
def road_and_points():
    road = memory_layer("LineString", "EPSG:32640", ["id:integer"],
                        [("LineString (0 0, 100 0, 200 100)", [1])], "road")
    pts = memory_layer("Point", "EPSG:32640", ["label:string"], [
        ("Point (150 40)", ["c"]), ("Point (10 -5)", ["a"]), ("Point (60 8)", ["b"]),
        ("Point (190 110)", ["d"])], "survey")
    QgsProject.instance().addMapLayer(road)
    return road, pts


def test_chainage_and_signed_offset():
    road, pts = road_and_points()
    spec = make_spec([level("chainage", layer=road.id())], write_value_field=True)
    out = run(pts, spec)
    assert labels_in_order(pts, out) == ["a", "b", "c", "d"]
    spec = make_spec([level("offset", layer=road.id())])
    out = run(pts, spec)
    offs = {pts.getFeature(it.fid)["label"]: it.value for it in out.items}
    assert offs["a"] > 0          # right of the road (south of an eastward line)
    assert offs["b"] < 0          # left
    assert offs["d"] < 0          # left of the north-east leg
    QgsProject.instance().removeMapLayer(road.id())


def test_distance_to_layer():
    road, pts = road_and_points()
    spec = make_spec([level("distance_layer", layer=road.id())])
    out = run(pts, spec)
    assert labels_in_order(pts, out)[0] == "a"       # 5 m from the road
    assert out.items[0].value == pytest.approx(5.0)
    QgsProject.instance().removeMapLayer(road.id())


def test_missing_reference_layer_is_reported():
    _, pts = road_and_points()
    spec = make_spec([level("chainage", layer="does-not-exist")])
    with pytest.raises(SortSetupError):
        run(pts, spec)


# ---------------------------------------------------------------- 4 Z, raster
def test_z_sort_and_raster_value():
    pts = memory_layer("PointZ", "EPSG:32640", ["label:string"], [
        ("PointZ (5 5 30)", ["mid"]), ("PointZ (15 5 10)", ["low"]),
        ("PointZ (25 5 50)", ["high"])], "z")
    spec = make_spec([level("coordinate", axis="z", descending=True)])
    out = run(pts, spec)
    assert labels_in_order(pts, out) == ["high", "mid", "low"]

    from osgeo import gdal, osr
    path = os.path.join(tempfile.mkdtemp(), "dem.tif")
    ds = gdal.GetDriverByName("GTiff").Create(path, 3, 1, 1, gdal.GDT_Float32)
    ds.SetGeoTransform((0, 10, 0, 10, 0, -10))
    srs = osr.SpatialReference()
    srs.ImportFromEPSG(32640)
    ds.SetProjection(srs.ExportToWkt())
    ds.GetRasterBand(1).WriteArray(__import__("numpy").array([[7.0, 3.0, 9.0]]))
    ds = None
    dem = QgsRasterLayer(path, "dem")
    assert dem.isValid()
    QgsProject.instance().addMapLayer(dem)
    spec = make_spec([level("raster", layer=dem.id(), band=1)])
    out = run(pts, spec)
    assert labels_in_order(pts, out) == ["low", "mid", "high"]
    assert [it.value for it in out.items] == [3.0, 7.0, 9.0]
    QgsProject.instance().removeMapLayer(dem.id())


# ---------------------------------------------------------------- 5 messy data
def test_messy_geometries_and_mixed_values():
    layer = memory_layer("MultiPolygon", "EPSG:32640", ["v:string"], [
        (None, ["x"]),
        ("MultiPolygon (((0 0, 4 0, 4 4, 0 4, 0 0)),((10 10, 11 10, 11 11, 10 11, 10 10)))", ["10"]),
        ("MultiPolygon (((0 0, 1 0, 1 1, 0 1, 0 0)))", ["2"]),
        ("MultiPolygon EMPTY", [None]),
    ], "messy")
    spec = make_spec([level("measure", measure="area", descending=True)])
    out = run(layer, spec)
    vals = [it.value for it in out.items]
    assert vals[:2] == [17.0, 1.0] and vals[2:] == [None, None]
    spec = make_spec([level("hilbert")])
    out = run(layer, spec)
    assert len(out.items) == 4 and out.items[-1].value is None
    spec = make_spec([level("attribute", field="v")])
    out = run(layer, spec)
    assert [it.value for it in out.items] == ["2", "10", "x", None]


# ---------------------------------------------------------------- geometry helpers
def test_vertex_mean_drops_closing_vertex():
    from qgis.core import QgsGeometry
    g = QgsGeometry.fromWkt("Polygon ((0 0, 10 0, 10 10, 0 10, 0 0))")
    assert len(vertex_list(g)) == 4
    vm = representative_point(g, "vertex_mean")
    assert vm[:2] == (5.0, 5.0)
    tri = QgsGeometry.fromWkt("Polygon ((0 0, 30 0, 0 30, 0 0))")
    assert representative_point(tri, "vertex_mean")[:2] == (10.0, 10.0)
    line = QgsGeometry.fromWkt("LineString (0 0, 10 0, 10 30)")
    assert representative_point(line, "midpoint")[:2] == (10.0, 10.0)
    assert representative_point(line, "last_vertex")[:2] == (10.0, 30.0)
    z = QgsGeometry.fromWkt("LineStringZ (0 0 2, 10 0 4)")
    assert representative_point(z, "centroid")[2] == 3.0


def test_geodesic_area_auto_on_geographic():
    layer = memory_layer("Polygon", "EPSG:4326", ["label:string"], [
        ("Polygon ((58 23, 58.01 23, 58.01 23.01, 58 23.01, 58 23))", ["small"]),
        ("Polygon ((58 23, 58.02 23, 58.02 23.02, 58 23.02, 58 23))", ["big"])], "geo")
    spec = make_spec([level("measure", measure="area")])
    out = run(layer, spec)
    assert labels_in_order(layer, out) == ["small", "big"]
    # about 1.02 km x 1.11 km = ~1.13 km2: metres, not square degrees
    assert 1.0e6 < out.items[0].value < 1.3e6
    spec = make_spec([level("measure", measure="area", geodesic="never")])
    out = run(layer, spec)
    assert out.warnings and out.items[0].value < 1e-3


def test_coordinate_in_other_crs():
    layer = memory_layer("Point", "EPSG:32640", ["label:string"], [
        ("Point (600000 2600000)", ["a"]), ("Point (610000 2590000)", ["b"])], "utm")
    spec = make_spec([level("coordinate", axis="x", crs="EPSG:4326")], write_value_field=True)
    out = run(layer, spec)
    assert 57.0 < out.items[0].value < 58.5    # longitude in degrees


def test_expression_and_partition_expression():
    layer = parcels()
    spec = make_spec([level("expression", expression="$area * -1")],
                     partition={"expression": '"block" % 2', "order": "key_desc"})
    out = run(layer, spec)
    assert out.stats["groups"] == 2
    assert out.items[0].group == (1,)


def test_bad_expression_reports_setup_error():
    layer = parcels()
    spec = make_spec([level("expression", expression="1 +")])
    with pytest.raises(SortSetupError):
        run(layer, spec)


def test_selected_only():
    layer = parcels()
    layer.selectByIds([1, 2])
    spec = make_spec([level("fid", descending=True)], selected_only=True)
    out = run(layer, spec)
    assert out.fids_in_order == [2, 1]


# ---------------------------------------------------------------- outputs
def test_new_layer_save_and_reload_keeps_order():
    layer = rotated_sheet_grid(rows=3, cols=4, rotation=0.0)
    spec = make_spec([level("reading_order", start_corner="BL")])
    finput = FeatureInput.from_layer(layer)
    out = run_sort(finput, spec)
    new = writers.create_sorted_layer(finput, spec, out)
    got = [f["label"] for f in new.getFeatures()]
    assert got == labels_in_order(layer, out)
    assert [f["sort_order"] for f in new.getFeatures()] == list(range(1, 13))
    assert [f["orig_fid"] for f in new.getFeatures()] == out.fids_in_order
    path = os.path.join(tempfile.mkdtemp(), "sorted.gpkg")
    writers.save_layer(new, path)
    reloaded = QgsVectorLayer(path, "r", "ogr")
    assert [f["label"] for f in reloaded.getFeatures()] == got


def test_sequence_path_and_layer_actions():
    layer = parcels()
    spec = make_spec([level("reading_order")], partition={"fields": ["block"]})
    out = run(layer, spec)
    path = writers.sequence_path_layer(out, layer.crs())
    assert path.featureCount() == 2
    assert all(f["n_points"] == 3 for f in path.getFeatures())
    writers.write_in_place(layer, spec, out, commit=True)
    assert layer_actions.set_rendering_order(layer, "sort_order")
    assert layer.renderer().orderByEnabled()
    layer_actions.set_attribute_table_sort(layer, "sort_order")
    assert layer.attributeTableConfig().sortExpression() == '"sort_order"'
    assert layer_actions.select_first(layer, out, count=2) == 2
    assert sorted(layer.selectedFeatureIds()) == sorted(out.fids_in_order[:2])


def test_shapefile_field_name_limit():
    path = os.path.join(tempfile.mkdtemp(), "p.shp")
    writers.save_layer(parcels(), path)
    shp = QgsVectorLayer(path, "shp", "ogr")
    spec = make_spec([level("fid")], field="a_very_long_name")
    out = run(shp, spec)
    with pytest.raises(writers.WriteError):
        writers.write_in_place(shp, spec, out)


def test_attribute_sort_matches_native_order_by_expression():
    import processing
    layer = parcels()
    res = processing.run("native:orderbyexpression",
                         {"INPUT": layer, "EXPRESSION": '"value"', "ASCENDING": True,
                          "NULLS_FIRST": False, "OUTPUT": "memory:"})
    native = [f["name"] for f in res["OUTPUT"].getFeatures()]
    spec = make_spec([level("attribute", field="value")])
    out = run(layer, spec)
    ours = labels_in_order(layer, out, "name")
    # ties (90, 90) may be ordered differently; compare the value sequence and the untied ends
    assert [layer.getFeature(fid)["value"] for fid in out.fids_in_order][:5] == \
        [f["value"] for f in res["OUTPUT"].getFeatures()][:5]
    assert ours[0] == native[0] and ours[-1] == native[-1]


def test_nn_chain_on_layer_reports_length():
    layer = memory_layer("Point", "EPSG:32640", ["label:string"],
                         [("Point (%d 0)" % x, [str(x)]) for x in (5, 1, 3, 2, 4)], "line")
    spec = make_spec([level("nn_chain", start="BL")])
    out = run(layer, spec)
    assert labels_in_order(layer, out) == ["1", "2", "3", "4", "5"]
    assert out.stats["path_length"] == pytest.approx(4.0)


def test_crs_object_roundtrip():
    assert QgsCoordinateReferenceSystem("EPSG:32640").isValid()
