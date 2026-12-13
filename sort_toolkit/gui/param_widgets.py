# -*- coding: utf-8 -*-
"""Parameter form built from the criteria catalogue."""

from qgis.core import QgsCoordinateReferenceSystem, QgsMapLayerProxyModel
from qgis.gui import (
    QgsFieldComboBox,
    QgsFieldExpressionWidget,
    QgsMapLayerComboBox,
    QgsProjectionSelectionWidget,
)
from qgis.PyQt.QtCore import pyqtSignal
from qgis.PyQt.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDoubleSpinBox,
    QFormLayout,
    QHBoxLayout,
    QLineEdit,
    QPlainTextEdit,
    QSpinBox,
    QToolButton,
    QWidget,
)

from ..qgis_bridge.compat import flag
from ..translate import tr


def _layer_filter(name):
    return flag(QgsMapLayerProxyModel, "Filter", name, fallback=("LayerFilter", name))


class PointEdit(QWidget):
    """'x, y' text field with a pick-from-map button and a clear button."""

    changed = pyqtSignal()

    def __init__(self, pick_callback=None, parent=None):
        super().__init__(parent)
        lay = QHBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        self.edit = QLineEdit()
        self.edit.setPlaceholderText(tr("x, y (layer CRS)"))
        self.edit.editingFinished.connect(self.changed)
        lay.addWidget(self.edit)
        self.pick = QToolButton()
        self.pick.setText("⌖")
        self.pick.setToolTip(tr("Pick on the map"))
        lay.addWidget(self.pick)
        clear = QToolButton()
        clear.setText("✕")
        clear.setToolTip(tr("Clear"))
        clear.clicked.connect(lambda: (self.edit.clear(), self.changed.emit()))
        lay.addWidget(clear)
        if pick_callback:
            self.pick.clicked.connect(lambda: pick_callback(self.set_point))
        else:
            self.pick.setEnabled(False)

    def set_point(self, xy):
        if xy is None:
            self.edit.clear()
        else:
            self.edit.setText("%.6f, %.6f" % (xy[0], xy[1]))
        self.changed.emit()

    def value(self):
        text = self.edit.text().strip()
        if not text:
            return None
        try:
            parts = [float(s) for s in text.replace(";", ",").split(",")[:2]]
            return [parts[0], parts[1]]
        except (ValueError, IndexError):
            return None


ADVANCED_PARAM_NAMES = {
    "point_mode",
    "crs",
    "point_crs",
    "geodesic",
    "tolerance",
    "time_budget",
    "unlisted",
    "order",
}


