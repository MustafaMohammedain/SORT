# -*- coding: utf-8 -*-
"""Save SORT Desktop results: a sorted copy, an order table (CSV) and a
sequence path layer."""

import os
import warnings

import pandas as pd

FORMATS = {
    ".gpkg": ("GPKG", "GeoPackage"),
    ".shp": ("ESRI Shapefile", "Shapefile"),
    ".geojson": ("GeoJSON", "GeoJSON"),
    ".json": ("GeoJSON", "GeoJSON"),
    ".fgb": ("FlatGeobuf", "FlatGeobuf"),
    ".csv": ("CSV", "CSV table"),
}
SAVE_FILTER = ("GeoPackage (*.gpkg);;Shapefile (*.shp);;GeoJSON (*.geojson);;"
               "FlatGeobuf (*.fgb);;CSV table (*.csv)")


class WriteError(Exception):
    pass


def output_field_plan(spec, outcome):
    """List of (name, kind, getter) for the fields SORT writes."""
    num = spec["numbering"]
    plan = []
    if num.get("template"):
        plan.append((num["field"], "string", lambda it: str(it.label)))
    else:
        plan.append((num["field"], "long", lambda it: it.n))
    if num.get("write_group_field"):
        plan.append((num["group_field"], "string", lambda it: it.group_label))
    if num.get("write_value_field"):
        kind = _value_kind(outcome)
        if kind == "string":
            plan.append((num["value_field"], kind,
                         lambda it: None if it.value is None else str(it.value)))
        else:
            plan.append((num["value_field"], kind, lambda it: it.value))
    names = [p[0] for p in plan]
    if len(set(names)) != len(names):
        raise WriteError("Output field names must be different: %s" % ", ".join(names))
    return plan


def _value_kind(outcome):
    for it in outcome.items:
        v = it.value
        if v is None:
            continue
        if isinstance(v, (bool, int)):
            return "long"
        if isinstance(v, float):
            return "double"
        return "string"
    return "double"


def _series(values, kind):
    if kind == "long":
        return pd.array(values, dtype="Int64")
    if kind == "double":
        return pd.array([None if v is None else float(v) for v in values], dtype="Float64")
    return pd.array(values, dtype="object")


def result_table(source, spec, outcome, sorted_rows=True, keep_fid_field="orig_fid"):
    """(attributes DataFrame, geometries list) with SORT's fields added."""
    plan = output_field_plan(spec, outcome)
    items = outcome.items if sorted_rows else sorted(outcome.items, key=lambda it: it.read_index)
    order = [it.read_index for it in items]
    names = {n for n, _, _ in plan}
    if keep_fid_field:
        names.add(keep_fid_field)
    base = source.attributes.iloc[order]
    keep_cols = [c for c in base.columns if c not in names]
    df = base[keep_cols].reset_index(drop=True)
    if keep_fid_field:
        df[keep_fid_field] = _series([it.fid for it in items], "long")
    for name, kind, get in plan:
        df[name] = _series([get(it) for it in items], kind)
    geoms = [source.geometries[i] for i in order]
    return df, geoms


def check_field_names(path, df):
    ext = os.path.splitext(path)[1].lower()
    if ext == ".shp":
        long_names = [c for c in df.columns if len(c.encode("utf-8")) > 10]
        if long_names:
            raise WriteError("Shapefile field names are limited to 10 characters: %s. "
                             "Shorten them or save as GeoPackage." % ", ".join(long_names))


