# -*- coding: utf-8 -*-
"""Turn QGIS features into SORT records: one key per level per feature.

Reads each feature once, requests only the attributes that are needed and
skips geometry when no criterion uses it.
"""

import hashlib
import math

from qgis.core import (
    QgsCoordinateReferenceSystem,
    QgsCoordinateTransform,
    QgsDistanceArea,
    QgsExpression,
    QgsExpressionContext,
    QgsExpressionContextUtils,
    QgsFeature,
    QgsFeatureRequest,
    QgsGeometry,
    QgsGeometryCollection,
    QgsMapLayer,
    QgsPoint,
    QgsPointXY,
    QgsProject,
    QgsRasterLayer,
    QgsSpatialIndex,
    QgsVectorLayer,
)

from ..core import criteria as C
from ..core import numbering
from ..core.engine import Record
from ..core.sequencing import azimuth_deg, project_on_azimuth
from .compat import flag, geometry_kind, py_value


class SortSetupError(Exception):
    """Problem with the spec or its inputs, detected before reading features."""


# ----------------------------------------------------------------------------
# input wrapper (layer or Processing source)
# ----------------------------------------------------------------------------
class FeatureInput:
    """What SORT needs from a layer or a Processing feature source."""

    def __init__(self, source, crs, fields, wkb_type, expression_context,
                 selected_ids=None, name="", layer=None):
        self.source = source
        self.crs = crs
        self.fields = fields
        self.wkb_type = wkb_type
        self.expression_context = expression_context
        self.selected_ids = selected_ids
        self.name = name
        self.layer = layer

    @classmethod
    def from_layer(cls, layer, selected_only=False):
        ctx = QgsExpressionContext(QgsExpressionContextUtils.globalProjectLayerScopes(layer))
        sel = list(layer.selectedFeatureIds()) if selected_only else None
        return cls(layer, layer.crs(), layer.fields(), layer.wkbType(), ctx, sel,
                   layer.name(), layer=layer)

    @classmethod
    def from_processing(cls, source, context):
        ctx = QgsExpressionContext(context.expressionContext())
        ctx.appendScope(source.createExpressionContextScope())
        return cls(source, source.sourceCrs(), source.fields(), source.wkbType(), ctx,
                   None, source.sourceName() if hasattr(source, "sourceName") else "")

    def get_features(self, request):
        if self.selected_ids is not None:
            request.setFilterFids(self.selected_ids)
        return self.source.getFeatures(request)

    def feature_count(self):
        if self.selected_ids is not None:
            return len(self.selected_ids)
        try:
            n = self.source.featureCount()
            return n if n >= 0 else 0
        except Exception:  # noqa: BLE001
            return 0


def resolve_layer(ref, kind=None):
    """Find a layer by id, then by name, then load it from a path.

    kind: None, 'vector' or 'raster'.
    """
    if isinstance(ref, QgsMapLayer):
        return ref
    if not ref:
        return None
    project = QgsProject.instance()
    layer = project.mapLayer(ref)
    if layer is None:
        matches = project.mapLayersByName(ref)
        layer = matches[0] if matches else None
    if layer is None:
        if kind == "raster":
            candidate = QgsRasterLayer(ref, "ref")
        else:
            candidate = QgsVectorLayer(ref, "ref", "ogr")
        layer = candidate if candidate.isValid() else None
    if layer is not None and kind == "raster" and not isinstance(layer, QgsRasterLayer):
        return None
    if layer is not None and kind == "vector" and not isinstance(layer, QgsVectorLayer):
        return None
    return layer


# ----------------------------------------------------------------------------
# geometry helpers
# ----------------------------------------------------------------------------
def _xyzm(p):
    z = p.z() if p.is3D() else None
    m = p.m() if p.isMeasure() else None
    if z is not None and math.isnan(z):
        z = None
    if m is not None and math.isnan(m):
        m = None
    return (p.x(), p.y(), z, m)


def _ring_points(curve, drop_closing):
    pts = [_xyzm(p) for p in curve.points()]
    if drop_closing and len(pts) > 1 and pts[0][:2] == pts[-1][:2]:
        pts = pts[:-1]
    return pts


def _parts(abstract):
    if isinstance(abstract, QgsGeometryCollection):
        return [abstract.geometryN(i) for i in range(abstract.numGeometries())]
    return [abstract]


