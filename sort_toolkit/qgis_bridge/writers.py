# -*- coding: utf-8 -*-
"""Write SORT results: in place (undoable), as a new sorted layer, to a file,
or as a sequence path."""

from qgis.core import (
    QgsFeature,
    QgsFeatureRequest,
    QgsField,
    QgsFields,
    QgsGeometry,
    QgsLineSymbol,
    QgsMarkerLineSymbolLayer,
    QgsMarkerSymbol,
    QgsMessageLog,
    QgsPointXY,
    QgsProject,
    QgsSingleSymbolRenderer,
    QgsVectorFileWriter,
    QgsVectorLayer,
    QgsWkbTypes,
)

from .compat import flag, make_field, provider_can


class WriteError(Exception):
    pass


LARGE_UNDO = 10000  # above this, warn that QGIS undo/rollback of the edits is slow


# ----------------------------------------------------------------------------
# which fields to write
# ----------------------------------------------------------------------------
def output_field_plan(spec, outcome):
    """List of (name, kind, getter) describing the fields SORT writes."""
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
        if isinstance(v, bool):
            return "long"
        if isinstance(v, int):
            return "long"
        if isinstance(v, float):
            return "double"
        return "string"
    return "double"


def _cast(field, value):
    if value is None:
        return None
    try:
        return field.convertCompatible(value)
    except (ValueError, TypeError):
        return None


def _is_shapefile(layer):
    try:
        return "shapefile" in (layer.dataProvider().storageType() or "").lower()
    except Exception:  # noqa: BLE001
        return False


# ----------------------------------------------------------------------------
# in place
# ----------------------------------------------------------------------------
def write_in_place(layer, spec, outcome, commit=False, direct=False):
    """Write order fields into `layer`.

    Default: one undo command in the edit buffer; the layer stays in edit
    mode so the user can review, undo (Ctrl+Z) or save. If the layer was
    already being edited, pending edits are left untouched.
    commit=True saves at the end (only if SORT started the edit session).
    direct=True writes straight to the data source (fast, no undo).
    Returns a short message.
    """
    plan = output_field_plan(spec, outcome)
    if _is_shapefile(layer):
        long_names = [n for n, _, _ in plan if len(n) > 10]
        if long_names:
            raise WriteError("Shapefile field names are limited to 10 characters: %s"
                             % ", ".join(long_names))
    if not provider_can(layer, "ChangeAttributeValues"):
        raise WriteError("This layer cannot be edited (read-only data source). "
                         "Use 'New sorted layer' instead.")
    missing = [(n, k) for n, k, _ in plan if layer.fields().indexOf(n) < 0]
    if missing and not provider_can(layer, "AddAttributes"):
        raise WriteError("This data source cannot add fields (%s)."
                         % ", ".join(n for n, _ in missing))
    if direct:
        return _write_direct(layer, plan, outcome, missing)

    was_editing = layer.isEditable()
    if not was_editing and not layer.startEditing():
        raise WriteError("Could not start editing the layer.")
    layer.beginEditCommand("SORT: write order")
    try:
        for name, kind in missing:
            if not layer.addAttribute(make_field(name, kind, 254 if kind == "string" else 0)):
                raise WriteError("Could not add field '%s'." % name)
        fields = layer.fields()
        targets = [(fields.indexOf(n), fields.field(fields.indexOf(n)), get) for n, _, get in plan]
        for it in outcome.items:
            changes = {idx: _cast(fld, get(it)) for idx, fld, get in targets}
            layer.changeAttributeValues(it.fid, changes)
        layer.endEditCommand()
    except Exception:
        layer.destroyEditCommand()
        if not was_editing:
            layer.rollBack()
        raise
    if commit and not was_editing:
        if not layer.commitChanges():
            errors = "; ".join(layer.commitErrors())
            raise WriteError("Saving failed: %s (edits kept in the edit buffer)" % errors)
        return "Saved %d features." % len(outcome.items)
    layer.triggerRepaint()
    msg = ("Wrote %d features as one undo step. Review the result, then save the layer "
           "edits (or press Ctrl+Z to undo)." % len(outcome.items))
    if len(outcome.items) > LARGE_UNDO:
        # measured on QGIS 3.34: undo/rollback time grows with the square of the number
        # of changed features (about 4 s for 10 000), while writing stays fast
        msg += (" Note: undoing or discarding this many edits can take a long time in QGIS; "
                "for large layers prefer 'Save edits immediately' or a new sorted layer.")
    return msg


