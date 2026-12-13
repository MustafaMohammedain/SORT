# -*- coding: utf-8 -*-
"""SORT dock panel."""

import functools
import json
import traceback

from qgis.core import (
    Qgis,
    QgsCoordinateTransform,
    QgsMapLayerProxyModel,
    QgsMessageLog,
    QgsProject,
    QgsSettings,
    QgsVectorLayer,
)
from qgis.gui import (
    QgsCheckableComboBox,
    QgsCollapsibleGroupBox,
    QgsDockWidget,
    QgsFieldExpressionWidget,
    QgsFileWidget,
    QgsMapLayerComboBox,
    QgsMapToolEmitPoint,
)
from qgis.PyQt.QtCore import QCoreApplication, Qt
from qgis.PyQt.QtWidgets import (
    QAbstractItemView,
    QApplication,
    QCheckBox,
    QComboBox,
    QFormLayout,
    QGridLayout,
    QHBoxLayout,
    QInputDialog,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QMessageBox,
    QProgressBar,
    QPushButton,
    QScrollArea,
    QSpinBox,
    QToolButton,
    QVBoxLayout,
    QWidget,
)

from .. import icons
from ..core import criteria as C
from ..core import numbering
from ..core import spec as S
from ..core.engine import CancelledError
from ..qgis_bridge import layer_actions, writers
from ..qgis_bridge.compat import flag
from ..qgis_bridge.keys import FeatureInput, SortSetupError
from ..qgis_bridge.runner import run_sort
from ..translate import tr
from . import presets
from .param_widgets import ParamForm
from .preview import OrderPreview

SETTINGS_KEY = "sort_toolkit/last_spec"
LOCALES = ["", "en", "fr", "de", "es", "it", "pt", "nl", "sv", "tr"]


class _Feedback:
    """Progress + cancel for runs on the main thread."""

    def __init__(self, bar):
        self.bar = bar
        self.cancelled = False

    def isCanceled(self):  # noqa: N802 (QgsFeedback-style name)
        QCoreApplication.processEvents()
        return self.cancelled

    def setProgress(self, pct):  # noqa: N802
        self.bar.setValue(int(pct))


def _guard(method):
    """Report unexpected errors in a slot instead of letting them escape."""
    @functools.wraps(method)
    def wrapper(self, *args, **kwargs):
        try:
            return method(self, *args, **kwargs)
        except Exception as e:  # noqa: BLE001
            QgsMessageLog.logMessage(traceback.format_exc(), "SORT")
            self._message(tr("Unexpected error: %1 (details in the SORT log panel)")
                          .replace("%1", str(e)), "critical")
            return None
    return wrapper


def _group(title, collapsed=False):
    box = QgsCollapsibleGroupBox(title)
    box.setCollapsed(collapsed)
    return box


