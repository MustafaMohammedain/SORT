# -*- coding: utf-8 -*-
"""SORT Processing algorithms (batch, graphical modeler, PyQGIS scripts)."""

import json

from qgis.core import (
    Qgis,
    QgsFeature,
    QgsFields,
    QgsGeometry,
    QgsPointXY,
    QgsProcessing,
    QgsProcessingAlgorithm,
    QgsProcessingException,
    QgsProcessingParameterBoolean,
    QgsProcessingParameterEnum,
    QgsProcessingParameterExpression,
    QgsProcessingParameterFeatureSink,
    QgsProcessingParameterFeatureSource,
    QgsProcessingParameterField,
    QgsProcessingParameterNumber,
    QgsProcessingParameterString,
)

from ..core import criteria as C
from ..core import spec as S
from ..core.engine import CancelledError
from ..qgis_bridge import writers
from ..qgis_bridge.compat import flag, make_field, wkb_line_type
from ..qgis_bridge.keys import FeatureInput, SortSetupError
from ..qgis_bridge.runner import run_sort
from ..translate import tr
from .. import icons


def _source_type(old, new):
    try:
        return getattr(Qgis.ProcessingSourceType, new)
    except AttributeError:
        return getattr(QgsProcessing, old)


def _number_type(kind):
    try:
        return getattr(Qgis.ProcessingNumberParameterType, kind)
    except AttributeError:
        return getattr(QgsProcessingParameterNumber, kind)


def _no_threading():
    return flag(QgsProcessingAlgorithm, "Flag", "FlagNoThreading",
                fallback=("ProcessingAlgorithmFlag", "NoThreading"))


class _SortAlgorithmBase(QgsProcessingAlgorithm):
    def group(self):
        return ""

    def groupId(self):
        return ""

    def icon(self):
        return icons.plugin_icon()

    def flags(self):
        # reference layers are looked up in the project: stay on the main thread
        return super().flags() | _no_threading()

    def _run(self, source, spec, context, feedback, point_mode=None):
        finput = FeatureInput.from_processing(source, context)
        try:
            outcome = run_sort(finput, spec, feedback=feedback, preview_point_mode=point_mode)
        except (S.SpecError, SortSetupError, writers.WriteError) as e:
            raise QgsProcessingException(str(e))
        except CancelledError:
            raise QgsProcessingException(tr("Cancelled"))
        for w in outcome.warnings:
            feedback.reportError(w, False)
        feedback.pushInfo(outcome.summary())
        return finput, outcome

    def _write_sorted(self, parameters, context, feedback, finput, spec, outcome):
        plan = writers.output_field_plan(spec, outcome)
        fields, _ = writers.output_fields(finput.fields, plan, "orig_fid")
        sink, dest_id = self.parameterAsSink(parameters, "OUTPUT", context, fields,
                                             finput.wkb_type, finput.crs)
        if sink is None:
            raise QgsProcessingException(self.invalidSinkError(parameters, "OUTPUT"))
        for _, feat in writers.sorted_features(finput, spec, outcome, "orig_fid", feedback):
            sink.addFeature(feat)
        return {"OUTPUT": dest_id}


# ----------------------------------------------------------------------------
class SortFeaturesAlgorithm(_SortAlgorithmBase):
    DEFAULT_SPEC = json.dumps({
        "levels": [{"criterion": "reading_order",
                    "params": {"start_corner": "TL", "serpentine": False}}],
        "numbering": {"field": "sort_order"}}, indent=2)

    def name(self):
        return "sortfeatures"

    def displayName(self):
        return tr("Sort features (multi-level)")

    def shortHelpString(self):
        return tr("Sorts features with any number of levels and writes a sorted copy with an "
                  "order field. The specification is the JSON that the SORT panel produces "
                  "(button 'Copy as Processing spec'), so a sort set up in the panel can be "
                  "reused in models and batch runs. The output keeps the original feature id "
                  "in 'orig_fid'.")

    def createInstance(self):
        return SortFeaturesAlgorithm()

    def initAlgorithm(self, config=None):
        self.addParameter(QgsProcessingParameterFeatureSource(
            "INPUT", tr("Input layer"),
            [_source_type("TypeVectorAnyGeometry", "VectorAnyGeometry")]))
        self.addParameter(QgsProcessingParameterString(
            "SPEC", tr("SORT specification (JSON)"), self.DEFAULT_SPEC, multiLine=True))
        self.addParameter(QgsProcessingParameterFeatureSink("OUTPUT", tr("Sorted")))

    def processAlgorithm(self, parameters, context, feedback):
        source = self.parameterAsSource(parameters, "INPUT", context)
        if source is None:
            raise QgsProcessingException(self.invalidSourceError(parameters, "INPUT"))
        try:
            spec = S.normalize(self.parameterAsString(parameters, "SPEC", context))
        except S.SpecError as e:
            raise QgsProcessingException(str(e))
        finput, outcome = self._run(source, spec, context, feedback)
        return self._write_sorted(parameters, context, feedback, finput, spec, outcome)


