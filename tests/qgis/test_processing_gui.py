# -*- coding: utf-8 -*-
"""Processing algorithms and the dock, run headless."""

import json

import pytest
from helpers import labels_in_order, memory_layer, rotated_sheet_grid
from qgis.core import QgsApplication, QgsProject
from qgis.gui import QgsMapCanvas

from sort_toolkit.core import spec as S
from sort_toolkit.processing.provider import SortProvider


@pytest.fixture(scope="module")
def provider():
    p = SortProvider()
    assert QgsApplication.processingRegistry().addProvider(p)
    yield p
    QgsApplication.processingRegistry().removeProvider(p)


def test_provider_lists_algorithms(provider):
    ids = sorted(a.id() for a in provider.algorithms())
    assert ids == ["sort:sequencepath", "sort:sortfeatures", "sort:spatialorder"]


def test_spatialorder_serpentine_with_groups(provider):
    import processing
    layer = rotated_sheet_grid(rows=4, cols=4, rotation=0.0)
    # add a group field: left half / right half via expression layer
    res = processing.run("native:fieldcalculator", {
        "INPUT": layer, "FIELD_NAME": "half", "FIELD_TYPE": 2, "FIELD_LENGTH": 10,
        "FORMULA": "CASE WHEN x(centroid($geometry)) < 600200 THEN 'W' ELSE 'E' END",
        "OUTPUT": "memory:"})
    grouped = res["OUTPUT"]
    out = processing.run("sort:spatialorder", {
        "INPUT": grouped, "METHOD": 1, "POINT_MODE": 0, "START_CORNER": 0, "AXIS": 0,
        "ROTATION": 0, "TOLERANCE": 0, "GROUP_FIELDS": ["half"], "FIELD_NAME": "sheet",
        "START": 1, "STEP": 1, "TEMPLATE": "{group}{n:02d}", "OUTPUT": "memory:"})["OUTPUT"]
    rows = [(f["half"], f["label"], f["sheet"]) for f in out.getFeatures()]
    # groups are ordered E then W (natural ascending); each serpentine from the top-left
    assert [r[2] for r in rows[:4]] == ["E01", "E02", "E03", "E04"]
    assert [r[1] for r in rows[:4]] == ["0-2", "0-3", "1-3", "1-2"]
    assert [r[1] for r in rows[8:12]] == ["0-0", "0-1", "1-1", "1-0"]


def test_sortfeatures_with_json_spec(provider):
    import processing
    layer = memory_layer("Point", "EPSG:32640", ["name:string", "cls:string"], [
        ("Point (0 0)", ["a10", "Low"]), ("Point (1 0)", ["a2", "High"]),
        ("Point (2 0)", ["a1", "Low"]), ("Point (3 0)", ["b", "Medium"])], "pts")
    spec = {"levels": [
        {"criterion": "category", "params": {"expression": '"cls"',
                                             "values": ["High", "Medium", "Low"]}},
        {"criterion": "attribute", "params": {"field": "name"}, "text_mode": "natural"}],
        "numbering": {"field": "rank", "template": "R{n}"}}
    out = processing.run("sort:sortfeatures", {"INPUT": layer, "SPEC": json.dumps(spec),
                                               "OUTPUT": "memory:"})["OUTPUT"]
    assert [f["name"] for f in out.getFeatures()] == ["a2", "b", "a1", "a10"]
    assert [f["rank"] for f in out.getFeatures()] == ["R1", "R2", "R3", "R4"]
    assert [f["orig_fid"] for f in out.getFeatures()] == [2, 4, 3, 1]


def test_sortfeatures_bad_spec_raises(provider):
    import processing
    from qgis.core import QgsProcessingException
    layer = memory_layer("Point", "EPSG:32640", ["name:string"], [("Point (0 0)", ["a"])])
    with pytest.raises(QgsProcessingException):
        processing.run("sort:sortfeatures", {"INPUT": layer, "SPEC": '{"levels": []}',
                                             "OUTPUT": "memory:"})


def test_sequencepath_for_polygons(provider):
    import processing
    layer = rotated_sheet_grid(rows=2, cols=3, rotation=0.0)
    numbered = processing.run("sort:spatialorder", {
        "INPUT": layer, "METHOD": 1, "POINT_MODE": 0, "START_CORNER": 0, "AXIS": 0,
        "FIELD_NAME": "sort_order", "START": 1, "STEP": 1, "OUTPUT": "memory:"})["OUTPUT"]
    path = processing.run("sort:sequencepath", {
        "INPUT": numbered, "ORDER_EXPRESSION": '"sort_order"', "DESCENDING": False,
        "POINT_MODE": 0, "OUTPUT": "memory:"})["OUTPUT"]
    feats = list(path.getFeatures())
    assert len(feats) == 1 and feats[0]["n_points"] == 6
    assert feats[0]["length"] == pytest.approx(500.0)   # 2 + 1 + 2 steps of 100 m


# ---------------------------------------------------------------- dock
class _RecordingBar:
    def __init__(self, sink):
        self.sink = sink

    def pushMessage(self, title, text, level=None, duration=0):  # noqa: N802
        self.sink.append(text)