class ParamForm(QWidget):
    """Widgets for one criterion's parameters (advanced params tucked under a toggle)."""

    changed = pyqtSignal()

    def __init__(self, params, layer=None, pick_callback=None, parent=None):
        super().__init__(parent)
        self.params = params
        self.widgets = {}

        from qgis.PyQt.QtCore import Qt
        from qgis.PyQt.QtWidgets import QPushButton, QVBoxLayout

        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(4)

        primary = [p for p in params if p["name"] not in ADVANCED_PARAM_NAMES]
        advanced = [p for p in params if p["name"] in ADVANCED_PARAM_NAMES]

        if primary:
            form = QFormLayout()
            form.setContentsMargins(0, 0, 0, 0)
            for p in primary:
                w = self._make(p, layer, pick_callback)
                self.widgets[p["name"]] = w
                if p["type"] == "bool":
                    form.addRow("", w)
                else:
                    form.addRow(tr(p["label"]), w)
            outer.addLayout(form)

        if advanced:
            toggle = QPushButton(tr("▸ More criterion options (%1)").replace("%1", str(len(advanced))))
            toggle.setFlat(True)
            toggle.setCheckable(True)
            toggle.setChecked(False)
            toggle.setCursor(Qt.CursorShape.PointingHandCursor)
            toggle.setStyleSheet("QPushButton { text-align: left; font-weight: 600; padding: 2px 0; }")
            outer.addWidget(toggle)

            adv_box = QWidget()
            aform = QFormLayout(adv_box)
            aform.setContentsMargins(0, 2, 0, 0)
            for p in advanced:
                w = self._make(p, layer, pick_callback)
                self.widgets[p["name"]] = w
                if p["type"] == "bool":
                    aform.addRow("", w)
                else:
                    aform.addRow(tr(p["label"]), w)
            adv_box.setVisible(False)
            outer.addWidget(adv_box)

            def _on_toggle(on, count=len(advanced)):
                adv_box.setVisible(on)
                arrow = "▾" if on else "▸"
                toggle.setText("%s %s" % (arrow, tr("More criterion options (%1)").replace("%1", str(count))))
            toggle.toggled.connect(_on_toggle)

    # -- widget factory -----------------------------------------------------------
    def _make(self, p, layer, pick_callback):
        t = p["type"]
        if t == "field":
            w = QgsFieldComboBox()
            w.setAllowEmptyFieldName(True)
            if layer is not None:
                w.setLayer(layer)
            w.fieldChanged.connect(lambda *_: self.changed.emit())
        elif t == "expression":
            w = QgsFieldExpressionWidget()
            if layer is not None:
                w.setLayer(layer)
            w.fieldChanged.connect(lambda *_: self.changed.emit())
        elif t == "enum":
            w = QComboBox()
            for value, label in p["options"]:
                w.addItem(tr(label), value)
            w.currentIndexChanged.connect(lambda *_: self.changed.emit())
        elif t == "int":
            w = QSpinBox()
            w.setRange(int(p.get("minimum", -2147483647)), int(p.get("maximum", 2147483647)))
            w.valueChanged.connect(lambda *_: self.changed.emit())
        elif t == "float":
            w = QDoubleSpinBox()
            w.setDecimals(3)
            w.setRange(float(p.get("minimum", -1e12)), float(p.get("maximum", 1e12)))
            w.valueChanged.connect(lambda *_: self.changed.emit())
        elif t == "bool":
            w = QCheckBox(tr(p["label"]))
            w.toggled.connect(lambda *_: self.changed.emit())
        elif t == "crs":
            w = QgsProjectionSelectionWidget()
            if hasattr(w, "setOptionVisible"):
                w.setOptionVisible(flag(QgsProjectionSelectionWidget, "CrsOption", "CrsNotSet"),
                                   True)
            if hasattr(w, "setNotSetText"):
                w.setNotSetText(tr("Layer CRS"))
            w.setCrs(QgsCoordinateReferenceSystem())
            w.crsChanged.connect(lambda *_: self.changed.emit())
        elif t in ("vector_layer", "line_layer", "raster_layer"):
            w = QgsMapLayerComboBox()
            w.setFilters(_layer_filter({"vector_layer": "VectorLayer", "line_layer": "LineLayer",
                                        "raster_layer": "RasterLayer"}[t]))
            w.setAllowEmptyLayer(True)
            w.layerChanged.connect(lambda *_: self.changed.emit())
        elif t == "point":
            w = PointEdit(pick_callback)
            w.changed.connect(self.changed)
        elif t == "text_list":
            w = QPlainTextEdit()
            w.setMaximumHeight(90)
            w.textChanged.connect(self.changed)
        else:
            w = QLineEdit()
            w.textChanged.connect(lambda *_: self.changed.emit())
        return w

    # -- values ---------------------------------------------------------------------
    def set_layer(self, layer):
        for p in self.params:
            w = self.widgets[p["name"]]
            if p["type"] in ("field", "expression"):
                w.setLayer(layer)

    def values(self):
        out = {}
        for p in self.params:
            w = self.widgets[p["name"]]
            t = p["type"]
            if t == "field":
                out[p["name"]] = w.currentField()
            elif t == "expression":
                out[p["name"]] = w.expression()
            elif t == "enum":
                out[p["name"]] = w.currentData()
            elif t in ("int", "float"):
                out[p["name"]] = w.value()
            elif t == "bool":
                out[p["name"]] = w.isChecked()
            elif t == "crs":
                crs = w.crs()
                out[p["name"]] = crs.authid() if crs.isValid() else ""
            elif t in ("vector_layer", "line_layer", "raster_layer"):
                layer = w.currentLayer()
                out[p["name"]] = layer.id() if layer is not None else ""
            elif t == "point":
                out[p["name"]] = w.value()
            elif t == "text_list":
                out[p["name"]] = [s.strip() for s in w.toPlainText().splitlines() if s.strip()]
            else:
                out[p["name"]] = w.text()
        return out

    def set_values(self, values):
        for p in self.params:
            name = p["name"]
            if name not in values:
                continue
            v = values[name]
            w = self.widgets[name]
            w.blockSignals(True)
            try:
                t = p["type"]
                if t == "field":
                    w.setField(v or "")
                elif t == "expression":
                    w.setExpression(v or "")
                elif t == "enum":
                    i = w.findData(v)
                    w.setCurrentIndex(max(0, i))
                elif t == "int":
                    w.setValue(int(v))
                elif t == "float":
                    w.setValue(float(v))
                elif t == "bool":
                    w.setChecked(bool(v))
                elif t == "crs":
                    w.setCrs(QgsCoordinateReferenceSystem(v) if v else QgsCoordinateReferenceSystem())
                elif t in ("vector_layer", "line_layer", "raster_layer"):
                    from ..qgis_bridge.keys import resolve_layer
                    layer = resolve_layer(v) if v else None
                    w.setLayer(layer)
                elif t == "point":
                    w.blockSignals(False)
                    w.edit.setText("" if not v else "%.6f, %.6f" % (v[0], v[1]))
                elif t == "text_list":
                    w.setPlainText("\n".join(v or []))
                else:
                    w.setText(str(v))
            finally:
                w.blockSignals(False)