# ----------------------------------------------------------------------------
SPATIAL_METHODS = [
    ("reading", "Reading order"),
    ("serpentine", "Serpentine (boustrophedon)"),
    ("hilbert", "Hilbert curve"),
    ("morton", "Z-order (Morton) curve"),
    ("nn_chain", "Nearest-neighbour path"),
]


class SpatialOrderAlgorithm(_SortAlgorithmBase):
    def name(self):
        return "spatialorder"

    def displayName(self):
        return tr("Number features in spatial order")

    def shortHelpString(self):
        return tr("Numbers features by their position: reading order or serpentine "
                  "(rows or columns, any start corner, rotated grids), Hilbert or Z-order "
                  "curves, or a nearest-neighbour path. With 'Group by', each group is "
                  "ordered on its own and numbering restarts. Optional ID template, e.g. "
                  "{group}-{n:03d} or P{n:04d}.")

    def createInstance(self):
        return SpatialOrderAlgorithm()

    def initAlgorithm(self, config=None):
        self.addParameter(QgsProcessingParameterFeatureSource(
            "INPUT", tr("Input layer"),
            [_source_type("TypeVectorAnyGeometry", "VectorAnyGeometry")]))
        self.addParameter(QgsProcessingParameterEnum(
            "METHOD", tr("Method"), [tr(m[1]) for m in SPATIAL_METHODS], defaultValue=1))
        self.addParameter(QgsProcessingParameterEnum(
            "POINT_MODE", tr("Representative point"), [tr(p[1]) for p in C.POINT_MODES],
            defaultValue=0))
        self.addParameter(QgsProcessingParameterEnum(
            "START_CORNER", tr("Start corner"), [tr(c[1]) for c in C.CORNER_OPTIONS],
            defaultValue=0))
        self.addParameter(QgsProcessingParameterEnum(
            "AXIS", tr("Bands"), [tr("Rows"), tr("Columns")], defaultValue=0))
        self.addParameter(QgsProcessingParameterNumber(
            "ROTATION", tr("Grid rotation (° counter-clockwise)"), _number_type("Double"),
            0.0, minValue=-180.0, maxValue=180.0))
        self.addParameter(QgsProcessingParameterNumber(
            "TOLERANCE", tr("Band tolerance (0 = automatic)"), _number_type("Double"),
            0.0, minValue=0.0))
        self.addParameter(QgsProcessingParameterField(
            "GROUP_FIELDS", tr("Group by"), parentLayerParameterName="INPUT",
            allowMultiple=True, optional=True))
        self.addParameter(QgsProcessingParameterString(
            "FIELD_NAME", tr("Order field name"), "sort_order"))
        self.addParameter(QgsProcessingParameterNumber(
            "START", tr("Start at"), _number_type("Integer"), 1))
        self.addParameter(QgsProcessingParameterNumber(
            "STEP", tr("Step"), _number_type("Integer"), 1))
        self.addParameter(QgsProcessingParameterString(
            "TEMPLATE", tr("ID template (optional)"), "", optional=True))
        self.addParameter(QgsProcessingParameterFeatureSink("OUTPUT", tr("Ordered")))

    def processAlgorithm(self, parameters, context, feedback):
        source = self.parameterAsSource(parameters, "INPUT", context)
        if source is None:
            raise QgsProcessingException(self.invalidSourceError(parameters, "INPUT"))
        method = SPATIAL_METHODS[self.parameterAsEnum(parameters, "METHOD", context)][0]
        point_mode = C.POINT_MODES[self.parameterAsEnum(parameters, "POINT_MODE", context)][0]
        corner = C.CORNER_OPTIONS[self.parameterAsEnum(parameters, "START_CORNER", context)][0]
        params = {"point_mode": point_mode}
        if method in ("reading", "serpentine"):
            key = "reading_order"
            params.update(
                start_corner=corner,
                axis="rows" if self.parameterAsEnum(parameters, "AXIS", context) == 0 else "columns",
                serpentine=(method == "serpentine"),
                rotation=self.parameterAsDouble(parameters, "ROTATION", context),
                tolerance=self.parameterAsDouble(parameters, "TOLERANCE", context))
        elif method == "nn_chain":
            key = "nn_chain"
            params.update(start=corner)
        else:
            key = method
        spec = S.new_spec()
        spec["levels"] = [S.new_level(key, **params)]
        as_strings = getattr(self, "parameterAsStrings", None) or self.parameterAsFields
        spec["partition"]["fields"] = list(as_strings(parameters, "GROUP_FIELDS", context))
        num = spec["numbering"]
        num["field"] = self.parameterAsString(parameters, "FIELD_NAME", context) or "sort_order"
        num["start"] = self.parameterAsInt(parameters, "START", context)
        num["step"] = self.parameterAsInt(parameters, "STEP", context)
        num["template"] = self.parameterAsString(parameters, "TEMPLATE", context) or ""
        try:
            spec = S.normalize(spec)
        except S.SpecError as e:
            raise QgsProcessingException(str(e))
        finput, outcome = self._run(source, spec, context, feedback)
        return self._write_sorted(parameters, context, feedback, finput, spec, outcome)


