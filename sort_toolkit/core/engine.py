# -*- coding: utf-8 -*-
"""Multi-level, partition-aware sort engine (pure Python).

Input: a list of Record objects whose ``values`` hold one raw value per level
(set-based levels hold None and get their value from ``points``).
Output: ordered partitions with tie information, ready for numbering.

Ordering rules
* levels are applied with a multi-pass *stable* sort, least significant
  level first; Python keeps equal items in place even with reverse=True,
  so each level can have its own direction and text rules;
* NULLs go first or last per level, whatever the direction;
* the final tie-breaker is the feature id (ascending), so runs are
  deterministic;
* set-based keys (curves, reading order, NN path, ...) are computed per
  partition from that partition's own points.
"""

import time

from . import criteria as C
from . import curves
from . import sequencing
from .collation import is_null, make_text_key, value_key


class Record:
    __slots__ = ("fid", "values", "points", "group", "read_index", "extra")

    def __init__(self, fid, values, points=None, group=None, read_index=0, extra=None):
        self.fid = fid
        self.values = values
        self.points = points if points is not None else [None] * len(values)
        self.group = group
        self.read_index = read_index
        self.extra = extra


class Partition:
    __slots__ = ("key", "records", "ties", "info")

    def __init__(self, key, records):
        self.key = key
        self.records = records
        self.ties = []      # ties[i] True when records[i] ties with records[i-1]
        self.info = {}      # e.g. path length of an NN chain


class CancelledError(Exception):
    pass


def compute_set_based(criterion_key, points, params):
    """Return (keys, info) for a set-based criterion over one partition."""
    info = {}
    if criterion_key == "hilbert":
        keys = curves.hilbert_keys(points, params.get("order", 16))
    elif criterion_key == "morton":
        keys = curves.morton_keys(points, params.get("order", 16))
    elif criterion_key == "reading_order":
        keys, bands = sequencing.reading_order_keys(
            points, axis=params.get("axis", "rows"),
            start_corner=params.get("start_corner", "TL"),
            rotation=params.get("rotation", 0.0),
            serpentine=params.get("serpentine", False),
            tolerance=params.get("tolerance") or None)
        info["bands"] = (max(b for b in bands if b is not None) + 1) if any(
            b is not None for b in bands) else 0
    elif criterion_key == "nn_chain":
        sp = params.get("start_point")
        keys, length = sequencing.nn_chain_keys(
            points, start=params.get("start", "TL"),
            start_point=tuple(sp) if sp else None,
            two_opt=params.get("two_opt", True),
            time_budget=params.get("time_budget", 3.0))
        info["path_length"] = length
    elif criterion_key == "angle":
        c = params.get("center")
        keys = sequencing.angle_keys(
            points, center=tuple(c) if c else None,
            start_azimuth=params.get("start_azimuth", 0.0),
            clockwise=params.get("direction", "clockwise") == "clockwise")
    elif criterion_key == "corner_distance":
        keys = sequencing.corner_distance_keys(points, params.get("corner", "TL"))
    else:
        raise ValueError("Not a set-based criterion: %s" % criterion_key)
    return keys, info


def _null_flag(nulls_first, descending):
    """Flag for NULLs so they land first/last whatever the direction."""
    return 0 if nulls_first != descending else 1


class SortEngine:
    def __init__(self, levels, partition=None, progress=None, is_cancelled=None):
        """levels: list of normalised level dicts (see spec.py)."""
        self.levels = levels
        self.partition = partition or {"order": "key_asc"}
        self.progress = progress or (lambda pct: None)
        self.is_cancelled = is_cancelled or (lambda: False)
        self.text_keys = [make_text_key(lv.get("text_mode", "natural"), lv.get("locale") or None)
                          for lv in levels]
        self.set_based = [C.criterion(lv["criterion"])["set_based"] for lv in levels]
        self.category_maps = [self._category_map(lv) for lv in levels]
        self.timings = {}

    @staticmethod
    def _category_map(level):
        if level["criterion"] != "category":
            return None
        return {v: i for i, v in enumerate(level["params"].get("values", []))}

    # -- keys -----------------------------------------------------------------
    def _level_key(self, k, value):
        lv = self.levels[k]
        desc = lv["descending"]
        if is_null(value):
            return (_null_flag(lv["nulls_first"], desc), ())
        not_null = 1 - _null_flag(lv["nulls_first"], desc)
        cmap = self.category_maps[k]
        if cmap is not None:
            text = value if isinstance(value, str) else str(value)
            pos = cmap.get(text)
            if pos is None:
                pos = -1 if lv["params"].get("unlisted", "last") == "first" else len(cmap)
            return (not_null, (pos, value_key(value, self.text_keys[k])))
        return (not_null, value_key(value, self.text_keys[k]))

    def _check(self):
        if self.is_cancelled():
            raise CancelledError()

    # -- main -----------------------------------------------------------------
    def run(self, records):
        t0 = time.monotonic()
        partitions = self._partition(records)
        total = max(1, len(records))
        done = 0
        for part in partitions:
            self._check()
            self._sort_partition(part)
            done += len(part.records)
            self.progress(100.0 * done / total)
        self.timings["sort_s"] = time.monotonic() - t0
        return partitions

    def _partition(self, records):
        groups = {}
        order_seen = []
        for r in records:
            g = r.group
            if g not in groups:
                groups[g] = []
                order_seen.append(g)
            groups[g].append(r)
        mode = self.partition.get("order", "key_asc")
        if mode == "first_seen" or (len(order_seen) == 1):
            keys = order_seen
        elif mode in ("size_desc", "size_asc"):
            keys = sorted(order_seen, key=lambda g: len(groups[g]), reverse=(mode == "size_desc"))
        else:
            tk = make_text_key("natural")

            def gkey(g):
                if g is None:
                    return (1, ())
                parts = tuple((1, ()) if is_null(v) else (0, value_key(v, tk)) for v in g)
                return (0, parts)
            keys = sorted(order_seen, key=gkey, reverse=(mode == "key_desc"))
        return [Partition(g, groups[g]) for g in keys]

    def _sort_partition(self, part):
        recs = part.records
        # set-based keys from this partition's own points
        for k, lv in enumerate(self.levels):
            if not self.set_based[k]:
                continue
            self._check()
            pts = [r.points[k] for r in recs]
            keys, info = compute_set_based(lv["criterion"], pts, lv["params"])
            for r, key in zip(recs, keys):
                r.values[k] = key
            if info:
                part.info.update(info)

        level_keys = [[self._level_key(k, r.values[k]) for r in recs]
                      for k in range(len(self.levels))]
        order = sorted(range(len(recs)), key=lambda i: (_fid_key(recs[i].fid), recs[i].read_index))
        for k in range(len(self.levels) - 1, -1, -1):
            self._check()
            keys_k = level_keys[k]
            order.sort(key=lambda i: keys_k[i], reverse=self.levels[k]["descending"])

        composite = [tuple(level_keys[k][i] for k in range(len(self.levels))) for i in order]
        part.records = [recs[i] for i in order]
        part.ties = [False] + [composite[i] == composite[i - 1] for i in range(1, len(order))]


def _fid_key(fid):
    return (0, fid) if isinstance(fid, (int, float)) else (1, str(fid))
