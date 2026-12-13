# -*- coding: utf-8 -*-
"""Turn features of a VectorSource into SORT records (one key per level).

Desktop counterpart of sort_toolkit/qgis_bridge/keys.py, built on Shapely,
pyproj and rasterio instead of QGIS.
"""

import hashlib
import math

import numpy as np
import shapely
from shapely import ops as shapely_ops

from sort_toolkit.core import criteria as C
from sort_toolkit.core import numbering
from sort_toolkit.core.engine import Record
from sort_toolkit.core.sequencing import azimuth_deg, project_on_azimuth

from .data import DataError, RasterSource, geometry_kind, py_value, read_reference
from .expressions import Expression, ExpressionError


class SortSetupError(Exception):
    """Problem with the spec or its inputs, found before reading features."""


# ----------------------------------------------------------------------------
# geometry helpers
# ----------------------------------------------------------------------------
def _empty(g):
    return g is None or g.is_empty


def _parts(g):
    return list(g.geoms) if hasattr(g, "geoms") else [g]


def _coords(seq, drop_closing):
    arr = shapely.get_coordinates(seq, include_z=True)
    pts = [(float(x), float(y), None if math.isnan(z) else float(z), None) for x, y, z in arr]
    if drop_closing and len(pts) > 1 and pts[0][:2] == pts[-1][:2]:
        pts = pts[:-1]
    return pts


def vertex_list(geom, drop_closing=True):
    """All vertices as (x, y, z, m); closing vertices of rings removed."""
    out = []
    for part in _parts(geom):
        t = part.geom_type
        if t == "Point":
            if not part.is_empty:
                out.extend(_coords(part, False))
        elif t == "Polygon":
            if part.is_empty:
                continue
            out.extend(_coords(part.exterior, drop_closing))
            for ring in part.interiors:
                out.extend(_coords(ring, drop_closing))
        elif t in ("LineString", "LinearRing"):
            out.extend(_coords(part, False))
        elif hasattr(part, "geoms"):
            out.extend(vertex_list(part, drop_closing))
    return out


def _mean(values):
    vals = [v for v in values if v is not None]
    return sum(vals) / len(vals) if vals else None


def _pole(geom):
    best, best_d = None, -1.0
    for part in _parts(geom):
        if part.geom_type != "Polygon" or part.is_empty:
            continue
        minx, miny, maxx, maxy = part.bounds
        tol = max(maxx - minx, maxy - miny) / 1000.0 or 1e-9
        p = shapely_ops.polylabel(part, tolerance=tol)
        d = part.exterior.distance(p)
        for ring in part.interiors:
            d = min(d, ring.distance(p))
        if d > best_d:
            best, best_d = p, d
    return best


def representative_point(geom, mode, vertices=None):
    """(x, y, z, m) or None. z of non-vertex points is the mean of vertex Z."""
    if _empty(geom):
        return None
    kind = geometry_kind(geom)
    if vertices is None:
        vertices = vertex_list(geom)
    if not vertices:
        return None
    zmean = _mean(v[2] for v in vertices)
    if kind == "point" and len(vertices) == 1:
        return vertices[0]
    if mode == "vertex_mean":
        return (sum(v[0] for v in vertices) / len(vertices),
                sum(v[1] for v in vertices) / len(vertices), zmean, None)
    if mode == "first_vertex":
        return vertices[0]
    if mode == "last_vertex":
        raw = vertex_list(geom, drop_closing=False)
        return raw[-1] if raw else None
    if mode == "point_on_surface":
        g = geom.point_on_surface()
    elif mode == "pole":
        g = _pole(geom) if kind == "polygon" else geom.point_on_surface()
    elif mode == "bbox_center":
        minx, miny, maxx, maxy = geom.bounds
        return ((minx + maxx) / 2.0, (miny + maxy) / 2.0, zmean, None)
    elif mode == "midpoint":
        if kind == "line":
            line = geom
            if line.geom_type == "MultiLineString":
                merged = shapely.line_merge(line)
                line = merged if merged.geom_type == "LineString" else line
            g = _interpolate(line, line.length / 2.0)
        else:
            g = geom.centroid
    else:
        g = geom.centroid
    if _empty(g):
        return None
    return (g.x, g.y, zmean, None)