class FakeIface:
    def __init__(self):
        self.canvas = QgsMapCanvas()
        self.messages = []
        self.bar = _RecordingBar(self.messages)

    def mapCanvas(self):  # noqa: N802
        return self.canvas

    def messageBar(self):  # noqa: N802
        return self.bar


@pytest.fixture
def dock():
    from sort_toolkit.gui.dock import SortDock
    from qgis.core import QgsSettings
    QgsSettings().remove("sort_toolkit/last_spec")
    iface = FakeIface()
    d = SortDock(iface)
    yield d
    d.remove_preview()
    d.deleteLater()


def test_dock_builds_every_criterion_form(dock):
    from sort_toolkit.core import criteria as C
    layer = rotated_sheet_grid(rows=2, cols=2)
    QgsProject.instance().addMapLayer(layer)
    dock.layer_combo.setLayer(layer)
    for key, cdef in C.CRITERIA.items():
        dock.family_combo.setCurrentIndex(dock.family_combo.findData(cdef["family"]))
        dock.criterion_combo.setCurrentIndex(dock.criterion_combo.findData(key))
        assert dock.levels[0]["criterion"] == key
        assert set(dock.param_form.values()) == {p["name"] for p in cdef["params"]}
    QgsProject.instance().removeMapLayer(layer.id())


def test_dock_run_in_place_and_preview(dock):
    layer = rotated_sheet_grid(rows=3, cols=3, rotation=0.0)
    QgsProject.instance().addMapLayer(layer)
    spec = S.new_spec()
    spec["levels"] = [S.new_level("reading_order", serpentine=True)]
    spec["numbering"]["template"] = "S{n:02d}"
    dock.layer_combo.setLayer(layer)
    dock.load_spec(spec)
    assert dock.level_list.count() == 1
    dock.out_inplace.setChecked(True)
    dock.out_commit.setChecked(True)
    dock.out_path.setChecked(True)
    dock.out_render.setChecked(True)
    dock.run()
    values = {f["label"]: f["sort_order"] for f in layer.getFeatures()}
    assert values["0-0"] == "S01" and values["1-2"] == "S04" and values["2-2"] == "S09"
    assert layer.renderer().orderByEnabled()
    paths = [lyr for lyr in QgsProject.instance().mapLayers().values()
             if "sequence path" in lyr.name()]
    assert len(paths) == 1
    dock.preview_btn.setChecked(True)
    assert dock.preview is not None and len(dock.preview.runs[0]) == 9
    dock.canvas.resize(400, 300)
    dock.canvas.setExtent(layer.extent())
    from qgis.PyQt.QtGui import QImage, QPainter
    img = QImage(400, 300, QImage.Format.Format_ARGB32)
    img.fill(0)
    painter = QPainter(img)
    dock.preview.paint(painter)   # must not raise
    painter.end()
    for lyr in paths + [layer]:
        QgsProject.instance().removeMapLayer(lyr.id())


def test_dock_spec_roundtrip_and_presets(dock):
    from sort_toolkit.gui import presets
    names = [n for n, _, builtin in presets.list_presets() if builtin]
    assert len(names) == 8
    for i in range(dock.preset_combo.count()):
        dock.preset_combo.setCurrentIndex(i)
        dock._load_preset()
        spec = dock.current_spec()
        S.normalize(spec, strict=False)
    dock.add_level_count = dock.level_list.count()
    dock._add_level()
    assert dock.level_list.count() == dock.add_level_count + 1
    dock._move_level(-1)
    dock._remove_level()
    assert dock.level_list.count() == dock.add_level_count


def test_dock_reports_missing_field(dock):
    layer = rotated_sheet_grid(rows=2, cols=2)
    QgsProject.instance().addMapLayer(layer)
    dock.layer_combo.setLayer(layer)
    spec = S.new_spec()
    spec["levels"] = [S.new_level("attribute", field="nope")]
    dock.load_spec(spec)
    dock.run()   # must not raise; error goes to the message bar
    assert dock.iface.messages
    QgsProject.instance().removeMapLayer(layer.id())


def test_new_layer_output_from_dock(dock):
    layer = memory_layer("Point", "EPSG:32640", ["v:integer"],
                         [("Point (0 0)", [3]), ("Point (1 1)", [1]), ("Point (2 2)", [2])], "v")
    QgsProject.instance().addMapLayer(layer)
    dock.layer_combo.setLayer(layer)
    spec = S.new_spec()
    spec["levels"] = [S.new_level("attribute", field="v")]
    dock.load_spec(spec)
    dock.out_inplace.setChecked(False)
    dock.out_newlayer.setChecked(True)
    dock.run()
    new = [lyr for lyr in QgsProject.instance().mapLayers().values() if lyr.name() == "v (sorted)"]
    assert len(new) == 1
    assert [f["v"] for f in new[0].getFeatures()] == [1, 2, 3]
    assert layer.fields().indexOf("sort_order") < 0   # input untouched
    for lyr in new + [layer]:
        QgsProject.instance().removeMapLayer(lyr.id())


def test_labels_helper_sanity():
    layer = rotated_sheet_grid(rows=1, cols=2)
    assert sorted(f["label"] for f in layer.getFeatures()) == ["0-0", "0-1"]
    assert labels_in_order  # imported helper is used elsewhere