def vertex_list(geom, drop_closing=True):
    """All vertices as (x, y, z, m); closing vertices of rings removed."""
    out = []
    try:
        for part in _parts(geom.constGet()):
            if isinstance(part, QgsPoint):
                out.append(_xyzm(part))
            elif hasattr(part, "exteriorRing"):
                ext = part.exteriorRing()
                if ext is not None:
                    out.extend(_ring_points(ext, drop_closing))
                for i in range(part.numInteriorRings()):
                    out.extend(_ring_points(part.interiorRing(i), drop_closing))
            elif hasattr(part, "points"):
                out.extend(_ring_points(part, False))
            else:
                out.extend(_xyzm(v) for v in QgsGeometry(part.clone()).vertices())
    except Exception:  # noqa: BLE001 - exotic geometry: fall back to raw vertices
        out = [_xyzm(v) for v in geom.vertices()]
    return out


def _mean(values):
    vals = [v for v in values if v is not None]
    return sum(vals) / len(vals) if vals else None


def _empty(geom):
    return geom is None or geom.isNull() or geom.isEmpty()


def representative_point(geom, mode, vertices=None):
    """(x, y, z, m) for a geometry, or None. z/m of non-vertex points are the
    mean of the vertex values (QGIS centroids are 2D)."""
    if _empty(geom):
        return None
    kind = geometry_kind(geom)
    if vertices is None:
        vertices = vertex_list(geom)
    if not vertices:
        return None
    zmean = _mean(v[2] for v in vertices)
    mmean = _mean(v[3] for v in vertices)

    if kind == "point" and len(vertices) == 1:
        return vertices[0]
    if mode == "vertex_mean":
        return (sum(v[0] for v in vertices) / len(vertices),
                sum(v[1] for v in vertices) / len(vertices), zmean, mmean)
    if mode == "first_vertex":
        return vertices[0]
    if mode == "last_vertex":
        raw = vertex_list(geom, drop_closing=False)
        return raw[-1] if raw else None
    if mode == "point_on_surface":
        g = geom.pointOnSurface()
    elif mode == "pole":
        if kind == "polygon":
            bb = geom.boundingBox()
            tol = max(bb.width(), bb.height()) / 1000.0 or 1e-9
            g = geom.poleOfInaccessibility(tol)[0]
        else:
            g = geom.pointOnSurface()
    elif mode == "bbox_center":
        c = geom.boundingBox().center()
        return (c.x(), c.y(), zmean, mmean)
    elif mode == "midpoint":
        if kind == "line":
            g = geom.interpolate(geom.length() / 2.0)
        else:
            g = geom.centroid()
    else:  # centroid
        g = geom.centroid()
    if _empty(g):
        return None
    p = g.asPoint()
    return (p.x(), p.y(), zmean, mmean)


def _distance_area(crs, mode):
    """QgsDistanceArea for ellipsoidal measures, or None for planar."""
    use = mode == "always" or (mode == "auto" and crs.isValid() and crs.isGeographic())
    if not use:
        return None
    da = QgsDistanceArea()
    da.setSourceCrs(crs, QgsProject.instance().transformContext())
    ellipsoid = QgsProject.instance().ellipsoid()
    if not ellipsoid or ellipsoid.upper() == "NONE":
        ellipsoid = "EPSG:7030"  # WGS 84
    da.setEllipsoid(ellipsoid)
    return da