def _interpolate(line, distance):
    if line.geom_type == "LineString":
        return line.interpolate(distance)
    # walk the parts of a multi-line in order (same as QGIS interpolate)
    remaining = distance
    for part in line.geoms:
        if remaining <= part.length or part is line.geoms[-1]:
            return part.interpolate(min(remaining, part.length))
        remaining -= part.length
    return None


class Geodesic:
    """Ellipsoidal measures for a CRS (WGS 84 ellipsoid when unknown)."""

    def __init__(self, crs):
        from pyproj import Geod, Transformer
        self.geod = None
        try:
            self.geod = crs.get_geod()
        except Exception:  # noqa: BLE001
            self.geod = None
        if self.geod is None:
            self.geod = Geod(ellps="WGS84")
        self.tf = None
        if not crs.is_geographic:
            self.tf = Transformer.from_crs(crs, crs.geodetic_crs, always_xy=True)

    def geo(self, geom):
        if self.tf is None:
            return geom
        tf = self.tf

        def f(coords):
            x, y = tf.transform(coords[:, 0], coords[:, 1])
            return np.column_stack([x, y])
        return shapely.transform(geom, f)

    def area(self, geom):
        return abs(self.geod.geometry_area_perimeter(self.geo(geom))[0])

    def perimeter(self, geom):
        return self.geod.geometry_area_perimeter(self.geo(geom))[1]

    def length(self, geom):
        return self.geod.geometry_length(self.geo(geom))

    def line_length(self, p, q):
        if self.tf is not None:
            (lon1, lon2), (lat1, lat2) = self.tf.transform([p[0], q[0]], [p[1], q[1]])
        else:
            lon1, lat1, lon2, lat2 = p[0], p[1], q[0], q[1]
        return self.geod.inv(lon1, lat1, lon2, lat2)[2]


def _geodesic(crs, mode, warnings, where):
    use = mode == "always" or (mode == "auto" and crs is not None and crs.is_geographic)
    if not use:
        return None
    if crs is None:
        warnings.append("%s: layer has no CRS, planar measures used" % where)
        return None
    return Geodesic(crs)


def measure_value(geom, measure, geo=None, vertices=None):
    if _empty(geom):
        return None
    kind = geometry_kind(geom)
    if measure == "area":
        if kind != "polygon":
            return None
        return geo.area(geom) if geo else geom.area
    if measure == "perimeter":
        if kind != "polygon":
            return None
        return geo.perimeter(geom) if geo else geom.length
    if measure == "length":
        if kind != "line":
            return None
        return geo.length(geom) if geo else geom.length
    if measure == "compactness":
        if kind != "polygon":
            return None
        a = geo.area(geom) if geo else geom.area
        p = geo.perimeter(geom) if geo else geom.length
        return 4.0 * math.pi * a / (p * p) if p else None
    if measure == "vertex_count":
        return int(shapely.get_num_coordinates(geom))
    if measure == "part_count":
        return len(_parts(geom))
    if measure in ("ring_count", "hole_count"):
        if kind != "polygon":
            return None
        polys = [p for p in _parts(geom) if p.geom_type == "Polygon"]
        holes = sum(len(p.interiors) for p in polys)
        return holes if measure == "hole_count" else holes + len(polys)
    if measure in ("bbox_width", "bbox_height", "bbox_area", "xmin", "ymin", "xmax", "ymax"):
        minx, miny, maxx, maxy = geom.bounds
        return {"bbox_width": maxx - minx, "bbox_height": maxy - miny,
                "bbox_area": (maxx - minx) * (maxy - miny),
                "xmin": minx, "ymin": miny, "xmax": maxx, "ymax": maxy}[measure]
    if vertices is None:
        vertices = vertex_list(geom, drop_closing=False)
    if measure == "orientation":
        if kind == "line" and len(vertices) >= 2:
            a, b = vertices[0], vertices[-1]
            if (a[0], a[1]) == (b[0], b[1]):
                return None
            return azimuth_deg(b[0] - a[0], b[1] - a[1])
        if kind == "polygon":
            return _long_axis_azimuth(geom)
        return None
    if measure == "sinuosity":
        if kind != "line" or len(vertices) < 2:
            return None
        a, b = vertices[0], vertices[-1]
        straight = math.hypot(b[0] - a[0], b[1] - a[1])
        return geom.length / straight if straight else None
    if measure in ("zmin", "zmax", "zmean"):
        zs = [v[2] for v in vertices if v[2] is not None]
        if not zs:
            return None
        return {"zmin": min(zs), "zmax": max(zs), "zmean": sum(zs) / len(zs)}[measure]
    raise ValueError("Unknown measure: %s" % measure)


