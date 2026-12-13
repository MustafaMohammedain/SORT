# -*- coding: utf-8 -*-
"""Parameter editors for SORT Desktop (one form per criterion)."""

import os

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDoubleSpinBox,
    QFileDialog,
    QFormLayout,
    QHBoxLayout,
    QInputDialog,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QPlainTextEdit,
    QSizePolicy,
    QSpinBox,
    QToolButton,
    QWidget,
)

from . import expressions
from .data import RASTER_FILTER, VECTOR_FILTER, DataError, list_layers, make_ref, parse_ref


def browse_vector(parent, start_dir="", title="Choose a vector file"):
    """Ask for a file, then a layer if it has several. Returns a ref or ''."""
    path, _ = QFileDialog.getOpenFileName(parent, title, start_dir, VECTOR_FILTER)
    if not path:
        return ""
    try:
        layers = list_layers(path)
    except DataError as e:
        from PySide6.QtWidgets import QMessageBox
        QMessageBox.warning(parent, "SORT", str(e))
        return ""
    if len(layers) > 1:
        names = ["%s  (%s)" % (n, t) for n, t in layers]
        choice, ok = QInputDialog.getItem(parent, "Choose a layer", "Layer", names, 0, False)
        if not ok:
            return ""
        return make_ref(path, layers[names.index(choice)][0])
    return make_ref(path, None)


def ref_label(ref):
    path, layer = parse_ref(ref)
    base = os.path.basename(path)
    return "%s ▸ %s" % (base, layer) if layer else base


class ExpressionEdit(QWidget):
    """Line edit with live validation against the layer's fields."""
    changed = Signal()

    def __init__(self, fields_getter, placeholder="", parent=None):
        super().__init__(parent)
        self._fields = fields_getter
        lay = QHBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        self.edit = QLineEdit()
        self.edit.setPlaceholderText(placeholder or 'e.g. "block" || \'-\' || lpad("plot", 3, \'0\')')
        self.edit.setClearButtonEnabled(True)
        self.state = QLabel()
        self.state.setFixedWidth(18)
        lay.addWidget(self.edit, 1)
        lay.addWidget(self.state)
        self.edit.textChanged.connect(self._validate)
        self.edit.textChanged.connect(self.changed)
        self._validate()

    def _validate(self):
        text = self.edit.text().strip()
        if not text:
            self.state.setText("")
            self.edit.setToolTip(_EXPR_HELP)
            return
        err = expressions.validate(text, self._fields())
        self.state.setText("⚠" if err else "✓")
        self.state.setStyleSheet("color:#c0392b;" if err else "color:#1b7f79;")
        self.edit.setToolTip(err or _EXPR_HELP)

    def text(self):
        return self.edit.text().strip()

    def setText(self, text):  # noqa: N802 (Qt style)
        self.edit.setText(text or "")


_EXPR_HELP = ("QGIS-style expression: \"field\", 'text', + - * / || , = <> < >, AND OR NOT,\n"
              "IS NULL, IN (...), LIKE, CASE WHEN ... THEN ... ELSE ... END,\n"
              "$id $area $length $perimeter $x $y, and functions such as upper, lower,\n"
              "substr, left, right, concat, coalesce, if, round, to_int, regexp_substr.")