def measure_value(geom, measure, da=None, vertices=None):
    if _empty(geom):
        return None
    kind = geometry_kind(geom)
    if measure == "area":
        if kind != "polygon":
            return None
        return da.measureArea(geom) if da else geom.area()
    if measure == "perimeter":
        if kind != "polygon":
            return None
        return da.measurePerimeter(geom) if da else geom.constGet().perimeter()
    if measure == "length":
        if kind != "line":
            return None
        return da.measureLength(geom) if da else geom.length()
    if measure == "compactness":
        if kind != "polygon":
            return None
        a = da.measureArea(geom) if da else geom.area()
        p = da.measurePerimeter(geom) if da else geom.constGet().perimeter()
        return 4.0 * math.pi * a / (p * p) if p else None
    if measure == "vertex_count":
        return geom.constGet().nCoordinates()
    if measure == "part_count":
        return geom.constGet().partCount()
    if measure in ("ring_count", "hole_count"):
        if kind != "polygon":
            return None
        holes = sum(part.numInteriorRings() for part in _parts(geom.constGet())
                    if hasattr(part, "numInteriorRings"))
        rings = sum(1 for part in _parts(geom.constGet()) if hasattr(part, "exteriorRing"))
        return holes if measure == "hole_count" else holes + rings
    if measure in ("bbox_width", "bbox_height", "bbox_area", "xmin", "ymin", "xmax", "ymax"):
        bb = geom.boundingBox()
        return {"bbox_width": bb.width(), "bbox_height": bb.height(),
                "bbox_area": bb.width() * bb.height(),
                "xmin": bb.xMinimum(), "ymin": bb.yMinimum(),
                "xmax": bb.xMaximum(), "ymax": bb.yMaximum()}[measure]
    if vertices is None:
        vertices = vertex_list(geom, drop_closing=False)
    if measure == "orientation":
        if kind == "line" and len(vertices) >= 2:
            a, b = vertices[0], vertices[-1]
            if (a[0], a[1]) == (b[0], b[1]):
                return None
            return azimuth_deg(b[0] - a[0], b[1] - a[1])
        if kind == "polygon":
            try:
                angle = geom.orientedMinimumBoundingBox()[2]
                return angle % 180.0
            except Exception:  # noqa: BLE001
                return None
        return None
    if measure == "sinuosity":
        if kind != "line" or len(vertices) < 2:
            return None
        a, b = vertices[0], vertices[-1]
        straight = math.hypot(b[0] - a[0], b[1] - a[1])
        if straight == 0:
            return None
        return geom.length() / straight
    if measure in ("zmin", "zmax", "zmean"):
        zs = [v[2] for v in vertices if v[2] is not None]
        if not zs:
            return None
        return {"zmin": min(zs), "zmax": max(zs), "zmean": sum(zs) / len(zs)}[measure]
    raise ValueError("Unknown measure: %s" % measure)


