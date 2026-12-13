# -*- coding: utf-8 -*-
"""SORT specification: a JSON-serialisable description of one sort run.

Used by the dock, presets and the Processing algorithms, so a sort set up in
the GUI can be copied into a model or a script unchanged.

{
  "version": 1,
  "levels": [ {"criterion": "...", "params": {...}, "descending": false,
               "nulls_first": false, "text_mode": "natural", "locale": ""} ],
  "partition": {"fields": [], "expression": "", "order": "key_asc"},
  "numbering": {"field": "sort_order", "mode": "row", "start": 1, "step": 1,
                "restart_per_group": true, "template": "",
                "write_group_field": false, "group_field": "sort_group",
                "write_value_field": false, "value_field": "sort_value"},
  "selected_only": false
}
"""

import copy
import json

from . import criteria as C
from .collation import TEXT_MODES

SPEC_VERSION = 1


def new_level(criterion_key="attribute", descending=False, nulls_first=False, **params):
    """A level dict. `descending` and `nulls_first` are level options, not criterion params."""
    p = C.default_params(criterion_key)
    p.update(params)
    return {"criterion": criterion_key, "params": p, "descending": bool(descending),
            "nulls_first": bool(nulls_first), "text_mode": "natural", "locale": ""}


def new_spec():
    return {
        "version": SPEC_VERSION,
        "levels": [],
        "partition": {"fields": [], "expression": "", "order": "key_asc"},
        "numbering": {
            "field": "sort_order", "mode": "row", "start": 1, "step": 1,
            "restart_per_group": True, "template": "",
            "write_group_field": False, "group_field": "sort_group",
            "write_value_field": False, "value_field": "sort_value",
        },
        "selected_only": False,
    }


class SpecError(ValueError):
    pass


def normalize(spec, strict=True):
    """Return a complete, validated copy of spec (missing keys filled in).

    strict=False skips the "required value" checks (used when loading a
    preset into the GUI, where the user fills in fields afterwards).
    Raises SpecError with a readable message on invalid input.
    """
    if isinstance(spec, str):
        try:
            spec = json.loads(spec)
        except ValueError as e:
            raise SpecError("Specification is not valid JSON: %s" % e)
    if not isinstance(spec, dict):
        raise SpecError("Specification must be a JSON object")
    out = new_spec()
    out["selected_only"] = bool(spec.get("selected_only", False))

    levels = spec.get("levels", [])
    if not isinstance(levels, list) or not levels:
        raise SpecError("At least one sort level is required")
    out["levels"] = []
    for n, lv in enumerate(levels, 1):
        if not isinstance(lv, dict) or "criterion" not in lv:
            raise SpecError("Level %d: 'criterion' is missing" % n)
        key = lv["criterion"]
        if key not in C.CRITERIA:
            raise SpecError("Level %d: unknown criterion '%s'" % (n, key))
        level = new_level(key)
        params = lv.get("params", {}) or {}
        if not isinstance(params, dict):
            raise SpecError("Level %d: 'params' must be an object" % n)
        for pdef in C.criterion(key)["params"]:
            name = pdef["name"]
            if name in params:
                level["params"][name] = _coerce_param(pdef, params[name], n)
        level["descending"] = bool(lv.get("descending", False))
        level["nulls_first"] = bool(lv.get("nulls_first", False))
        mode = lv.get("text_mode", "natural")
        if mode not in TEXT_MODES:
            raise SpecError("Level %d: text_mode must be one of %s" % (n, ", ".join(TEXT_MODES)))
        level["text_mode"] = mode
        level["locale"] = str(lv.get("locale", "") or "")
        if strict:
            _check_required(level, n)
        out["levels"].append(level)

    part = spec.get("partition", {}) or {}
    fields = part.get("fields", []) or []
    if isinstance(fields, str):
        fields = [f for f in fields.split(",") if f.strip()]
    out["partition"]["fields"] = [str(f).strip() for f in fields if str(f).strip()]
    out["partition"]["expression"] = str(part.get("expression", "") or "")
    order = part.get("order", "key_asc")
    if order not in [o[0] for o in C.PARTITION_ORDERS]:
        raise SpecError("partition.order must be one of %s"
                        % ", ".join(o[0] for o in C.PARTITION_ORDERS))
    out["partition"]["order"] = order

    num = spec.get("numbering", {}) or {}
    dst = out["numbering"]
    for key in ("field", "group_field", "value_field", "template"):
        if key in num:
            dst[key] = str(num[key] or "")
    for key in ("restart_per_group", "write_group_field", "write_value_field"):
        if key in num:
            dst[key] = bool(num[key])
    for key in ("start", "step"):
        if key in num:
            try:
                dst[key] = int(num[key])
            except (TypeError, ValueError):
                raise SpecError("numbering.%s must be an integer" % key)
    mode = num.get("mode", "row")
    if mode not in [m[0] for m in C.RANK_MODES]:
        raise SpecError("numbering.mode must be one of %s" % ", ".join(m[0] for m in C.RANK_MODES))
    dst["mode"] = mode
    if strict and not dst["field"].strip():
        raise SpecError("numbering.field (output field name) is empty")
    return out