class CheckList(QListWidget):
    """Compact multi-select list of field names."""
    changed = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMaximumHeight(96)
        self.itemChanged.connect(lambda _i: self.changed.emit())

    def set_items(self, names, checked=()):
        self.blockSignals(True)
        self.clear()
        for n in names:
            it = QListWidgetItem(n)
            it.setFlags(it.flags() | Qt.ItemFlag.ItemIsUserCheckable)
            it.setCheckState(Qt.CheckState.Checked if n in checked else Qt.CheckState.Unchecked)
            self.addItem(it)
        self.blockSignals(False)

    def checked(self):
        return [self.item(i).text() for i in range(self.count())
                if self.item(i).checkState() == Qt.CheckState.Checked]

    def set_checked(self, names):
        self.blockSignals(True)
        present = {self.item(i).text() for i in range(self.count())}
        for n in names:
            if n not in present:
                it = QListWidgetItem(n)
                it.setFlags(it.flags() | Qt.ItemFlag.ItemIsUserCheckable)
                self.addItem(it)
        for i in range(self.count()):
            it = self.item(i)
            it.setCheckState(Qt.CheckState.Checked if it.text() in names else Qt.CheckState.Unchecked)
        self.blockSignals(False)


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
    """Editors for one criterion's parameters (see core/criteria.py).

    Splits rarely-changed parameters (representative point, CRS override,
    geodesic mode, band tolerance, etc.) into a collapsible 'More options'
    section so the primary form stays calm and scannable.
    """
    changed = Signal()

    def __init__(self, params, context, parent=None, split_advanced=True):
        """context: object with fields(), field_values(expr), layer_refs(kind),
        last_dir(), pick_point(callback)."""
        super().__init__(parent)
        self.params = params
        self.ctx = context
        self.widgets = {}

        from PySide6.QtWidgets import QPushButton, QVBoxLayout
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(6)

        primary = [p for p in params if not split_advanced or p["name"] not in ADVANCED_PARAM_NAMES]
        advanced = [p for p in params if split_advanced and p["name"] in ADVANCED_PARAM_NAMES]

        if primary:
            form = QFormLayout()
            form.setContentsMargins(0, 0, 0, 0)
            form.setFieldGrowthPolicy(QFormLayout.FieldGrowthPolicy.AllNonFixedFieldsGrow)
            for p in primary:
                w = self._make(p)
                self.widgets[p["name"]] = w
                if p["type"] == "bool":
                    form.addRow("", w)
                else:
                    form.addRow(p["label"], w)
            outer.addLayout(form)

        self._adv_toggle = None
        self._adv_box = None
        if advanced:
            self._adv_toggle = QPushButton("+  More criterion options (%d)" % len(advanced))
            self._adv_toggle.setProperty("role", "link")
            self._adv_toggle.setCursor(Qt.CursorShape.PointingHandCursor)
            self._adv_toggle.setCheckable(True)
            self._adv_toggle.setChecked(False)
            outer.addWidget(self._adv_toggle, 0, Qt.AlignmentFlag.AlignLeft)

            self._adv_box = QWidget()
            aform = QFormLayout(self._adv_box)
            aform.setContentsMargins(0, 4, 0, 0)
            aform.setFieldGrowthPolicy(QFormLayout.FieldGrowthPolicy.AllNonFixedFieldsGrow)
            for p in advanced:
                w = self._make(p)
                self.widgets[p["name"]] = w
                if p["type"] == "bool":
                    aform.addRow("", w)
                else:
                    aform.addRow(p["label"], w)
            self._adv_box.setVisible(False)
            outer.addWidget(self._adv_box)

            def _toggle(on, count=len(advanced)):
                self._adv_box.setVisible(on)
                self._adv_toggle.setText(("%s  More criterion options (%d)" % ("−" if on else "+", count)))
            self._adv_toggle.toggled.connect(_toggle)

    # -- widget factory ---------------------------------------------------------
    def _make(self, p):
        t = p["type"]
        if t == "field":
            w = QComboBox()
            w.addItem("", "")
            for name in self.ctx.fields():
                w.addItem(name, name)
            w.currentIndexChanged.connect(self.changed)
            return w
        if t == "expression":
            w = ExpressionEdit(self.ctx.fields)
            w.changed.connect(self.changed)
            return w
        if t == "enum":
            w = QComboBox()
            for value, label in p["options"]:
                w.addItem(label, value)
            w.currentIndexChanged.connect(self.changed)
            return w
        if t == "int":
            w = QSpinBox()
            lo, hi = p.get("minimum"), p.get("maximum")
            w.setRange(int(lo) if lo is not None else -2 ** 31,
                       int(hi) if hi is not None else 2 ** 31 - 1)
            w.valueChanged.connect(self.changed)
            return w
        if t == "float":
            w = QDoubleSpinBox()
            w.setDecimals(3)
            w.setRange(p.get("minimum") if p.get("minimum") is not None else -1e12,
                       p.get("maximum") if p.get("maximum") is not None else 1e12)
            w.valueChanged.connect(self.changed)
            return w
        if t == "bool":
            w = QCheckBox(p["label"])
            w.toggled.connect(self.changed)
            return w
        if t == "crs":
            w = QLineEdit()
            w.setPlaceholderText("e.g. EPSG:4326 (empty = layer CRS)")
            w.setClearButtonEnabled(True)
            w.textChanged.connect(self.changed)
            return w
        if t == "point":
            box = QWidget()
            lay = QHBoxLayout(box)
            lay.setContentsMargins(0, 0, 0, 0)
            edit = QLineEdit()
            edit.setPlaceholderText("x, y (empty = automatic)")
            edit.setClearButtonEnabled(True)
            pick = QToolButton()
            pick.setText("Pick")
            pick.setToolTip("Click a point on the map preview")
            pick.clicked.connect(lambda: self.ctx.pick_point(
                lambda x, y: edit.setText("%.3f, %.3f" % (x, y))))
            lay.addWidget(edit, 1)
            lay.addWidget(pick)
            edit.textChanged.connect(self.changed)
            box.edit = edit
            return box
        if t == "text_list":
            box = QWidget()
            lay = QHBoxLayout(box)
            lay.setContentsMargins(0, 0, 0, 0)
            edit = QPlainTextEdit()
            edit.setPlaceholderText("Critical\nHigh\nMedium\nLow")
            edit.setFixedHeight(84)
            fill = QToolButton()
            fill.setText("Fill")
            fill.setToolTip("Fill with the distinct values of the field or expression above")
            fill.clicked.connect(lambda: self._fill_values(edit))
            lay.addWidget(edit, 1)
            lay.addWidget(fill, 0, Qt.AlignmentFlag.AlignTop)
            edit.textChanged.connect(self.changed)
            box.edit = edit
            return box
        if t in ("layers", "vector_layer", "line_layer", "raster_layer"):
            box = QWidget()
            lay = QHBoxLayout(box)
            lay.setContentsMargins(0, 0, 0, 0)
            combo = QComboBox()
            combo.setEditable(False)
            combo.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
            combo.setMinimumContentsLength(12)
            combo.addItem("", "")
            if t != "raster_layer":
                for ref in self.ctx.layer_refs("line" if t == "line_layer" else None):
                    combo.addItem(ref_label(ref), ref)
            browse = QToolButton()
            browse.setText("…")
            browse.setToolTip("Choose a file")
            browse.clicked.connect(lambda: self._browse_layer(combo, t))
            lay.addWidget(combo, 1)
            lay.addWidget(browse)
            combo.currentIndexChanged.connect(self.changed)
            box.combo = combo
            return box
        w = QLineEdit()
        w.textChanged.connect(self.changed)
        return w

    def _browse_layer(self, combo, t):
        if t == "raster_layer":
            path, _ = QFileDialog.getOpenFileName(self, "Choose a raster", self.ctx.last_dir(),
                                                  RASTER_FILTER)
            ref = path
        else:
            ref = browse_vector(self, self.ctx.last_dir(), "Choose the reference layer")
        if ref:
            self._set_combo_ref(combo, ref)

    @staticmethod
    def _set_combo_ref(combo, ref):
        i = combo.findData(ref)
        if i < 0:
            combo.addItem(ref_label(ref), ref)
            i = combo.count() - 1
        combo.setCurrentIndex(i)

    def _fill_values(self, edit):
        source = None
        for p in self.params:
            if p["type"] in ("expression", "field"):
                source = self._get(p)
        values = self.ctx.field_values(source or "")
        if values is None:
            return
        edit.setPlainText("\n".join(values))

    # -- values ------------------------------------------------------------------
    def _get(self, p):
        w = self.widgets[p["name"]]
        t = p["type"]
        if t in ("field", "enum"):
            return w.currentData() or ""
        if t == "expression":
            return w.text()
        if t == "int":
            return w.value()
        if t == "float":
            return w.value()
        if t == "bool":
            return w.isChecked()
        if t == "crs":
            return w.text().strip()
        if t == "point":
            text = w.edit.text().strip()
            if not text:
                return None
            try:
                xy = [float(s) for s in text.replace(";", ",").split(",")[:2]]
                return [xy[0], xy[1]] if len(xy) == 2 else None
            except ValueError:
                return None
        if t == "text_list":
            return [s.strip() for s in w.edit.toPlainText().splitlines() if s.strip()]
        if t in ("layers", "vector_layer", "line_layer", "raster_layer"):
            return w.combo.currentData() or ""
        return w.text()

    def values(self):
        return {p["name"]: self._get(p) for p in self.params}

    def set_values(self, values):
        for p in self.params:
            if p["name"] not in values:
                continue
            v = values[p["name"]]
            w = self.widgets[p["name"]]
            t = p["type"]
            w.blockSignals(True)
            try:
                if t in ("field", "enum"):
                    i = w.findData(v or "")
                    if i < 0 and t == "field" and v:
                        w.addItem("%s (missing)" % v, v)
                        i = w.count() - 1
                    w.setCurrentIndex(max(0, i))
                elif t == "expression":
                    w.edit.blockSignals(True)
                    w.setText(v or "")
                    w.edit.blockSignals(False)
                    w._validate()
                elif t in ("int", "float"):
                    w.setValue(v if v is not None else 0)
                elif t == "bool":
                    w.setChecked(bool(v))
                elif t == "crs":
                    w.setText(v or "")
                elif t == "point":
                    w.edit.blockSignals(True)
                    w.edit.setText("" if not v else "%s, %s" % (v[0], v[1]))
                    w.edit.blockSignals(False)
                elif t == "text_list":
                    w.edit.blockSignals(True)
                    w.edit.setPlainText("\n".join(v or []))
                    w.edit.blockSignals(False)
                elif t in ("layers", "vector_layer", "line_layer", "raster_layer"):
                    w.combo.blockSignals(True)
                    if v:
                        self._set_combo_ref(w.combo, v)
                    else:
                        w.combo.setCurrentIndex(0)
                    w.combo.blockSignals(False)
            finally:
                w.blockSignals(False)
