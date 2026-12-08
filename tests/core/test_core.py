# -*- coding: utf-8 -*-
"""Unit tests for sort_toolkit.core (no QGIS needed)."""

import datetime
import math
import os
import random
import sys

import pytest

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..")))

from sort_toolkit.core import collation, curves, numbering, sequencing  # noqa: E402
from sort_toolkit.core import spec as S  # noqa: E402
from sort_toolkit.core.engine import Record, SortEngine  # noqa: E402


# ---------------------------------------------------------------- collation
def test_natural_sort():
    words = ["a10", "a2", "A1", "b", "a02"]
    key = collation.make_text_key("natural")
    assert sorted(words, key=key) == ["A1", "a02", "a2", "a10", "b"]


def test_binary_sort_is_code_point():
    key = collation.make_text_key("binary")
    assert sorted(["b", "B", "a"], key=key) == ["B", "a", "b"]


def test_nocase_ignores_accents():
    key = collation.make_text_key("nocase")
    assert sorted(["éclair", "Eagle", "ezra"], key=key) == ["Eagle", "éclair", "ezra"]


@pytest.mark.skipif(not collation.qt_collation_available(), reason="QCollator not importable")
def test_locale_rules_and_numeric():
    key = collation.make_text_key("locale", "sv")
    words = ["Östersund", "Zebra", "Åre", "b10", "b2", "Malmö"]
    out = sorted(words, key=key)
    # Swedish rules put Å and Ö after Z; numbers inside text are numeric
    assert out == ["b2", "b10", "Malmö", "Zebra", "Åre", "Östersund"]


def test_mixed_types_do_not_crash():
    key = collation.make_text_key("natural")
    vals = [3, "x", datetime.date(2020, 1, 1), 1.5, True, "a"]
    out = sorted(vals, key=lambda v: collation.value_key(v, key))
    assert out[:3] == [True, 1.5, 3]          # numbers first (True == 1)
    assert out[3] == datetime.date(2020, 1, 1)  # then dates
    assert out[4:] == ["a", "x"]               # then text


def test_nan_is_null():
    assert collation.is_null(float("nan"))
    assert collation.is_null(None)
    assert not collation.is_null(0)