def save_result(source, spec, outcome, path, layer_name=None, sorted_rows=True,
                keep_fid_field="orig_fid", point_columns=True):
    """Write the sorted copy. CSV gets x/y of the representative point instead
    of geometry. Returns the path written."""
    import geopandas as gpd

    ext = os.path.splitext(path)[1].lower()
    if ext not in FORMATS:
        raise WriteError("Unsupported format '%s'. Use %s." % (ext, ", ".join(sorted(FORMATS))))
    df, geoms = result_table(source, spec, outcome, sorted_rows, keep_fid_field)
    check_field_names(path, df)
    _guard_overwrite_source(source, path, layer_name)
    driver = FORMATS[ext][0]
    if ext == ".csv":
        if point_columns:
            pts = {it.read_index: it.point for it in outcome.items}
            items = outcome.items if sorted_rows else sorted(outcome.items, key=lambda it: it.read_index)
            df["point_x"] = [None if pts[it.read_index] is None else pts[it.read_index][0] for it in items]
            df["point_y"] = [None if pts[it.read_index] is None else pts[it.read_index][1] for it in items]
        try:
            df.to_csv(path, index=False, encoding="utf-8-sig")
        except OSError as e:
            raise WriteError("Could not save %s: %s" % (path, e))
        return path
    if not source.has_geometry:
        raise WriteError("The layer has no geometry; save as CSV instead.")
    gdf = gpd.GeoDataFrame(df, geometry=gpd.GeoSeries(geoms, crs=source.crs), crs=source.crs)
    kwargs = {"driver": driver, "engine": "pyogrio"}
    if ext == ".gpkg":
        kwargs["layer"] = layer_name or os.path.splitext(os.path.basename(path))[0]
    elif ext == ".fgb":
        kwargs["layer_options"] = {"SPATIAL_INDEX": "NO"}  # an index would reorder the rows
    if ext != ".gpkg" and os.path.exists(path):
        _remove_dataset(path)
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            gdf.to_file(path, **kwargs)
    except Exception as e:  # noqa: BLE001
        raise WriteError("Could not save %s: %s" % (path, e))
    return path


def _guard_overwrite_source(source, path, layer_name):
    if not source.path:
        return
    same = os.path.abspath(path).lower() == os.path.abspath(source.path).lower()
    if not same:
        return
    ext = os.path.splitext(path)[1].lower()
    if ext == ".gpkg":
        target = layer_name or os.path.splitext(os.path.basename(path))[0]
        if target == (source.layer or source.name):
            raise WriteError("This would overwrite the input layer. Choose another layer "
                             "name or another file.")
        return
    raise WriteError("This would overwrite the input file. Choose another file.")


def _remove_dataset(path):
    base, ext = os.path.splitext(path)
    exts = [ext]
    if ext.lower() == ".shp":
        exts = [".shp", ".shx", ".dbf", ".prj", ".cpg", ".qix", ".sbn", ".sbx"]
    for e in exts:
        p = base + e
        if os.path.exists(p):
            os.remove(p)


def sequence_path(outcome, per_group=True):
    """[(group label, n_points, LineString)] joining representative points in order."""
    import shapely
    runs = []
    if per_group:
        key = object()
        for it in outcome.items:
            if it.group != key:
                runs.append((it.group_label, []))
                key = it.group
            if it.point is not None:
                runs[-1][1].append(it.point)
    else:
        runs.append(("", [it.point for it in outcome.items if it.point is not None]))
    out = []
    for label, pts in runs:
        if len(pts) >= 2:
            out.append((label, len(pts), shapely.LineString(pts)))
    return out


def save_sequence_path(outcome, crs, path, layer_name=None, per_group=True):
    """Write the sequence path. For a GeoPackage it is one more layer in the
    same file; otherwise a file next to it."""
    import geopandas as gpd

    runs = sequence_path(outcome, per_group)
    if not runs:
        raise WriteError("Not enough points for a sequence path.")
    ext = os.path.splitext(path)[1].lower()
    gdf = gpd.GeoDataFrame({"group": [r[0] for r in runs],
                            "n_points": [r[1] for r in runs],
                            "length": [r[2].length for r in runs]},
                           geometry=[r[2] for r in runs], crs=crs)
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            if ext == ".gpkg":
                gdf.to_file(path, layer=layer_name or "sequence_path", driver="GPKG",
                            engine="pyogrio")
                return "%s|layername=%s" % (path, layer_name or "sequence_path")
            out = os.path.splitext(path)[0] + "_path" + (ext if ext in (".shp", ".geojson", ".fgb", ".json") else ".gpkg")
            if os.path.exists(out):
                _remove_dataset(out)
            gdf.to_file(out, driver=FORMATS.get(os.path.splitext(out)[1].lower(), ("GPKG",))[0],
                        engine="pyogrio")
            return out
    except Exception as e:  # noqa: BLE001
        raise WriteError("Could not save the sequence path: %s" % e)