# ----------------------------------------------------------------------------
# key builder
# ----------------------------------------------------------------------------
class KeyBuilder:
    """Prepare evaluators for every level, then turn features into Records."""

    def __init__(self, finput, spec, preview_point_mode="centroid", feedback=None):
        self.input = finput
        self.spec = spec
        self.feedback = feedback
        self.fields = finput.fields
        self.crs = finput.crs
        self.project = QgsProject.instance()
        self.warnings = []
        self._eval_errors = set()
        self.preview_point_mode = preview_point_mode
        self.needs_geometry = False
        self.attr_names = set()
        self.all_attributes = False
        self.levels = []
        for n, level in enumerate(spec["levels"], 1):
            self.levels.append(self._prepare(n, level))
        self._prepare_partition(spec["partition"])
        self.template = spec["numbering"].get("template", "")
        self.template_fields = numbering.template_fields(self.template)
        for name in self.template_fields:
            self._need_field(name, "ID template")
        if spec["numbering"].get("write_value_field"):
            pass  # value comes from level 1 key
        # sequence path / preview need a point
        self.needs_geometry = True if preview_point_mode else self.needs_geometry

    # -- preparation ----------------------------------------------------------
    def _need_field(self, name, where):
        if self.fields.indexOf(name) < 0:
            raise SortSetupError("%s: field '%s' not found in layer" % (where, name))
        self.attr_names.add(name)
        return self.fields.indexOf(name)

    def _prepare_expression(self, text, where):
        expr = QgsExpression(text)
        if expr.hasParserError():
            raise SortSetupError("%s: expression error: %s" % (where, expr.parserErrorString()))
        expr.prepare(self.input.expression_context)
        cols = expr.referencedColumns()
        if QgsFeatureRequest.ALL_ATTRIBUTES in cols:
            self.all_attributes = True
        else:
            for c in cols:
                if self.fields.indexOf(c) >= 0:
                    self.attr_names.add(c)
        if expr.needsGeometry():
            self.needs_geometry = True
        return expr

    def _transform_to(self, crs_text):
        if not crs_text:
            return None
        target = QgsCoordinateReferenceSystem(crs_text)
        if not target.isValid():
            raise SortSetupError("Unknown CRS: %s" % crs_text)
        if target == self.crs:
            return None
        return QgsCoordinateTransform(self.crs, target, self.project)

    def _reference_geometries(self, ref, where, line_only=False):
        layer = resolve_layer(ref, "vector")
        if layer is None:
            raise SortSetupError("%s: reference layer '%s' not found" % (where, ref))
        if line_only and geometry_kind(layer.wkbType()) != "line":
            raise SortSetupError("%s: '%s' is not a line layer" % (where, layer.name()))
        xf = None
        if layer.crs() != self.crs:
            xf = QgsCoordinateTransform(layer.crs(), self.crs, self.project)
        geoms = {}
        for f in layer.getFeatures():
            g = QgsGeometry(f.geometry())
            if _empty(g):
                continue
            if xf is not None:
                g.transform(xf)
            geoms[f.id()] = g
        if not geoms:
            raise SortSetupError("%s: reference layer '%s' has no geometries" % (where, layer.name()))
        return layer, geoms

    def _prepare(self, n, level):
        key = level["criterion"]
        cdef = C.criterion(key)
        p = level["params"]
        where = "Level %d (%s)" % (n, cdef["label"])
        prep = {"key": key, "params": p, "set_based": cdef["set_based"],
                "point_mode": p.get("point_mode", "centroid")}
        if cdef["needs_geometry"]:
            self.needs_geometry = True
        if key in ("attribute", "text_length"):
            prep["idx"] = self._need_field(p["field"], where)
        elif key in ("expression", "category"):
            prep["expr"] = self._prepare_expression(p["expression"], where)
        elif key == "coordinate":
            prep["xf"] = self._transform_to(p.get("crs", ""))
        elif key == "measure":
            prep["da"] = _distance_area(self.crs, p.get("geodesic", "auto"))
            if p["measure"] in ("area", "perimeter", "length", "compactness") and \
                    self.crs.isValid() and self.crs.isGeographic() and prep["da"] is None:
                self.warnings.append("%s: planar measure on a geographic CRS gives degrees, "
                                     "not metres" % where)
        elif key == "distance_point":
            pt = QgsPointXY(p["point"][0], p["point"][1])
            xf = None
            if p.get("point_crs"):
                src = QgsCoordinateReferenceSystem(p["point_crs"])
                if not src.isValid():
                    raise SortSetupError("%s: unknown CRS %s" % (where, p["point_crs"]))
                if src != self.crs:
                    xf = QgsCoordinateTransform(src, self.crs, self.project)
            prep["ref"] = xf.transform(pt) if xf else pt
            prep["da"] = _distance_area(self.crs, p.get("geodesic", "auto"))
        elif key == "distance_layer":
            _, geoms = self._reference_geometries(p["layer"], where)
            prep["geoms"] = geoms
            prep["index"] = QgsSpatialIndex(
                flag(QgsSpatialIndex, "Flag", "FlagStoreFeatureGeometries"))
            for fid, g in geoms.items():
                f = QgsFeature()
                f.setId(fid)
                f.setGeometry(g)
                prep["index"].addFeature(f)
            prep["da"] = _distance_area(self.crs, p.get("geodesic", "auto"))
        elif key in ("chainage", "offset"):
            _, geoms = self._reference_geometries(p["layer"], where, line_only=True)
            merged = QgsGeometry.unaryUnion(list(geoms.values())) if len(geoms) > 1 \
                else list(geoms.values())[0]
            merged = merged.mergeLines() if not _empty(merged) else merged
            if _empty(merged):
                raise SortSetupError("%s: could not build the reference line" % where)
            prep["line"] = merged
        elif key == "raster":
            layer = resolve_layer(p["layer"], "raster")
            if layer is None:
                raise SortSetupError("%s: raster layer '%s' not found" % (where, p["layer"]))
            if p["band"] > layer.bandCount():
                raise SortSetupError("%s: band %d does not exist (raster has %d)"
                                     % (where, p["band"], layer.bandCount()))
            prep["provider"] = layer.dataProvider()
            prep["xf"] = None if layer.crs() == self.crs else \
                QgsCoordinateTransform(self.crs, layer.crs(), self.project)
        elif key == "angle" and p.get("center"):
            prep["center"] = tuple(p["center"])
        return prep

    def _prepare_partition(self, part):
        self.partition_idx = [self._need_field(f, "Partition") for f in part["fields"]]
        self.partition_expr = None
        if part.get("expression"):
            self.partition_expr = self._prepare_expression(part["expression"], "Partition")
        self.partitioned = bool(self.partition_idx or self.partition_expr)

    # -- request ----------------------------------------------------------------
    def request(self):
        req = QgsFeatureRequest()
        if not self.needs_geometry:
            req.setFlags(flag(QgsFeatureRequest, "Flag", "NoGeometry",
                              fallback=("FeatureRequestFlag", "NoGeometry")))
        if not self.all_attributes:
            req.setSubsetOfAttributes(sorted(self.attr_names), self.fields)
        return req

    # -- per feature ------------------------------------------------------------
    def _eval(self, expr, feature, where):
        ctx = self.input.expression_context
        ctx.setFeature(feature)
        v = expr.evaluate(ctx)
        if expr.hasEvalError():
            msg = "%s: %s" % (where, expr.evalErrorString())
            if msg not in self._eval_errors:
                self._eval_errors.add(msg)
                self.warnings.append(msg)
            return None
        return py_value(v)

    def build(self, feature, read_index):
        geom = feature.geometry() if self.needs_geometry else None
        has_geom = not _empty(geom)
        vertices = vertex_list(geom) if has_geom else None
        rep_cache = {}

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
                v = py_value(feature[prep["idx"]])
            elif key == "expression":
                v = self._eval(prep["expr"], feature, "Level %d" % n)
            elif key == "category":
                v = self._eval(prep["expr"], feature, "Level %d" % n)
                if v is not None and not isinstance(v, str):
                    v = str(v)
            elif key == "text_length":
                raw = py_value(feature[prep["idx"]])
                v = None if raw is None else len(str(raw))
            elif key == "fid":
                v = feature.id()
            elif key == "provider_order":
                v = read_index
            elif key == "random":
                digest = hashlib.sha256(
                    ("%s:%s" % (p.get("seed", 1), feature.id())).encode("utf-8")
                ).digest()
                v = int.from_bytes(digest[:8], "big") / float(1 << 64)
            elif key == "coordinate":
                r = rep(prep["point_mode"])
                if r is not None:
                    axis = p["axis"]
                    if axis in ("x", "y") and prep["xf"] is not None:
                        q = prep["xf"].transform(QgsPointXY(r[0], r[1]))
                        r = (q.x(), q.y(), r[2], r[3])
                    v = r[{"x": 0, "y": 1, "z": 2, "m": 3}[axis]]
            elif key == "azimuth_projection":
                r = rep(prep["point_mode"])
                if r is not None:
                    v = project_on_azimuth(r[0], r[1], p["azimuth"])
            elif key == "measure":
                if has_geom:
                    v = measure_value(geom, p["measure"], prep["da"])
            elif key == "distance_point":
                r = rep(prep["point_mode"])
                if r is not None:
                    q = QgsPointXY(r[0], r[1])
                    v = prep["da"].measureLine(q, prep["ref"]) if prep["da"] \
                        else math.hypot(q.x() - prep["ref"].x(), q.y() - prep["ref"].y())
            elif key == "distance_layer":
                if has_geom:
                    v = self._nearest_distance(prep, geom)
            elif key == "chainage":
                r = rep(prep["point_mode"])
                if r is not None:
                    d = prep["line"].lineLocatePoint(QgsGeometry.fromPointXY(QgsPointXY(r[0], r[1])))
                    v = None if d is None or d < 0 else d
            elif key == "offset":
                r = rep(prep["point_mode"])
                if r is not None:
                    sqr, _pt, _after, left_of = prep["line"].closestSegmentWithContext(
                        QgsPointXY(r[0], r[1]))
                    if sqr >= 0:
                        d = math.sqrt(sqr)
                        v = d if p.get("absolute") else d * (1 if left_of >= 0 else -1)
            elif key == "raster":
                r = rep(prep["point_mode"])
                if r is not None:
                    q = QgsPointXY(r[0], r[1])
                    if prep["xf"] is not None:
                        q = prep["xf"].transform(q)
                    val, ok = prep["provider"].sample(q, p["band"])
                    v = val if ok and not (isinstance(val, float) and math.isnan(val)) else None
            values.append(v)
            points.append(pt)

        group = None
        if self.partitioned:
            parts = [py_value(feature[i]) for i in self.partition_idx]
            if self.partition_expr is not None:
                parts.append(self._eval(self.partition_expr, feature, "Partition"))
            group = tuple(parts)

        extra = {}
        if self.template_fields:
            extra["attrs"] = {name: py_value(feature[name]) for name in self.template_fields}
        if self.preview_point_mode:
            r = rep(self.preview_point_mode)
            extra["point"] = (r[0], r[1]) if r else None
        return Record(feature.id(), values, points, group, read_index, extra)

    def _nearest_distance(self, prep, geom):
        ids = prep["index"].nearestNeighbor(geom, 3)
        best = None
        for fid in ids:
            ref = prep["geoms"][fid]
            if prep["da"]:
                line = geom.shortestLine(ref)
                d = prep["da"].measureLength(line) if not _empty(line) else None
            else:
                d = geom.distance(ref)
            if d is not None and d >= 0 and (best is None or d < best):
                best = d
        return best