# ----------------------------------------------------------------------------
class SequencePathAlgorithm(_SortAlgorithmBase):
    def name(self):
        return "sequencepath"

    def displayName(self):
        return tr("Sequence path from order")

    def shortHelpString(self):
        return tr("Draws a line through the features (points, lines or polygons) in the "
                  "order given by a field or expression, one line per group. Lines and "
                  "polygons are represented by the chosen point. Useful to check a "
                  "numbering, a survey route or a flight-line order.")

    def createInstance(self):
        return SequencePathAlgorithm()

    def initAlgorithm(self, config=None):
        self.addParameter(QgsProcessingParameterFeatureSource(
            "INPUT", tr("Input layer"),
            [_source_type("TypeVectorAnyGeometry", "VectorAnyGeometry")]))
        self.addParameter(QgsProcessingParameterExpression(
            "ORDER_EXPRESSION", tr("Order by"), '"sort_order"', "INPUT"))
        self.addParameter(QgsProcessingParameterBoolean(
            "DESCENDING", tr("Descending"), False))
        self.addParameter(QgsProcessingParameterExpression(
            "GROUP_EXPRESSION", tr("One path per group (optional)"), None, "INPUT",
            optional=True))
        self.addParameter(QgsProcessingParameterEnum(
            "POINT_MODE", tr("Representative point"), [tr(p[1]) for p in C.POINT_MODES],
            defaultValue=0))
        self.addParameter(QgsProcessingParameterFeatureSink(
            "OUTPUT", tr("Sequence path"),
            _source_type("TypeVectorLine", "VectorLine")))

    def processAlgorithm(self, parameters, context, feedback):
        source = self.parameterAsSource(parameters, "INPUT", context)
        if source is None:
            raise QgsProcessingException(self.invalidSourceError(parameters, "INPUT"))
        point_mode = C.POINT_MODES[self.parameterAsEnum(parameters, "POINT_MODE", context)][0]
        spec = S.new_spec()
        spec["levels"] = [S.new_level(
            "expression", expression=self.parameterAsExpression(parameters, "ORDER_EXPRESSION",
                                                                context))]
        spec["levels"][0]["descending"] = self.parameterAsBool(parameters, "DESCENDING", context)
        spec["partition"]["expression"] = self.parameterAsExpression(
            parameters, "GROUP_EXPRESSION", context) or ""
        try:
            spec = S.normalize(spec)
        except S.SpecError as e:
            raise QgsProcessingException(str(e))
        finput, outcome = self._run(source, spec, context, feedback, point_mode=point_mode)

        fields = QgsFields()
        fields.append(make_field("group", "string", 254))
        fields.append(make_field("n_points", "long"))
        fields.append(make_field("length", "double"))
        sink, dest_id = self.parameterAsSink(parameters, "OUTPUT", context, fields,
                                             wkb_line_type(), finput.crs)
        if sink is None:
            raise QgsProcessingException(self.invalidSinkError(parameters, "OUTPUT"))
        runs, key = [], object()
        for it in outcome.items:
            if it.group != key:
                runs.append((it.group_label, []))
                key = it.group
            if it.point is not None:
                runs[-1][1].append(it.point)
        for label, pts in runs:
            if len(pts) < 2:
                continue
            g = QgsGeometry.fromPolylineXY([QgsPointXY(x, y) for x, y in pts])
            f = QgsFeature(fields)
            f.setGeometry(g)
            f.setAttributes([label, len(pts), g.length()])
            sink.addFeature(f)
        return {"OUTPUT": dest_id}