# ---------------------------------------------------------------- curves
def _d2xy(order, d):
    """Reference inverse of the Hilbert mapping, to check bijection/adjacency."""
    n = 1 << order
    x = y = 0
    s = 1
    t = d
    while s < n:
        rx = 1 & (t // 2)
        ry = 1 & (t ^ rx)
        if ry == 0:
            if rx == 1:
                x = s - 1 - x
                y = s - 1 - y
            x, y = y, x
        x += s * rx
        y += s * ry
        t //= 4
        s *= 2
    return x, y


def test_hilbert_is_bijective_and_continuous():
    order = 4
    n = 1 << order
    seen = {}
    for x in range(n):
        for y in range(n):
            d = curves.hilbert_d(order, x, y)
            assert 0 <= d < n * n
            assert d not in seen
            seen[d] = (x, y)
            assert _d2xy(order, d) == (x, y)
    for d in range(n * n - 1):
        (x1, y1), (x2, y2) = seen[d], seen[d + 1]
        assert abs(x1 - x2) + abs(y1 - y2) == 1  # consecutive cells are neighbours


def test_morton_bijective():
    order = 3
    ds = {curves.morton_d(order, x, y) for x in range(8) for y in range(8)}
    assert ds == set(range(64))
    assert curves.morton_d(order, 1, 0) == 1 and curves.morton_d(order, 0, 1) == 2


def test_curve_keys_none_passthrough():
    keys = curves.hilbert_keys([(0, 0), None, (10, 10)], order=8)
    assert keys[1] is None and keys[0] != keys[2]


# ---------------------------------------------------------------- reading order
def _grid(rows, cols, spacing=10.0, jitter=0.0, rotation=0.0, seed=1):
    rnd = random.Random(seed)
    pts, labels = [], []
    a = math.radians(rotation)
    for r in range(rows):
        for c in range(cols):
            x = c * spacing + rnd.uniform(-jitter, jitter)
            y = -r * spacing + rnd.uniform(-jitter, jitter)  # row 0 is the top row
            xr = x * math.cos(a) - y * math.sin(a)
            yr = x * math.sin(a) + y * math.cos(a)
            pts.append((xr + 1000, yr + 5000))
            labels.append((r, c))
    return pts, labels


def _ordered_labels(points, labels, **kw):
    keys, _ = sequencing.reading_order_keys(points, **kw)
    return [labels[i] for i in sorted(range(len(points)), key=lambda i: keys[i])]


def test_reading_order_with_jitter():
    pts, labels = _grid(4, 5, jitter=2.0)
    order = _ordered_labels(pts, labels, start_corner="TL")
    assert order == [(r, c) for r in range(4) for c in range(5)]


def test_serpentine_bottom_right():
    pts, labels = _grid(3, 3, jitter=1.0)
    order = _ordered_labels(pts, labels, start_corner="BR", serpentine=True)
    assert order == [(2, 2), (2, 1), (2, 0), (1, 0), (1, 1), (1, 2), (0, 2), (0, 1), (0, 0)]


def test_columns_top_left():
    pts, labels = _grid(3, 3, jitter=1.0)
    order = _ordered_labels(pts, labels, axis="columns", start_corner="TL")
    assert order == [(r, c) for c in range(3) for r in range(3)]


def test_rotated_grid():
    pts, labels = _grid(4, 6, jitter=1.0, rotation=30.0)
    order = _ordered_labels(pts, labels, start_corner="TL", rotation=30.0)
    assert order == [(r, c) for r in range(4) for c in range(6)]


def test_many_points_per_row_do_not_split_rows():
    # 100 points per row with small jitter: the gap-based banding must keep rows whole
    pts, labels = _grid(3, 100, spacing=10.0, jitter=1.5, seed=7)
    keys, bands = sequencing.reading_order_keys(pts, start_corner="TL")
    assert len(set(bands)) == 3


def test_explicit_tolerance():
    pts = [(0, 0), (10, 0.4), (20, -0.3), (0, -10), (10, -10.2)]
    keys, bands = sequencing.reading_order_keys(pts, tolerance=1.0)
    assert bands == [0, 0, 0, 1, 1]
    assert keys == [0, 1, 2, 3, 4]


# ---------------------------------------------------------------- NN chain
def test_nn_chain_on_line_is_sequential():
    rnd = random.Random(3)
    xs = list(range(50))
    rnd.shuffle(xs)
    pts = [(float(x), 0.0) for x in xs]
    keys, length = sequencing.nn_chain_keys(pts, start="TL", two_opt=False)
    ordered = [pts[i][0] for i in sorted(range(len(pts)), key=lambda i: keys[i])]
    assert ordered == sorted(ordered)
    assert length == pytest.approx(49.0)


def test_two_opt_never_longer():
    rnd = random.Random(11)
    pts = [(rnd.uniform(0, 100), rnd.uniform(0, 100)) for _ in range(300)]
    _, greedy = sequencing.nn_chain_keys(pts, two_opt=False)
    _, improved = sequencing.nn_chain_keys(pts, two_opt=True, time_budget=5.0)
    assert improved <= greedy + 1e-9


def test_nn_chain_visits_all_with_nones():
    pts = [(0, 0), None, (5, 5), (1, 1), None]
    keys, _ = sequencing.nn_chain_keys(pts)
    assert keys[1] is None and keys[4] is None
    assert sorted(k for k in keys if k is not None) == [0, 1, 2]


def test_nn_chain_large_random_is_permutation():
    rnd = random.Random(5)
    pts = [(rnd.uniform(0, 1000), rnd.uniform(0, 1000)) for _ in range(5000)]
    keys, _ = sequencing.nn_chain_keys(pts, two_opt=False)
    assert sorted(keys) == list(range(5000))


# ---------------------------------------------------------------- angle / corner
def test_angle_clockwise_from_north():
    pts = [(0, 1), (1, 0), (0, -1), (-1, 0)]   # N, E, S, W around origin
    keys = sequencing.angle_keys(pts, center=(0, 0))
    assert keys == pytest.approx([0, 90, 180, 270])
    ccw = sequencing.angle_keys(pts, center=(0, 0), clockwise=False)
    assert ccw == pytest.approx([0, 270, 180, 90])


def test_azimuth_projection():
    assert sequencing.project_on_azimuth(5, 0, 90) == pytest.approx(5)
    assert sequencing.project_on_azimuth(0, 5, 0) == pytest.approx(5)


def test_corner_distance():
    keys = sequencing.corner_distance_keys([(0, 10), (10, 0)], "TL")
    assert keys[0] == pytest.approx(0) and keys[1] > 0


# ---------------------------------------------------------------- engine
def _level(criterion="attribute", **kw):
    lv = S.new_level(criterion)
    lv.update(kw)
    return lv


def _run(records, levels, partition=None):
    return SortEngine(levels, partition).run(records)


def test_multilevel_mixed_directions_and_nulls():
    recs = [Record(1, ["b", 2]), Record(2, ["a", 5]), Record(3, ["b", None]),
            Record(4, ["a", 1]), Record(5, [None, 3]), Record(6, ["b", 9])]
    levels = [_level(), _level(descending=True)]
    parts = _run(recs, levels)
    assert [r.fid for r in parts[0].records] == [2, 4, 6, 1, 3, 5]


def test_nulls_first_with_descending():
    recs = [Record(1, [3]), Record(2, [None]), Record(3, [7])]
    parts = _run(recs, [_level(descending=True, nulls_first=True)])
    assert [r.fid for r in parts[0].records] == [2, 3, 1]
    parts = _run(recs, [_level(descending=True, nulls_first=False)])
    assert [r.fid for r in parts[0].records] == [3, 1, 2]


def test_fid_tie_break_is_deterministic():
    recs = [Record(9, [1]), Record(3, [1]), Record(5, [0])]
    parts = _run(recs, [_level()])
    assert [r.fid for r in parts[0].records] == [5, 3, 9]
    assert parts[0].ties == [False, False, True]


def test_category_order():
    lv = _level("category")
    lv["params"]["values"] = ["High", "Medium", "Low"]
    recs = [Record(1, ["Low"]), Record(2, ["Other"]), Record(3, ["High"]), Record(4, ["Medium"])]
    parts = _run(recs, [lv])
    assert [r.fid for r in parts[0].records] == [3, 4, 1, 2]
    lv["params"]["unlisted"] = "first"
    parts = _run(recs, [lv])
    assert [r.fid for r in parts[0].records] == [2, 3, 4, 1]


def test_partitions_with_set_based_level():
    # two blocks, each a 2x2 grid far apart; reading order per block
    pts = {1: (0, 10), 2: (10, 10), 3: (0, 0), 4: (10, 0),
           5: (1000, 10), 6: (1010, 10), 7: (1000, 0), 8: (1010, 0)}
    recs = []
    for fid in [4, 3, 2, 1, 8, 7, 6, 5]:
        group = ("B",) if fid >= 5 else ("A",)
        recs.append(Record(fid, [None], points=[pts[fid]], group=group))
    lv = _level("reading_order")
    parts = _run(recs, [lv], {"order": "key_desc"})
    assert [p.key for p in parts] == [("B",), ("A",)]
    assert [r.fid for r in parts[0].records] == [5, 6, 7, 8]
    assert [r.fid for r in parts[1].records] == [1, 2, 3, 4]


def test_partition_by_size():
    recs = [Record(i, [i], group=("x",) if i < 2 else ("y",)) for i in range(6)]
    parts = _run(recs, [_level()], {"order": "size_desc"})
    assert parts[0].key == ("y",)


# ---------------------------------------------------------------- numbering
def _numbers(values, mode, start=1, step=1):
    recs = [Record(i, [v]) for i, v in enumerate(values)]
    parts = _run(recs, [_level()])
    return [n for _, n, _, _ in numbering.assign_numbers(parts, mode, start, step)]


def test_rank_modes():
    vals = [10, 20, 20, 30]
    assert _numbers(vals, "row") == [1, 2, 3, 4]
    assert _numbers(vals, "competition") == [1, 2, 2, 4]
    assert _numbers(vals, "dense") == [1, 2, 2, 3]
    assert _numbers(vals, "row", start=100, step=10) == [100, 110, 120, 130]


def test_restart_per_group():
    recs = [Record(i, [i], group=("a",) if i < 2 else ("b",)) for i in range(4)]
    parts = _run(recs, [_level()])
    nums = [n for _, n, _, _ in numbering.assign_numbers(parts, restart_per_group=True)]
    assert nums == [1, 2, 1, 2]
    nums = [n for _, n, _, _ in numbering.assign_numbers(parts, restart_per_group=False)]
    assert nums == [1, 2, 3, 4]


def test_template():
    out = numbering.format_template("BLK{@block}-P{n:03d} {{x}}", n=7, seq=7,
                                    attrs={"block": "12"})
    assert out == "BLK12-P007 {x}"
    assert numbering.format_template("{group}/{seq}", 1, 3, group="A_1") == "A_1/3"
    assert numbering.validate_template("{n:03d}-{@a}", ["a"]) == []
    assert numbering.validate_template("{x}")
    assert numbering.validate_template("{@zz}", ["a"])
    assert numbering.validate_template("P{n")
    assert numbering.template_fields("{@a}{n}{@b c}") == ["a", "b c"]


# ---------------------------------------------------------------- spec
def test_spec_normalize_and_errors():
    spec = S.normalize({"levels": [{"criterion": "attribute", "params": {"field": "name"}}]})
    assert spec["numbering"]["field"] == "sort_order"
    assert spec["levels"][0]["text_mode"] == "natural"
    with pytest.raises(S.SpecError):
        S.normalize({"levels": []})
    with pytest.raises(S.SpecError):
        S.normalize({"levels": [{"criterion": "nope"}]})
    with pytest.raises(S.SpecError):
        S.normalize({"levels": [{"criterion": "attribute"}]})  # missing field
    with pytest.raises(S.SpecError):
        S.normalize('{"levels": [')
    s2 = S.normalize(S.to_json(spec))
    assert s2 == spec


def test_spec_point_param_from_string():
    spec = S.normalize({"levels": [{"criterion": "distance_point",
                                    "params": {"point": "10.5, 20"}}]})
    assert spec["levels"][0]["params"]["point"] == [10.5, 20.0]