def _coerce_param(pdef, value, n):
    t = pdef["type"]
    name = pdef["name"]
    try:
        if t == "int":
            v = int(value)
        elif t == "float":
            v = float(value)
        elif t == "bool":
            v = bool(value)
        elif t == "enum":
            v = str(value)
            if v not in C.option_values(pdef):
                raise SpecError("Level %d: '%s' must be one of %s"
                                % (n, name, ", ".join(C.option_values(pdef))))
        elif t == "text_list":
            if isinstance(value, str):
                v = [s for s in (x.strip() for x in value.splitlines()) if s]
            else:
                v = [str(x) for x in (value or [])]
        elif t == "point":
            if value in (None, "", []):
                v = None
            elif isinstance(value, str):
                xy = [float(s) for s in value.replace(";", ",").split(",")[:2]]
                v = [xy[0], xy[1]]
            else:
                v = [float(value[0]), float(value[1])]
        else:  # field, expression, crs, layers
            v = "" if value is None else str(value)
    except SpecError:
        raise
    except (TypeError, ValueError, IndexError):
        raise SpecError("Level %d: invalid value for '%s': %r" % (n, name, value))
    if t in ("int", "float"):
        lo, hi = pdef.get("minimum"), pdef.get("maximum")
        if lo is not None and v < lo or hi is not None and v > hi:
            raise SpecError("Level %d: '%s' must be between %s and %s" % (n, name, lo, hi))
    return v


def _check_required(level, n):
    key = level["criterion"]
    p = level["params"]
    if key in ("attribute", "text_length") and not p["field"]:
        raise SpecError("Level %d: choose a field" % n)
    if key in ("expression", "category") and not p["expression"]:
        raise SpecError("Level %d: enter an expression" % n)
    if key in ("distance_layer", "chainage", "offset", "raster") and not p["layer"]:
        raise SpecError("Level %d: choose a reference layer" % n)
    if key == "distance_point" and p["point"] is None:
        raise SpecError("Level %d: set the reference point" % n)
    if key == "nn_chain" and p["start"] == "point" and p["start_point"] is None:
        raise SpecError("Level %d: set the start point" % n)


def needs_geometry(spec):
    return any(C.criterion(lv["criterion"])["needs_geometry"] for lv in spec["levels"])


def to_json(spec, indent=2):
    return json.dumps(spec, indent=indent, ensure_ascii=False)


def clone(spec):
    return copy.deepcopy(spec)


def describe_level(level, tr=lambda s: s):
    """Short human-readable summary of a level, e.g. 'Field value: name ↓'."""
    cdef = C.criterion(level["criterion"])
    p = level["params"]
    detail = ""
    key = level["criterion"]
    if key in ("attribute", "text_length"):
        detail = p.get("field", "")
    elif key in ("expression", "category"):
        detail = p.get("expression", "")
    elif key == "coordinate":
        detail = "%s · %s" % (p["axis"].upper(), tr(dict(C.POINT_MODES)[p["point_mode"]]))
    elif key == "measure":
        detail = tr(dict(C.MEASURES)[p["measure"]])
    elif key == "reading_order":
        detail = "%s · %s%s" % (tr(dict(C.CORNER_OPTIONS)[p["start_corner"]]),
                                tr("Rows") if p["axis"] == "rows" else tr("Columns"),
                                " · " + tr("serpentine") if p["serpentine"] else "")
    elif key == "azimuth_projection":
        detail = "%g°" % p["azimuth"]
    elif key == "corner_distance":
        detail = tr(dict(C.CORNER_OPTIONS)[p["corner"]])
    elif key in ("distance_layer", "chainage", "offset", "raster"):
        detail = p.get("layer", "")
    arrow = "↓" if level["descending"] else "↑"
    text = tr(cdef["label"])
    if detail:
        text += ": " + detail
    return "%s %s" % (text, arrow)
