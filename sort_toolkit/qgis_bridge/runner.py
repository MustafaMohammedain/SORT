# -*- coding: utf-8 -*-
"""Run a SORT specification on a layer or Processing source.

read features -> keys (KeyBuilder) -> order (SortEngine) -> numbers -> items
"""

import time

from ..core import numbering
from ..core import spec as S
from ..core.engine import CancelledError, SortEngine
from .keys import FeatureInput, KeyBuilder, SortSetupError  # noqa: F401 (re-export)


class OrderedItem:
    __slots__ = ("fid", "n", "seq", "label", "group", "group_label", "value", "point", "position")

    def __init__(self, fid, n, seq, label, group, group_label, value, point, position):
        self.fid = fid
        self.n = n                  # number in the chosen mode (row/rank/dense)
        self.seq = seq              # plain running number
        self.label = label          # template result, or n
        self.group = group
        self.group_label = group_label
        self.value = value          # level-1 key value (for the optional value field)
        self.point = point          # (x, y) representative point in layer CRS, or None
        self.position = position    # 0-based position in the final order


class SortOutcome:
    def __init__(self):
        self.items = []
        self.partitions = []
        self.warnings = []
        self.stats = {}

    @property
    def fids_in_order(self):
        return [it.fid for it in self.items]

    def summary(self):
        s = self.stats
        parts = ["%d features sorted" % s.get("features", 0)]
        if s.get("groups", 1) > 1:
            parts.append("%d groups" % s["groups"])
        if s.get("ties"):
            parts.append("%d ties" % s["ties"])
        if s.get("null_keys"):
            parts.append("%d features with a NULL first key" % s["null_keys"])
        if "path_length" in s:
            parts.append("path length %.2f" % s["path_length"])
        parts.append("%.2f s" % s.get("seconds", 0.0))
        return ", ".join(parts)


def run_sort(finput, spec, feedback=None, preview_point_mode="centroid"):
    """Execute spec on finput (FeatureInput). Returns SortOutcome.

    preview_point_mode: representative point stored per item (for the canvas
    preview and the sequence path); None skips geometry when no key needs it.
    """
    t0 = time.monotonic()
    spec = S.normalize(spec)
    builder = KeyBuilder(finput, spec, preview_point_mode=preview_point_mode, feedback=feedback)

    def cancelled():
        return feedback is not None and feedback.isCanceled()

    def progress(pct):
        if feedback is not None:
            feedback.setProgress(pct)

    total = max(1, finput.feature_count())
    records = []
    for i, f in enumerate(finput.get_features(builder.request())):
        if i % 500 == 0:
            if cancelled():
                raise CancelledError()
            progress(min(49.0, 50.0 * i / total))
        records.append(builder.build(f, i))

    engine = SortEngine(spec["levels"], spec["partition"],
                        progress=lambda pct: progress(50.0 + pct * 0.45),
                        is_cancelled=cancelled)
    partitions = engine.run(records)

    num = spec["numbering"]
    numbered = numbering.assign_numbers(partitions, num["mode"], num["start"], num["step"],
                                        num["restart_per_group"])
    template = num.get("template", "")
    outcome = SortOutcome()
    ties = 0
    null_keys = 0
    for pos, (rec, n, seq, part) in enumerate(numbered):
        glabel = numbering.group_label(part.key)
        label = numbering.format_template(template, n, seq, glabel,
                                          (rec.extra or {}).get("attrs")) if template else n
        value = rec.values[0] if rec.values else None
        if value is None:
            null_keys += 1
        outcome.items.append(OrderedItem(rec.fid, n, seq, label, part.key, glabel, value,
                                         (rec.extra or {}).get("point"), pos))
    for part in partitions:
        ties += sum(1 for t in part.ties if t)
    outcome.partitions = partitions
    outcome.warnings = builder.warnings
    outcome.stats = {
        "features": len(records),
        "groups": len(partitions),
        "ties": ties,
        "null_keys": null_keys,
        "seconds": time.monotonic() - t0,
    }
    lengths = [p.info["path_length"] for p in partitions if "path_length" in p.info]
    if lengths:
        outcome.stats["path_length"] = sum(lengths)
    progress(100.0)
    return outcome