def _write_direct(layer, plan, outcome, missing):
    provider = layer.dataProvider()
    if layer.isEditable():
        raise WriteError("Direct write is not possible while the layer is in edit mode. "
                         "Save or discard your edits first.")
    if missing:
        if not provider.addAttributes([make_field(n, k, 254 if k == "string" else 0)
                                       for n, k in missing]):
            raise WriteError("Could not add fields to the data source.")
        layer.updateFields()
    fields = layer.fields()
    targets = [(fields.indexOf(n), fields.field(fields.indexOf(n)), get) for n, _, get in plan]
    batch = {}
    for it in outcome.items:
        batch[it.fid] = {idx: _cast(fld, get(it)) for idx, fld, get in targets}
        if len(batch) >= 5000:
            if not provider.changeAttributeValues(batch):
                raise WriteError("Writing to the data source failed.")
            batch = {}
    if batch and not provider.changeAttributeValues(batch):
        raise WriteError("Writing to the data source failed.")
    layer.triggerRepaint()
    return "Wrote %d features directly to the data source (no undo)." % len(outcome.items)


# ----------------------------------------------------------------------------
# new sorted layer
# ----------------------------------------------------------------------------
def output_fields(source_fields, plan, keep_fid_field="orig_fid"):
    """Source fields without the names SORT writes, plus SORT's fields."""
    names = {n for n, _, _ in plan}
    if keep_fid_field:
        names.add(keep_fid_field)
    out = QgsFields()
    keep_idx = []
    for i in range(source_fields.count()):
        f = source_fields.at(i)
        if f.name() in names:
            continue
        out.append(QgsField(f))
        keep_idx.append(i)
    if keep_fid_field:
        out.append(make_field(keep_fid_field, "long"))
    for n, k, _ in plan:
        out.append(make_field(n, k, 254 if k == "string" else 0))
    return out, keep_idx


def sorted_features(finput, spec, outcome, keep_fid_field="orig_fid", feedback=None):
    """Yield (fields, feature) in sorted order for a new layer or sink."""
    plan = output_field_plan(spec, outcome)
    fields, keep_idx = output_fields(finput.fields, plan, keep_fid_field)
    wanted = outcome.fids_in_order
    by_fid = {}
    request = QgsFeatureRequest().setFilterFids(wanted)
    for f in finput.source.getFeatures(request):
        by_fid[f.id()] = f
    n_keep = len(keep_idx)
    total = max(1, len(outcome.items))
    for i, it in enumerate(outcome.items):
        if feedback is not None and i % 1000 == 0:
            if feedback.isCanceled():
                return
            feedback.setProgress(100.0 * i / total)
        src = by_fid.get(it.fid)
        if src is None:
            continue
        out = QgsFeature(fields)
        out.setGeometry(src.geometry())
        attrs = [src.attribute(j) for j in keep_idx]
        if keep_fid_field:
            attrs.append(it.fid)
        for k, (_, _, get) in enumerate(plan):
            fld = fields.at(n_keep + (1 if keep_fid_field else 0) + k)
            attrs.append(_cast(fld, get(it)))
        out.setAttributes(attrs)
        yield fields, out


