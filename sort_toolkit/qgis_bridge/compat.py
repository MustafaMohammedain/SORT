# -*- coding: utf-8 -*-
"""Small helpers that keep one code base working on QGIS 3 (Qt5) and
QGIS 4 (Qt6)."""

import datetime
import math

from qgis.core import Qgis, QgsField, QgsVectorDataProvider, QgsWkbTypes
from qgis.PyQt import QtCore
from qgis.PyQt.QtCore import QDate, QDateTime, QTime

QVariant = getattr(QtCore, "QVariant", None)  # still present in PyQt6, but don't rely on it

QGIS_VERSION_INT = Qgis.QGIS_VERSION_INT

# --- field types -------------------------------------------------------------
if QGIS_VERSION_INT >= 33800:
    from qgis.PyQt.QtCore import QMetaType

    _FIELD_TYPES = {
        "int": QMetaType.Type.Int,
        "long": QMetaType.Type.LongLong,
        "double": QMetaType.Type.Double,
        "string": QMetaType.Type.QString,
    }
else:  # QGIS 3.34 / 3.36 (Qt5): QgsField still takes QVariant types
    _FIELD_TYPES = {
        "int": QVariant.Int,
        "long": QVariant.LongLong,
        "double": QVariant.Double,
        "string": QVariant.String,
    }


def make_field(name, kind, length=0):
    """QgsField of kind 'int', 'long', 'double' or 'string'."""
    return QgsField(name, _FIELD_TYPES[kind], "", length)


# --- geometry types ---------------------------------------------------------------
def geometry_kind(geom_or_wkb):
    """'point', 'line', 'polygon' or 'unknown' for a QgsGeometry or wkb type."""
    if hasattr(geom_or_wkb, "wkbType"):
        wkb = geom_or_wkb.wkbType()
    else:
        wkb = geom_or_wkb
    gt = QgsWkbTypes.geometryType(wkb)
    try:
        G = Qgis.GeometryType
        mapping = {G.Point: "point", G.Line: "line", G.Polygon: "polygon"}
    except AttributeError:  # QGIS < 3.30
        mapping = {QgsWkbTypes.GeometryType.PointGeometry: "point",
                   QgsWkbTypes.GeometryType.LineGeometry: "line",
                   QgsWkbTypes.GeometryType.PolygonGeometry: "polygon"}
    return mapping.get(gt, "unknown")


def wkb_line_type():
    try:
        return Qgis.WkbType.LineString
    except AttributeError:
        return QgsWkbTypes.Type.LineString


# --- provider capabilities ---------------------------------------------------------
def _cap(name):
    try:
        return getattr(Qgis.VectorProviderCapability, name)
    except AttributeError:
        return getattr(QgsVectorDataProvider, name)


def provider_can(layer, name):
    """True when the layer's provider has capability `name`
    (e.g. 'ChangeAttributeValues', 'AddAttributes')."""
    provider = layer.dataProvider()
    if provider is None:
        return False
    try:
        return bool(provider.capabilities() & _cap(name))
    except (AttributeError, TypeError):
        return False


# --- values ------------------------------------------------------------------------
def py_value(v):
    """Convert a QGIS attribute value into a plain Python value (None for NULL)."""
    if v is None:
        return None
    if QVariant is not None and isinstance(v, QVariant):
        if v.isNull():
            return None
        v = v.value()
        if v is None:
            return None
    if isinstance(v, QDateTime):
        return v.toPyDateTime() if v.isValid() else None
    if isinstance(v, QDate):
        return v.toPyDate() if v.isValid() else None
    if isinstance(v, QTime):
        return v.toPyTime() if v.isValid() else None
    if isinstance(v, float) and math.isnan(v):
        return None
    if isinstance(v, (bytes, bytearray)):
        return bytes(v).hex()
    if isinstance(v, (int, float, str, bool, datetime.date, datetime.time)):
        return v
    try:  # e.g. QByteArray, lists from arrays
        return str(v)
    except Exception:  # noqa: BLE001
        return None


def flag(enum_holder, scoped, name, fallback=None):
    """Return an enum member across QGIS versions.

    fallback: optional (enum_name, member) in the Qgis namespace, where newer
    QGIS versions moved many enums. When it exists it is preferred, because
    the matching API then expects the new type. Otherwise the old enum is
    used, scoped (Class.Enum.Member) or not (Class.Member).
    """
    if fallback is not None:
        try:
            return getattr(getattr(Qgis, fallback[0]), fallback[1])
        except AttributeError:
            pass
    try:
        return getattr(getattr(enum_holder, scoped), name)
    except AttributeError:
        return getattr(enum_holder, name)