class SortDock(QgsDockWidget):
    def __init__(self, iface, parent=None):
        super().__init__(tr("SORT – feature ordering"), parent)
        self.setObjectName("SortToolkitDock")
        self.iface = iface
        self.canvas = iface.mapCanvas()
        self.levels = []
        self._editing_level = -1
        self._loading = False
        self.param_form = None
        self.preview = None
        self.last_outcome = None
        self.feedback = None
        self._pick_tool = None
        self._previous_tool = None
        self._build()
        self._restore()

    # ================================================================== UI
    def _build(self):
        outer = QWidget()
        outer_lay = QVBoxLayout(outer)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        body = QWidget()
        lay = QVBoxLayout(body)
        scroll.setWidget(body)
        outer_lay.addWidget(scroll)
        self.setWidget(outer)

        # --- layer
        box = _group(tr("Layer"))
        form = QFormLayout(box)
        self.layer_combo = QgsMapLayerComboBox()
        self.layer_combo.setFilters(flag(QgsMapLayerProxyModel, "Filter", "VectorLayer",
                                         fallback=("LayerFilter", "VectorLayer")))
        self.layer_combo.layerChanged.connect(self._layer_changed)
        form.addRow(tr("Input layer"), self.layer_combo)
        self.selected_only = QCheckBox(tr("Selected features only"))
        form.addRow("", self.selected_only)
        self.layer_info = QLabel()
        self.layer_info.setWordWrap(True)
        form.addRow("", self.layer_info)
        lay.addWidget(box)

        # --- quick sort + levels
        box = _group(tr("Sort by"))
        vl = QVBoxLayout(box)

        # Everyday Quick Sort pill row (matches SORT Desktop)
        qrow = QHBoxLayout()
        qrow.setSpacing(4)
        self._quick_btns = {}
        for key, label, tip in (
            ("en", tr("East / North"), tr("Sort West→East, South→North, or by height (Z)")),
            ("field", tr("Field"), tr("Sort by any column in the attribute table")),
            ("reading", tr("Grid"), tr("Number in rows or columns (reading / zig-zag order)")),
            ("size", tr("Size"), tr("Biggest or smallest features first (area, length)")),
            ("more", tr("Advanced"), tr("Show all 21 sort methods, multi-level stack & NULL/text rules")),
        ):
            qb = QToolButton()
            qb.setText(label)
            qb.setToolTip(tip)
            qb.setCheckable(True)
            qb.clicked.connect(lambda _chk=False, k=key: self._quick_sort(k))
            self._quick_btns[key] = qb
            qrow.addWidget(qb, 1)
        vl.addLayout(qrow)

        # Collapsible multi-level stack (hidden in Simple mode unless > 1 level)
        self.levels_stack_box = _group(tr("Sort levels (1 level)"), collapsed=True)
        sl = QVBoxLayout(self.levels_stack_box)
        self.level_list = QListWidget()
        self.level_list.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.level_list.setMaximumHeight(96)
        self.level_list.currentRowChanged.connect(self._select_level)
        sl.addWidget(self.level_list)
        row = QHBoxLayout()
        for text, tip, slot in (("+", tr("Add level"), self._add_level),
                                ("−", tr("Remove level"), self._remove_level),
                                ("▲", tr("Move up"), lambda: self._move_level(-1)),
                                ("▼", tr("Move down"), lambda: self._move_level(1)),
                                ("⧉", tr("Duplicate level"), self._duplicate_level)):
            b = QToolButton()
            b.setText(text)
            b.setToolTip(tip)
            b.clicked.connect(slot)
            row.addWidget(b)
        row.addStretch(1)
        sl.addLayout(row)
        vl.addWidget(self.levels_stack_box)

        editor = QWidget()
        ed = QFormLayout(editor)
        ed.setContentsMargins(0, 4, 0, 0)
        self.family_label = QLabel(tr("Category"))
        self.family_combo = QComboBox()
        for key, label in C.FAMILIES:
            self.family_combo.addItem(tr(label), key)
        self.family_combo.currentIndexChanged.connect(self._family_changed)
        ed.addRow(self.family_label, self.family_combo)
        self.criterion_label = QLabel(tr("Method"))
        self.criterion_combo = QComboBox()
        self.criterion_combo.currentIndexChanged.connect(self._criterion_changed)
        ed.addRow(self.criterion_label, self.criterion_combo)
        self.help_label = QLabel()
        self.help_label.setWordWrap(True)
        self.help_label.setStyleSheet("color: palette(mid);")
        ed.addRow("", self.help_label)
        self.param_host = QWidget()
        self.param_host_lay = QVBoxLayout(self.param_host)
        self.param_host_lay.setContentsMargins(0, 0, 0, 0)
        ed.addRow(self.param_host)
        self.direction_combo = QComboBox()
        self.direction_combo.addItem(tr("Ascending (A→Z, 1→9, W→E)"), False)
        self.direction_combo.addItem(tr("Descending (Z→A, 9→1, E→W)"), True)
        self.direction_combo.currentIndexChanged.connect(self._editor_changed)
        ed.addRow(tr("Order"), self.direction_combo)
        vl.addWidget(editor)

        # Collapsible NULL & Text order options (shown in Advanced mode)
        self.null_text_box = _group(tr("NULL & Text order"), collapsed=True)
        ntf = QFormLayout(self.null_text_box)
        self.nulls_combo = QComboBox()
        self.nulls_combo.addItem(tr("NULLs last"), False)
        self.nulls_combo.addItem(tr("NULLs first"), True)
        self.nulls_combo.currentIndexChanged.connect(self._editor_changed)
        ntf.addRow(tr("Empty values"), self.nulls_combo)
        self.text_mode_combo = QComboBox()
        for key, label in C.TEXT_MODE_OPTIONS:
            self.text_mode_combo.addItem(tr(label), key)
        self.text_mode_combo.currentIndexChanged.connect(self._editor_changed)
        self.text_mode_label = QLabel(tr("Text order"))
        ntf.addRow(self.text_mode_label, self.text_mode_combo)
        self.locale_combo = QComboBox()
        self.locale_combo.setEditable(True)
        for code in LOCALES:
            self.locale_combo.addItem(code or tr("QGIS language"), code)
        self.locale_combo.currentIndexChanged.connect(self._editor_changed)
        self.locale_combo.editTextChanged.connect(self._editor_changed)
        self.locale_label = QLabel(tr("Language"))
        ntf.addRow(self.locale_label, self.locale_combo)
        vl.addWidget(self.null_text_box)
        lay.addWidget(box)

        # Start in calm Simple mode (Advanced widgets shown when clicking Advanced or multi-level)
        self._set_advanced_visible(False)

        # --- partition
        self.group_box = _group(tr("Group by — Off"), collapsed=True)
        form = QFormLayout(self.group_box)
        self.partition_fields = QgsCheckableComboBox()
        self.partition_fields.checkedItemsChanged.connect(self._numbering_changed)
        form.addRow(tr("Fields"), self.partition_fields)
        self.partition_expr = QgsFieldExpressionWidget()
        self.partition_expr.fieldChanged.connect(lambda *_: self._numbering_changed())
        form.addRow(tr("or expression"), self.partition_expr)
        self.partition_order = QComboBox()
        for key, label in C.PARTITION_ORDERS:
            self.partition_order.addItem(tr(label), key)
        form.addRow(tr("Group order"), self.partition_order)
        lay.addWidget(self.group_box)

        # --- numbering (compact order field + collapsible advanced options)
        num_outer = _group(tr("Numbering"))
        num_vl = QVBoxLayout(num_outer)
        nf = QFormLayout()
        self.field_name = QLineEdit("sort_order")
        self.field_name.textChanged.connect(self._numbering_changed)
        nf.addRow(tr("Order field"), self.field_name)
        num_vl.addLayout(nf)

        self.num_adv_box = _group(tr("Advanced numbering & ID template — 1, 2, 3…"), collapsed=True)
        grid = QGridLayout(self.num_adv_box)
        self.mode_combo = QComboBox()
        for key, label in C.RANK_MODES:
            self.mode_combo.addItem(tr(label), key)
        self.mode_combo.currentIndexChanged.connect(self._numbering_changed)
        grid.addWidget(QLabel(tr("Mode")), 0, 0)
        grid.addWidget(self.mode_combo, 0, 1, 1, 3)
        self.start_spin = QSpinBox()
        self.start_spin.setRange(-1000000000, 1000000000)
        self.start_spin.setValue(1)
        self.step_spin = QSpinBox()
        self.step_spin.setRange(-1000000, 1000000)
        self.step_spin.setValue(1)
        for w in (self.start_spin, self.step_spin):
            w.valueChanged.connect(self._numbering_changed)
        grid.addWidget(QLabel(tr("Start")), 1, 0)
        grid.addWidget(self.start_spin, 1, 1)
        grid.addWidget(QLabel(tr("Step")), 1, 2)
        grid.addWidget(self.step_spin, 1, 3)
        self.restart_check = QCheckBox(tr("Restart numbering in each group"))
        self.restart_check.setChecked(True)
        grid.addWidget(self.restart_check, 2, 0, 1, 4)
        self.template_edit = QLineEdit()
        self.template_edit.setPlaceholderText(tr("optional, e.g. {group}-P{n:03d}"))
        self.template_edit.setToolTip(tr("{n} number · {seq} running number · {group} group · "
                                         "{@FIELD} attribute · {n:04d} zero padding"))
        self.template_edit.textChanged.connect(self._numbering_changed)
        grid.addWidget(QLabel(tr("ID template")), 3, 0)
        grid.addWidget(self.template_edit, 3, 1, 1, 3)
        self.template_sample = QLabel()
        grid.addWidget(self.template_sample, 4, 1, 1, 3)
        self.group_field_check = QCheckBox(tr("Also write group to"))
        self.group_field_name = QLineEdit("sort_group")
        grid.addWidget(self.group_field_check, 5, 0, 1, 2)
        grid.addWidget(self.group_field_name, 5, 2, 1, 2)
        self.value_field_check = QCheckBox(tr("Also write level-1 value to"))
        self.value_field_name = QLineEdit("sort_value")
        grid.addWidget(self.value_field_check, 6, 0, 1, 2)
        grid.addWidget(self.value_field_name, 6, 2, 1, 2)
        num_vl.addWidget(self.num_adv_box)
        lay.addWidget(num_outer)

        # --- output (collapsed by default; defaults to safe in-place write)
        self.output_box = _group(tr("Output — Write to layer"), collapsed=True)
        grid = QGridLayout(self.output_box)
        self.out_inplace = QCheckBox(tr("Write the order to this layer"))
        self.out_inplace.setChecked(True)
        self.out_commit = QCheckBox(tr("Save edits immediately"))
        self.out_direct = QCheckBox(tr("Write directly to the data source (fast, no undo)"))
        self.out_newlayer = QCheckBox(tr("Create a new sorted layer"))
        self.out_file = QgsFileWidget()
        self.out_file.setStorageMode(flag(QgsFileWidget, "StorageMode", "SaveFile"))
        self.out_file.setFilter("GeoPackage (*.gpkg);;FlatGeobuf (*.fgb);;"
                                "ESRI Shapefile (*.shp);;GeoJSON (*.geojson)")
        self.out_file.setToolTip(tr("Optional: also save the sorted layer to a file"))
        self.out_render = QCheckBox(tr("Draw features in this order (rendering order)"))
        self.out_table = QCheckBox(tr("Open the attribute table sorted by this order"))
        self.out_path = QCheckBox(tr("Add a sequence path layer"))
        self.out_select = QCheckBox(tr("Select the first"))
        self.out_select_n = QSpinBox()
        self.out_select_n.setRange(1, 100000000)
        self.out_select_n.setValue(10)
        rows = [(self.out_inplace, None), (self.out_commit, 1), (self.out_direct, 1),
                (self.out_newlayer, None)]
        r = 0
        for w, indent in rows:
            grid.addWidget(w, r, indent or 0, 1, 3 - (indent or 0))
            r += 1
        grid.addWidget(QLabel(tr("Save to file")), r, 1)
        grid.addWidget(self.out_file, r, 2)
        r += 1
        for w in (self.out_render, self.out_table, self.out_path):
            grid.addWidget(w, r, 0, 1, 3)
            r += 1
        sel = QHBoxLayout()
        sel.addWidget(self.out_select)
        sel.addWidget(self.out_select_n)
        sel.addWidget(QLabel(tr("features")))
        sel.addStretch(1)
        grid.addLayout(sel, r, 0, 1, 3)
        self.out_inplace.toggled.connect(self._outputs_changed)
        self.out_newlayer.toggled.connect(self._outputs_changed)
        self.out_direct.toggled.connect(self._outputs_changed)
        self.out_path.toggled.connect(self._outputs_changed)
        lay.addWidget(self.output_box)

        # --- presets
        box = _group(tr("Presets and sharing"), collapsed=True)
        vl = QVBoxLayout(box)
        self.preset_combo = QComboBox()
        vl.addWidget(self.preset_combo)
        row = QHBoxLayout()
        for text, slot in ((tr("Load"), self._load_preset), (tr("Save as…"), self._save_preset),
                           (tr("Delete"), self._delete_preset)):
            b = QPushButton(text)
            b.clicked.connect(slot)
            row.addWidget(b)
        vl.addLayout(row)
        row = QHBoxLayout()
        copy_btn = QPushButton(tr("Copy as Processing spec"))
        copy_btn.setToolTip(tr("Copies the JSON used by Processing ▸ SORT ▸ Sort features"))
        copy_btn.clicked.connect(self._copy_spec)
        paste_btn = QPushButton(tr("Paste spec"))
        paste_btn.clicked.connect(self._paste_spec)
        row.addWidget(copy_btn)
        row.addWidget(paste_btn)
        vl.addLayout(row)
        lay.addWidget(box)
        lay.addStretch(1)

        # --- bottom bar (outside the scroll area)
        bottom = QGridLayout()
        self.preview_btn = QPushButton(tr("Preview on map"))
        self.preview_btn.setCheckable(True)
        self.preview_btn.toggled.connect(self._toggle_preview)
        self.run_btn = QPushButton(icons.plugin_icon(), tr("Run"))
        self.run_btn.setStyleSheet(
            "QPushButton { background-color: #d42029; color: #ffffff; font-weight: 700; "
            "border: 1px solid #d42029; border-radius: 6px; padding: 5px 14px; }"
            "QPushButton:hover { background-color: #bb1c24; border-color: #bb1c24; }"
            "QPushButton:disabled { background-color: #888888; border-color: #888888; }"
        )
        self.run_btn.clicked.connect(self.run)
        self.cancel_btn = QPushButton(tr("Cancel"))
        self.cancel_btn.setEnabled(False)
        self.cancel_btn.clicked.connect(self._cancel)
        bottom.addWidget(self.preview_btn, 0, 0)
        bottom.addWidget(self.cancel_btn, 0, 1)
        bottom.addWidget(self.run_btn, 0, 2)
        self.progress = QProgressBar()
        self.progress.setRange(0, 100)
        self.progress.setValue(0)
        bottom.addWidget(self.progress, 1, 0, 1, 3)
        self.result_label = QLabel()
        self.result_label.setWordWrap(True)
        bottom.addWidget(self.result_label, 2, 0, 1, 3)
        outer_lay.addLayout(bottom)

        self._refresh_presets()
        self._layer_changed(self.layer_combo.currentLayer())
        self._outputs_changed()

    # ================================================================== layer
    def current_layer(self):
        return self.layer_combo.currentLayer()

    def _layer_changed(self, layer):
        if self.param_form is not None:
            self.param_form.set_layer(layer)
        self.partition_expr.setLayer(layer)
        checked = set(self.partition_fields.checkedItems())
        self.partition_fields.clear()
        if layer is not None:
            names = [f.name() for f in layer.fields()]
            self.partition_fields.addItems(names)
            self.partition_fields.setCheckedItems([n for n in names if n in checked])
            self.layer_info.setText(tr("%n feature(s), %1").replace(
                "%n", str(layer.featureCount())).replace("%1", layer.crs().authid()))
        else:
            self.layer_info.setText(tr("Choose a vector layer"))
        self._clear_preview()
        self._numbering_changed()

    # ================================================================== quick sort & levels
    def _set_advanced_visible(self, visible):
        for w in (self.family_label, self.family_combo, self.criterion_label,
                  self.criterion_combo, self.levels_stack_box, self.null_text_box):
            w.setVisible(visible)

    def _mark_quick_btn(self, active_key):
        for k, btn in self._quick_btns.items():
            btn.blockSignals(True)
            btn.setChecked(k == active_key)
            btn.blockSignals(False)

    def _quick_sort(self, key):
        self._mark_quick_btn(key)
        if key == "more":
            self._set_advanced_visible(True)
            self.levels_stack_box.setCollapsed(False)
            return
        self._set_advanced_visible(False)
        if key == "en":
            lv = S.new_level("coordinate", axis="x")
        elif key == "field":
            layer = self.current_layer()
            fld = layer.fields()[0].name() if (layer is not None and len(layer.fields())) else ""
            lv = S.new_level("attribute", field=fld)
        elif key == "reading":
            lv = S.new_level("reading_order", start_corner="TL", serpentine=True)
        elif key == "size":
            lv = S.new_level("measure", descending=True, measure="area")
        else:
            return
        self.levels = [lv]
        self._refresh_level_list()
        self.level_list.setCurrentRow(0)
        self._select_level(0)
        self._clear_preview()

    def _add_level(self, level=None):
        if level is None or isinstance(level, bool):
            level = S.new_level("attribute")
        self.levels.append(level)
        self._refresh_level_list()
        self.level_list.setCurrentRow(len(self.levels) - 1)
        self._select_level(len(self.levels) - 1)

    def _remove_level(self):
        row = self.level_list.currentRow()
        if row < 0:
            return
        del self.levels[row]
        self._editing_level = -1
        self._refresh_level_list()
        if not self.levels:
            self._add_level()
        else:
            new = min(row, len(self.levels) - 1)
            self.level_list.setCurrentRow(new)
            self._select_level(new)

    def _move_level(self, delta):
        row = self.level_list.currentRow()
        new = row + delta
        if row < 0 or not (0 <= new < len(self.levels)):
            return
        self.levels[row], self.levels[new] = self.levels[new], self.levels[row]
        self._refresh_level_list()
        self.level_list.setCurrentRow(new)

    def _duplicate_level(self):
        row = self.level_list.currentRow()
        if row >= 0:
            self._add_level(S.clone(self.levels[row]))

    def _refresh_level_list(self):
        self.level_list.blockSignals(True)
        self.level_list.clear()
        for i, lv in enumerate(self.levels, 1):
            self.level_list.addItem(QListWidgetItem("%d. %s" % (i, S.describe_level(lv, tr))))
        self.level_list.blockSignals(False)
        n = len(self.levels)
        self.levels_stack_box.setTitle(
            tr("Multi-level stack (%1 level)").replace("%1", str(n)) if n == 1
            else tr("Multi-level stack (%1 levels)").replace("%1", str(n))
        )
        if n > 1:
            self.levels_stack_box.setCollapsed(False)

    def _select_level(self, row):
        self._editing_level = row
        if row < 0 or row >= len(self.levels):
            return
        lv = self.levels[row]
        cdef = C.criterion(lv["criterion"])
        self._loading = True
        try:
            self.family_combo.setCurrentIndex(self.family_combo.findData(cdef["family"]))
            self._fill_criteria(cdef["family"])
            self.criterion_combo.setCurrentIndex(self.criterion_combo.findData(lv["criterion"]))
            self._build_param_form(lv["criterion"])
            self.param_form.set_values(lv["params"])
            self.direction_combo.setCurrentIndex(1 if lv["descending"] else 0)
            self.nulls_combo.setCurrentIndex(1 if lv["nulls_first"] else 0)
            self.text_mode_combo.setCurrentIndex(self.text_mode_combo.findData(lv["text_mode"]))
            i = self.locale_combo.findData(lv.get("locale", ""))
            if i >= 0:
                self.locale_combo.setCurrentIndex(i)
            else:
                self.locale_combo.setEditText(lv.get("locale", ""))
            self._update_text_widgets(lv["criterion"])
        finally:
            self._loading = False

    def _fill_criteria(self, family):
        self.criterion_combo.blockSignals(True)
        self.criterion_combo.clear()
        for key, cdef in C.CRITERIA.items():
            if cdef["family"] == family:
                self.criterion_combo.addItem(tr(cdef["label"]), key)
        self.criterion_combo.blockSignals(False)

    def _family_changed(self):
        if self._loading:
            return
        self._fill_criteria(self.family_combo.currentData())
        self.criterion_combo.setCurrentIndex(0)
        self._criterion_changed()

    def _criterion_changed(self):
        if self._loading:
            return
        key = self.criterion_combo.currentData()
        if key is None or self._editing_level < 0:
            return
        lv = self.levels[self._editing_level]
        if lv["criterion"] != key:
            lv["criterion"] = key
            lv["params"] = C.default_params(key)
        self._build_param_form(key)
        self.param_form.set_values(lv["params"])
        self._update_text_widgets(key)
        self._editor_changed()

    def _build_param_form(self, key):
        if self.param_form is not None:
            self.param_form.setParent(None)
            self.param_form.deleteLater()
        cdef = C.criterion(key)
        self.param_form = ParamForm(cdef["params"], self.current_layer(), self._start_pick)
        self.param_form.changed.connect(self._editor_changed)
        self.param_host_lay.addWidget(self.param_form)
        self.help_label.setText(tr(cdef["help"]) if cdef["help"] else "")
        self.help_label.setVisible(bool(cdef["help"]))

    def _update_text_widgets(self, key):
        show = C.criterion(key)["text_capable"]
        for w in (self.text_mode_combo, self.text_mode_label):
            w.setVisible(show)
        show_locale = show and self.text_mode_combo.currentData() == "locale"
        for w in (self.locale_combo, self.locale_label):
            w.setVisible(show_locale)

    def _editor_changed(self, *args):
        if self._loading or self._editing_level < 0 or self.param_form is None:
            return
        lv = self.levels[self._editing_level]
        lv["params"].update(self.param_form.values())
        lv["descending"] = bool(self.direction_combo.currentData())
        lv["nulls_first"] = bool(self.nulls_combo.currentData())
        lv["text_mode"] = self.text_mode_combo.currentData() or "natural"
        text = self.locale_combo.currentText().strip()
        lv["locale"] = "" if text == tr("QGIS language") else text
        self._update_text_widgets(lv["criterion"])
        item = self.level_list.item(self._editing_level)
        if item is not None:
            item.setText("%d. %s" % (self._editing_level + 1, S.describe_level(lv, tr)))
        self._clear_preview()

    # ================================================================== numbering / outputs
    def _numbering_changed(self, *args):
        tpl = self.template_edit.text()
        layer = self.current_layer()
        names = [f.name() for f in layer.fields()] if layer is not None else None
        problems = numbering.validate_template(tpl, names)
        if not tpl:
            self.template_sample.setText("")
        elif problems:
            self.template_sample.setText("⚠ " + "; ".join(tr(p) for p in problems))
        else:
            attrs = {}
            if layer is not None:
                f = next(layer.getFeatures(), None)
                if f is not None:
                    attrs = {n: f[n] for n in numbering.template_fields(tpl)}
            sample = numbering.format_template(tpl, self.start_spin.value(),
                                               self.start_spin.value(), "A", attrs)
            self.template_sample.setText(tr("Example: %1").replace("%1", sample))
        # Update live summary titles on collapsed sections
        gfields = list(self.partition_fields.checkedItems())
        gexpr = self.partition_expr.expression().strip()
        if gfields:
            self.group_box.setTitle(tr("Group by — %1").replace("%1", ", ".join(gfields)))
        elif gexpr:
            self.group_box.setTitle(tr("Group by — Expression"))
        else:
            self.group_box.setTitle(tr("Group by — Off"))
        if tpl.strip():
            self.num_adv_box.setTitle(tr("Advanced numbering & ID template — %1").replace("%1", tpl.strip()))
        else:
            s = self.start_spin.value()
            st = self.step_spin.value()
            self.num_adv_box.setTitle(
                tr("Advanced numbering & ID template — %1, %2, %3…")
                .replace("%1", str(s)).replace("%2", str(s + st)).replace("%3", str(s + 2 * st))
            )

    def _outputs_changed(self, *args):
        inplace = self.out_inplace.isChecked()
        self.out_commit.setEnabled(inplace and not self.out_direct.isChecked())
        self.out_direct.setEnabled(inplace)
        self.out_file.setEnabled(self.out_newlayer.isChecked())
        parts = []
        if inplace:
            parts.append(tr("Write to layer"))
        if self.out_newlayer.isChecked():
            parts.append(tr("New layer"))
        if self.out_path.isChecked():
            parts.append(tr("Sequence path"))
        self.output_box.setTitle(tr("Output — %1").replace("%1", " + ".join(parts) or tr("None")))

    # ================================================================== spec <-> UI
    def current_spec(self):
        spec = S.new_spec()
        spec["levels"] = S.clone(self.levels)
        spec["selected_only"] = self.selected_only.isChecked()
        spec["partition"]["fields"] = list(self.partition_fields.checkedItems())
        spec["partition"]["expression"] = self.partition_expr.expression()
        spec["partition"]["order"] = self.partition_order.currentData()
        num = spec["numbering"]
        num["field"] = self.field_name.text().strip()
        num["mode"] = self.mode_combo.currentData()
        num["start"] = self.start_spin.value()
        num["step"] = self.step_spin.value()
        num["restart_per_group"] = self.restart_check.isChecked()
        num["template"] = self.template_edit.text()
        num["write_group_field"] = self.group_field_check.isChecked()
        num["group_field"] = self.group_field_name.text().strip()
        num["write_value_field"] = self.value_field_check.isChecked()
        num["value_field"] = self.value_field_name.text().strip()
        return spec

    def load_spec(self, spec):
        spec = S.normalize(spec, strict=False)
        self.levels = spec["levels"]
        self._refresh_level_list()
        self.selected_only.setChecked(spec["selected_only"])
        part = spec["partition"]
        self.partition_fields.setCheckedItems(part["fields"])
        self.partition_expr.setExpression(part["expression"])
        self.partition_order.setCurrentIndex(max(0, self.partition_order.findData(part["order"])))
        num = spec["numbering"]
        self.field_name.setText(num["field"])
        self.mode_combo.setCurrentIndex(max(0, self.mode_combo.findData(num["mode"])))
        self.start_spin.setValue(num["start"])
        self.step_spin.setValue(num["step"])
        self.restart_check.setChecked(num["restart_per_group"])
        self.template_edit.setText(num["template"])
        self.group_field_check.setChecked(num["write_group_field"])
        self.group_field_name.setText(num["group_field"])
        self.value_field_check.setChecked(num["write_value_field"])
        self.value_field_name.setText(num["value_field"])
        if self.levels:
            self.level_list.setCurrentRow(0)
            self._select_level(0)
            crit = self.levels[0]["criterion"]
            if len(self.levels) > 1 or crit not in ("coordinate", "attribute", "reading_order", "measure"):
                self._set_advanced_visible(True)
                self._mark_quick_btn("more")
            else:
                kmap = {"coordinate": "en", "attribute": "field",
                        "reading_order": "reading", "measure": "size"}
                self._mark_quick_btn(kmap.get(crit, "more"))

    def _restore(self):
        text = QgsSettings().value(SETTINGS_KEY, "")
        try:
            if text:
                self.load_spec(json.loads(text))
                return
        except (ValueError, S.SpecError):
            pass
        self._add_level(S.new_level("attribute"))

    # ================================================================== presets
    def _refresh_presets(self):
        self.preset_combo.clear()
        for name, path, builtin in presets.list_presets():
            self.preset_combo.addItem(("★ " if builtin else "") + tr(name), path)

    @_guard
    def _load_preset(self):
        path = self.preset_combo.currentData()
        if not path:
            return
        try:
            self.load_spec(presets.load(path))
            self._message(tr("Preset loaded. Check the fields and layers it needs."), "info")
        except (OSError, ValueError, S.SpecError) as e:
            self._message(str(e), "critical")

    @_guard
    def _save_preset(self):
        name, ok = QInputDialog.getText(self, tr("Save preset"), tr("Preset name"))
        if ok and name.strip():
            presets.save(name.strip(), self.current_spec())
            self._refresh_presets()

    def _delete_preset(self):
        path = self.preset_combo.currentData()
        if path and not presets.delete(path):
            self._message(tr("Built-in presets cannot be deleted."), "warning")
        self._refresh_presets()

    def _copy_spec(self):
        QApplication.clipboard().setText(S.to_json(self.current_spec()))
        self._message(tr("Specification copied to the clipboard."), "info")

    @_guard
    def _paste_spec(self):
        try:
            self.load_spec(json.loads(QApplication.clipboard().text()))
        except (ValueError, S.SpecError) as e:
            self._message(tr("Clipboard does not hold a SORT specification: %1")
                          .replace("%1", str(e)), "warning")

    # ================================================================== map picking
    def _start_pick(self, setter):
        layer = self.current_layer()
        self._previous_tool = self.canvas.mapTool()
        tool = QgsMapToolEmitPoint(self.canvas)

        def picked(point, _button):
            xy = point
            if layer is not None:
                xf = QgsCoordinateTransform(self.canvas.mapSettings().destinationCrs(),
                                            layer.crs(), QgsProject.instance())
                xy = xf.transform(point)
            setter((xy.x(), xy.y()))
            if self._previous_tool is not None:
                self.canvas.setMapTool(self._previous_tool)
            else:
                self.canvas.unsetMapTool(tool)

        tool.canvasClicked.connect(picked)
        self._pick_tool = tool
        self.canvas.setMapTool(tool)

    # ================================================================== run
    def _point_mode_for_preview(self, spec):
        for lv in spec["levels"]:
            if "point_mode" in lv["params"]:
                return lv["params"]["point_mode"]
        return "centroid"

    def _execute(self, spec, layer):
        self.feedback = _Feedback(self.progress)
        self.run_btn.setEnabled(False)
        self.cancel_btn.setEnabled(True)
        QApplication.setOverrideCursor(Qt.CursorShape.WaitCursor)
        try:
            finput = FeatureInput.from_layer(layer, spec["selected_only"])
            return run_sort(finput, spec, feedback=self.feedback,
                            preview_point_mode=self._point_mode_for_preview(spec)), finput
        finally:
            QApplication.restoreOverrideCursor()
            self.run_btn.setEnabled(True)
            self.cancel_btn.setEnabled(False)

    def _validated(self):
        layer = self.current_layer()
        if layer is None:
            self._message(tr("Choose an input layer."), "warning")
            return None, None
        try:
            spec = S.normalize(self.current_spec())
        except S.SpecError as e:
            self._message(str(e), "warning")
            return None, None
        if spec["selected_only"] and layer.selectedFeatureCount() == 0:
            self._message(tr("No features are selected."), "warning")
            return None, None
        return layer, spec

    @_guard
    def run(self):
        layer, spec = self._validated()
        if layer is None:
            return
        QgsSettings().setValue(SETTINGS_KEY, json.dumps(spec, ensure_ascii=False))
        try:
            outcome, finput = self._execute(spec, layer)
        except CancelledError:
            self._message(tr("Cancelled."), "warning")
            return
        except (SortSetupError, S.SpecError, writers.WriteError) as e:
            self._message(str(e), "critical")
            return
        self.last_outcome = outcome
        notes = []
        try:
            if self.out_inplace.isChecked():
                notes.append(writers.write_in_place(
                    layer, spec, outcome, commit=self.out_commit.isChecked(),
                    direct=self.out_direct.isChecked()))
                if self.out_render.isChecked():
                    layer_actions.set_rendering_order(layer, spec["numbering"]["field"])
                if self.out_table.isChecked():
                    layer_actions.set_attribute_table_sort(layer, spec["numbering"]["field"])
            if self.out_newlayer.isChecked():
                new = writers.create_sorted_layer(finput, spec, outcome)
                path = self.out_file.filePath().strip()
                if path:
                    writers.save_layer(new, path)
                    new = QgsVectorLayer(path, new.name(), "ogr")
                    notes.append(tr("Saved to %1").replace("%1", path))
                if self.out_render.isChecked() and not self.out_inplace.isChecked():
                    layer_actions.set_rendering_order(new, spec["numbering"]["field"])
                if self.out_table.isChecked():
                    layer_actions.set_attribute_table_sort(new, spec["numbering"]["field"])
                QgsProject.instance().addMapLayer(new)
            if self.out_path.isChecked():
                path_layer = writers.sequence_path_layer(
                    outcome, layer.crs(), "%s – %s" % (layer.name(), tr("sequence path")))
                QgsProject.instance().addMapLayer(path_layer)
            if self.out_select.isChecked():
                layer_actions.select_first(layer, outcome, count=self.out_select_n.value())
        except writers.WriteError as e:
            self._message(str(e), "critical")
            return
        if self.preview_btn.isChecked():
            self._show_preview(outcome, layer)
        summary = outcome.summary()
        text = summary + ("\n" + "\n".join(notes) if notes else "")
        if outcome.warnings:
            text += "\n⚠ " + "\n⚠ ".join(outcome.warnings[:5])
        self.result_label.setText(text)
        self._message(summary, "success" if not outcome.warnings else "warning")

    def _cancel(self):
        if self.feedback is not None:
            self.feedback.cancelled = True

    # ================================================================== preview
    @_guard
    def _toggle_preview(self, on):
        if not on:
            self._clear_preview()
            return
        layer, spec = self._validated()
        if layer is None:
            self.preview_btn.setChecked(False)
            return
        try:
            outcome, _ = self._execute(spec, layer)
        except CancelledError:
            self.preview_btn.setChecked(False)
            return
        except (SortSetupError, S.SpecError) as e:
            self._message(str(e), "critical")
            self.preview_btn.setChecked(False)
            return
        self.last_outcome = outcome
        self._show_preview(outcome, layer)
        self.result_label.setText(tr("Preview: %1").replace("%1", outcome.summary()))

    def _show_preview(self, outcome, layer):
        if self.preview is None:
            self.preview = OrderPreview(self.canvas)
        self.preview.set_outcome(outcome, layer.crs())

    def _clear_preview(self):
        if self.preview is not None:
            self.preview.clear()
        if self.preview_btn.isChecked():
            self.preview_btn.blockSignals(True)
            self.preview_btn.setChecked(False)
            self.preview_btn.blockSignals(False)

    def remove_preview(self):
        if self.preview is not None:
            self.canvas.scene().removeItem(self.preview)
            self.preview = None

    # ================================================================== messages
    def _message(self, text, level="info"):
        levels = {"info": "Info", "warning": "Warning", "critical": "Critical",
                  "success": "Success"}
        try:
            lvl = getattr(Qgis.MessageLevel, levels[level])
        except AttributeError:
            lvl = getattr(Qgis, levels[level])
        bar = self.iface.messageBar() if self.iface is not None else None
        if bar is not None:
            bar.pushMessage("SORT", text, lvl, 6)
        elif level == "critical":
            QMessageBox.critical(self, "SORT", text)

    def closeEvent(self, event):
        self._clear_preview()
        super().closeEvent(event)