def create_sorted_layer(finput, spec, outcome, name=None, keep_fid_field="orig_fid"):
    """Memory layer with features physically in sorted order."""
    plan = output_field_plan(spec, outcome)
    fields, _ = output_fields(finput.fields, plan, keep_fid_field)
    wkb = QgsWkbTypes.displayString(finput.wkb_type) or "None"
    uri = "%s?crs=%s" % (wkb, finput.crs.authid() or "")
    layer = QgsVectorLayer(uri, name or ("%s (sorted)" % finput.name), "memory")
    if not finput.crs.authid():
        layer.setCrs(finput.crs)
    pr = layer.dataProvider()
    pr.addAttributes(fields.toList())
    layer.updateFields()
    batch = []
    for _, feat in sorted_features(finput, spec, outcome, keep_fid_field):
        batch.append(feat)
        if len(batch) >= 5000:
            pr.addFeatures(batch)
            batch = []
    if batch:
        pr.addFeatures(batch)
    layer.updateExtents()
    return layer


def save_layer(layer, path, driver=None):
    """Save a layer to a file (format from the extension unless given)."""
    if driver is None:
        driver = QgsVectorFileWriter.driverForExtension(path.rsplit(".", 1)[-1]) or "GPKG"
    options = QgsVectorFileWriter.SaveVectorOptions()
    options.driverName = driver
    options.fileEncoding = "UTF-8"
    result = QgsVectorFileWriter.writeAsVectorFormatV3(
        layer, path, QgsProject.instance().transformContext(), options)
    error = result[0]
    message = result[1] if len(result) > 1 else ""
    if error != flag(QgsVectorFileWriter, "WriterError", "NoError"):
        raise WriteError("Could not save %s: %s" % (path, message))
    return path


# ----------------------------------------------------------------------------
# sequence path
# ----------------------------------------------------------------------------
def sequence_path_layer(outcome, crs, name="SORT sequence path", per_group=True):
    """Line layer joining the items' representative points in order."""
    layer = QgsVectorLayer("LineString?crs=%s" % (crs.authid() or ""), name, "memory")
    if not crs.authid():
        layer.setCrs(crs)
    pr = layer.dataProvider()
    pr.addAttributes([make_field("group", "string", 254), make_field("n_points", "long"),
                      make_field("length", "double")])
    layer.updateFields()
    runs = []
    if per_group:
        current_key = object()
        for it in outcome.items:
            if it.group != current_key:
                runs.append((it.group_label, []))
                current_key = it.group
            if it.point is not None:
                runs[-1][1].append(it.point)
    else:
        runs.append(("", [it.point for it in outcome.items if it.point is not None]))
    feats = []
    for label, pts in runs:
        if len(pts) < 2:
            continue
        g = QgsGeometry.fromPolylineXY([QgsPointXY(x, y) for x, y in pts])
        f = QgsFeature(layer.fields())
        f.setGeometry(g)
        f.setAttributes([label, len(pts), g.length()])
        feats.append(f)
    pr.addFeatures(feats)
    layer.updateExtents()
    style_sequence_path(layer)
    return layer


def style_sequence_path(layer):
    """Line with arrowheads showing the direction of the order."""
    try:
        symbol = QgsLineSymbol.createSimple({"color": "230,85,13", "width": "0.6"})
        arrow = QgsMarkerSymbol.createSimple({"name": "filled_arrowhead", "color": "230,85,13",
                                              "size": "2.6", "outline_style": "no"})
        marker_line = QgsMarkerLineSymbolLayer()
        marker_line.setSubSymbol(arrow)
        try:
            from qgis.core import Qgis
            marker_line.setPlacements(Qgis.MarkerLinePlacement.SegmentCenter)
        except AttributeError:  # older API
            marker_line.setPlacement(QgsMarkerLineSymbolLayer.Placement.SegmentCenter)
        marker_line.setRotateSymbols(True)
        symbol.appendSymbolLayer(marker_line)
        layer.setRenderer(QgsSingleSymbolRenderer(symbol))
    except Exception as exc:  # noqa: BLE001 - styling is cosmetic, never fail the run for it
        QgsMessageLog.logMessage("Could not style sequence path: %s" % exc, "SORT")