def _long_axis_azimuth(geom):
    """Azimuth (0-180°) of the long side of the minimum rotated rectangle."""
    try:
        rect = shapely.oriented_envelope(geom)
    except Exception:  # noqa: BLE001
        return None
    if rect.geom_type != "Polygon":
        return None
    c = list(rect.exterior.coords)
    e1 = (c[1][0] - c[0][0], c[1][1] - c[0][1])
    e2 = (c[2][0] - c[1][0], c[2][1] - c[1][1])
    dx, dy = e1 if math.hypot(*e1) >= math.hypot(*e2) else e2
    if dx == 0 and dy == 0:
        return None
    return azimuth_deg(dx, dy) % 180.0


class _LineRef:
    """Merged reference line: chainage and signed offset."""

    def __init__(self, geoms):
        lines = []
        for g in geoms:
            for p in _parts(g):
                if p.geom_type == "LineString" and not p.is_empty:
                    lines.append(shapely.force_2d(p))
        if not lines:
            raise ValueError("no lines")
        merged = shapely.line_merge(shapely.union_all(lines)) if len(lines) > 1 else lines[0]
        self.line = merged
        segs = []
        for p in _parts(merged):
            xy = np.asarray(p.coords)[:, :2]
            if len(xy) >= 2:
                segs.append(np.hstack([xy[:-1], xy[1:]]))
        self.segs = np.vstack(segs)

    def chainage(self, x, y):
        d = self.line.project(shapely.Point(x, y))
        return None if d is None or d < 0 or math.isnan(d) else float(d)

    def offset(self, x, y, absolute=False):
        s = self.segs
        ax, ay, bx, by = s[:, 0], s[:, 1], s[:, 2], s[:, 3]
        dx, dy = bx - ax, by - ay
        ll = dx * dx + dy * dy
        with np.errstate(invalid="ignore", divide="ignore"):
            t = np.where(ll > 0, ((x - ax) * dx + (y - ay) * dy) / ll, 0.0)
        t = np.clip(t, 0.0, 1.0)
        px, py = ax + t * dx, ay + t * dy
        d2 = (x - px) ** 2 + (y - py) ** 2
        i = int(np.argmin(d2))
        d = math.sqrt(float(d2[i]))
        if absolute:
            return d
        # same convention as QGIS leftOfLine: < 0 means left of the segment
        left = (x - ax[i]) * dy[i] - (y - ay[i]) * dx[i]
        return d * (-1.0 if left < 0 else 1.0)


def _transformer(src, dst):
    from pyproj import Transformer
    return Transformer.from_crs(src, dst, always_xy=True)


def _same_crs(a, b):
    if a is None or b is None:
        return True
    try:
        return a == b or a.equals(b, ignore_axis_order=True)
    except Exception:  # noqa: BLE001
        return False


def _transform_geom(geom, tf):
    def f(coords):
        x, y = tf.transform(coords[:, 0], coords[:, 1])
        return np.column_stack([x, y])
    return shapely.transform(geom, f)


# ----------------------------------------------------------------------------
# key builder
# ----------------------------------------------------------------------------
class KeyBuilder:
    def __init__(self, source, spec, preview_point_mode="centroid"):
        self.source = source
        self.spec = spec
        self.crs = source.crs
        self.fields = source.fields
        self.warnings = []
        self._eval_errors = set()
        self.preview_point_mode = preview_point_mode
        self.levels = []
        self._rasters = []
        for n, level in enumerate(spec["levels"], 1):
            self.levels.append(self._prepare(n, level))
        self._prepare_partition(spec["partition"])
        self.template = spec["numbering"].get("template", "")
        self.template_fields = numbering.template_fields(self.template)
        for name in self.template_fields:
            self._need_field(name, "ID template")
        self._prepare_raster_samples()

    # -- preparation ------------------------------------------------------------
    def _need_field(self, name, where):
        if name not in self.fields:
            raise SortSetupError("%s: field '%s' not found in layer" % (where, name))
        return name

    def _prepare_expression(self, text, where):
        try:
            expr = Expression(text)
            expr.check_fields(self.fields)
        except ExpressionError as e:
            raise SortSetupError("%s: expression error: %s" % (where, e))
        return expr

    def _crs_from(self, text, where):
        from pyproj import CRS
        try:
            return CRS.from_user_input(text)
        except Exception:  # noqa: BLE001
            raise SortSetupError("%s: unknown CRS %s" % (where, text))

    def _reference(self, ref, where, line_only=False):
        if not ref:
            raise SortSetupError("%s: choose a reference layer" % where)
        try:
            src = read_reference(ref)
        except DataError as e:
            raise SortSetupError("%s: %s" % (where, e))
        geoms = [g for g in src.geometries if not _empty(g)]
        if line_only and src.kind != "line":
            raise SortSetupError("%s: '%s' is not a line layer" % (where, src.name))
        if not geoms:
            raise SortSetupError("%s: reference layer '%s' has no geometries" % (where, src.name))
        if self.crs is not None and src.crs is not None and not _same_crs(src.crs, self.crs):
            tf = _transformer(src.crs, self.crs)
            geoms = [_transform_geom(g, tf) for g in geoms]
        elif (self.crs is None) != (src.crs is None):
            self.warnings.append("%s: one of the layers has no CRS; coordinates used as they are"
                                 % where)
        return src, geoms

    def _prepare(self, n, level):
        key = level["criterion"]
        cdef = C.criterion(key)
        p = level["params"]
        where = "Level %d (%s)" % (n, cdef["label"])
        prep = {"key": key, "params": p, "set_based": cdef["set_based"],
                "point_mode": p.get("point_mode", "centroid")}
        if cdef["needs_geometry"] and not self.source.has_geometry:
            raise SortSetupError("%s: the layer has no geometry" % where)
        if key in ("attribute", "text_length"):
            prep["field"] = self._need_field(p["field"], where)
        elif key in ("expression", "category"):
            prep["expr"] = self._prepare_expression(p["expression"], where)
        elif key == "coordinate":
            prep["tf"] = None
            if p.get("crs"):
                target = self._crs_from(p["crs"], where)
                if self.crs is None:
                    raise SortSetupError("%s: the layer has no CRS to transform from" % where)
                if not _same_crs(target, self.crs):
                    prep["tf"] = _transformer(self.crs, target)
            if p["axis"] == "m":
                self.warnings.append("%s: M values are not available in SORT Desktop "
                                     "(all M keys are NULL)" % where)
        elif key == "measure":
            prep["geo"] = _geodesic(self.crs, p.get("geodesic", "auto"), self.warnings, where)
            if p["measure"] in ("area", "perimeter", "length", "compactness") and \
                    self.crs is not None and self.crs.is_geographic and prep["geo"] is None:
                self.warnings.append("%s: planar measure on a geographic CRS gives degrees, "
                                     "not metres" % where)
        elif key == "distance_point":
            pt = (float(p["point"][0]), float(p["point"][1]))
            if p.get("point_crs"):
                src = self._crs_from(p["point_crs"], where)
                if self.crs is not None and not _same_crs(src, self.crs):
                    pt = _transformer(src, self.crs).transform(*pt)
            prep["ref"] = pt
            prep["geo"] = _geodesic(self.crs, p.get("geodesic", "auto"), self.warnings, where)
        elif key == "distance_layer":
            _, geoms = self._reference(p["layer"], where)
            prep["geoms"] = geoms
            prep["tree"] = shapely.STRtree(geoms)
            prep["geo"] = _geodesic(self.crs, p.get("geodesic", "auto"), self.warnings, where)
        elif key in ("chainage", "offset"):
            _, geoms = self._reference(p["layer"], where, line_only=True)
            try:
                prep["line"] = _LineRef(geoms)
            except ValueError:
                raise SortSetupError("%s: could not build the reference line" % where)
        elif key == "raster":
            if not p["layer"]:
                raise SortSetupError("%s: choose a raster" % where)
            try:
                rs = RasterSource(p["layer"])
            except DataError as e:
                raise SortSetupError("%s: %s" % (where, e))
            if p["band"] > rs.count:
                raise SortSetupError("%s: band %d does not exist (raster has %d)"
                                     % (where, p["band"], rs.count))
            prep["raster"] = rs
            prep["tf"] = None
            if rs.crs is not None and self.crs is not None and not _same_crs(rs.crs, self.crs):
                prep["tf"] = _transformer(self.crs, rs.crs)
            self._rasters.append(prep)
        elif key == "angle" and p.get("center"):
            prep["center"] = tuple(p["center"])
        return prep

    def _prepare_partition(self, part):
        self.partition_fields = [self._need_field(f, "Partition") for f in part["fields"]]
        self.partition_expr = None
        if part.get("expression"):
            self.partition_expr = self._prepare_expression(part["expression"], "Partition")
        self.partitioned = bool(self.partition_fields or self.partition_expr)

    def _prepare_raster_samples(self):
        """Raster values are sampled in one batch per raster level."""
        for prep in self._rasters:
            pts = []
            for g in self.source.geometries:
                r = representative_point(g, prep["point_mode"]) if not _empty(g) else None
                if r is None:
                    pts.append((None, None))
                    continue
                x, y = r[0], r[1]
                if prep["tf"] is not None:
                    x, y = prep["tf"].transform(x, y)
                pts.append((x, y))
            prep["values"] = prep["raster"].sample(pts, prep["params"]["band"])
            prep["raster"].close()

    # -- per feature ------------------------------------------------------------
    def _eval(self, expr, ctx, where):
        try:
            return py_value(expr.evaluate(ctx))
        except ExpressionError as e:
            msg = "%s: %s" % (where, e)
            if msg not in self._eval_errors:
                self._eval_errors.add(msg)
                self.warnings.append(msg)
            return None

    def build_all(self, progress=None, cancelled=None):
        src = self.source
        attrs = src.attributes
        columns = list(attrs.columns)
        records = []
        rows = attrs.itertuples(index=False, name=None)
        total = max(1, len(src))
        for i, (fid, row, geom) in enumerate(zip(src.fids, rows, src.geometries)):
            if i % 500 == 0:
                if cancelled is not None and cancelled():
                    from sort_toolkit.core.engine import CancelledError
                    raise CancelledError()
                if progress is not None:
                    progress(min(49.0, 50.0 * i / total))
            values = {c: py_value(v) for c, v in zip(columns, row)}
            records.append(self.build(fid, values, geom, i))
        return records

    def build(self, fid, attrs, geom, read_index):
        has_geom = not _empty(geom)
        vertices = vertex_list(geom) if has_geom else None
        rep_cache = {}
        ctx = {"attrs": attrs, "fid": fid, "geom": geom, "row_number": read_index + 1}

        def rep(mode):
            if not has_geom:
                return None
            if mode not in rep_cache:
                rep_cache[mode] = representative_point(geom, mode, vertices)
            return rep_cache[mode]

        values, points = [], []
        for n, prep in enumerate(self.levels, 1):
            key, p = prep["key"], prep["params"]
            v, pt = None, None
            if prep["set_based"]:
                r = rep(prep["point_mode"])
                pt = (r[0], r[1]) if r else None
            elif key == "attribute":
                v = attrs.get(prep["field"])
            elif key == "expression":
                v = self._eval(prep["expr"], ctx, "Level %d" % n)
            elif key == "category":
                v = self._eval(prep["expr"], ctx, "Level %d" % n)
                if v is not None and not isinstance(v, str):
                    v = str(v)
            elif key == "text_length":
                raw = attrs.get(prep["field"])
                v = None if raw is None else len(str(raw))
            elif key == "fid":
                v = fid
            elif key == "provider_order":
                v = read_index
            elif key == "random":
                digest = hashlib.sha256(
                    ("%s:%s" % (p.get("seed", 1), fid)).encode("utf-8")
                ).digest()
                v = int.from_bytes(digest[:8], "big") / float(1 << 64)
            elif key == "coordinate":
                r = rep(prep["point_mode"])
                if r is not None:
                    axis = p["axis"]
                    if axis in ("x", "y") and prep["tf"] is not None:
                        qx, qy = prep["tf"].transform(r[0], r[1])
                        r = (qx, qy, r[2], r[3])
                    v = r[{"x": 0, "y": 1, "z": 2, "m": 3}[axis]]
                    if isinstance(v, float) and not math.isfinite(v):
                        v = None
            elif key == "azimuth_projection":
                r = rep(prep["point_mode"])
                if r is not None:
                    v = project_on_azimuth(r[0], r[1], p["azimuth"])
            elif key == "measure":
                if has_geom:
                    v = measure_value(geom, p["measure"], prep["geo"])
            elif key == "distance_point":
                r = rep(prep["point_mode"])
                if r is not None:
                    ref = prep["ref"]
                    v = prep["geo"].line_length((r[0], r[1]), ref) if prep["geo"] \
                        else math.hypot(r[0] - ref[0], r[1] - ref[1])
            elif key == "distance_layer":
                if has_geom:
                    v = self._nearest_distance(prep, geom)
            elif key == "chainage":
                r = rep(prep["point_mode"])
                if r is not None:
                    v = prep["line"].chainage(r[0], r[1])
            elif key == "offset":
                r = rep(prep["point_mode"])
                if r is not None:
                    v = prep["line"].offset(r[0], r[1], bool(p.get("absolute")))
            elif key == "raster":
                v = prep["values"][read_index]
            values.append(v)
            points.append(pt)

        group = None
        if self.partitioned:
            parts = [attrs.get(f) for f in self.partition_fields]
            if self.partition_expr is not None:
                parts.append(self._eval(self.partition_expr, ctx, "Partition"))
            group = tuple(parts)

        extra = {}
        if self.template_fields:
            extra["attrs"] = {name: attrs.get(name) for name in self.template_fields}
        if self.preview_point_mode:
            r = rep(self.preview_point_mode)
            extra["point"] = (r[0], r[1]) if r else None
        return Record(fid, values, points, group, read_index, extra)

    def _nearest_distance(self, prep, geom):
        tree, geoms, geo = prep["tree"], prep["geoms"], prep["geo"]
        idx = tree.query_nearest(geom, all_matches=True)
        best = None
        for i in np.atleast_1d(idx):
            ref = geoms[int(i)]
            if geo is not None:
                line = shapely.shortest_line(geom, ref)
                if _empty(line):
                    continue
                c = list(line.coords)
                d = geo.line_length(c[0], c[-1])
            else:
                d = geom.distance(ref)
            if d is not None and d >= 0 and (best is None or d < best):
                best = d
        return best
