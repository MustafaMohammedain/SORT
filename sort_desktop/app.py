# -*- coding: utf-8 -*-
"""SORT Desktop main window."""

import json
import os
import sys
import traceback

from PySide6.QtCore import (
    QAbstractTableModel,
    QModelIndex,
    QObject,
    QSettings,
    Qt,
    QThread,
    QTimer,
    QUrl,
    Signal,
)
from PySide6.QtGui import QAction, QDesktopServices, QFont, QGuiApplication, QIcon, QKeySequence
from PySide6.QtWidgets import (
    QApplication,
    QCheckBox,
    QComboBox,
    QFileDialog,
    QFormLayout,
    QGridLayout,
    QGroupBox,
    QHBoxLayout,
    QHeaderView,
    QInputDialog,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QMainWindow,
    QMessageBox,
    QPlainTextEdit,
    QProgressBar,
    QPushButton,
    QRadioButton,
    QScrollArea,
    QSpinBox,
    QSplitter,
    QTableView,
    QTabWidget,
    QToolButton,
    QVBoxLayout,
    QWidget,
)

from sort_toolkit.core import criteria as C
from sort_toolkit.core import numbering
from sort_toolkit.core import spec as S
from sort_toolkit.core.collation import qt_collation_available

from . import __version__, presets, writers
from .canvas import MapCanvas
from .data import DataError, list_layers, make_ref, py_value, read_vector
from .expressions import Expression, ExpressionError
from .runner import CancelledError, SortSetupError, run_sort
from .widgets import CheckList, ExpressionEdit, ParamForm, ref_label

APP_NAME = "SORT Desktop"
ORG = "GeoTools"
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
ICON = os.path.join(ROOT, "sort_toolkit", "resources", "sort.svg")
DOCS_URL = "https://github.com/MustafaMohammedain/sort"
LOCALES = ["", "en", "fr", "de", "es", "it", "pt", "nl", "sv", "tr"]
LIVE_LIMIT = 20000  # features; above this the preview runs only on demand


def tr(text):
    return text


# ============================================================================
# background run
# ============================================================================
class SortWorker(QObject):
    progress = Signal(float)
    finished = Signal(object)
    failed = Signal(str, str)

    def __init__(self, source, spec):
        super().__init__()
        self.source = source
        self.spec = spec
        self._cancel = False

    def cancel(self):
        self._cancel = True

    def run(self):
        try:
            outcome = run_sort(self.source, self.spec, progress=self.progress.emit,
                               cancelled=lambda: self._cancel)
        except CancelledError:
            self.failed.emit("cancelled", "")
        except (S.SpecError, SortSetupError, numbering.TemplateError, ExpressionError) as e:
            self.failed.emit("setup", str(e))
        except Exception as e:  # noqa: BLE001 - report anything else with details
            self.failed.emit("error", "%s\n\n%s" % (e, traceback.format_exc()))
        else:
            self.finished.emit(outcome)


# ============================================================================
# result table
# ============================================================================
class ResultModel(QAbstractTableModel):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.items = []
        self.source = None
        self.fields = []
        self.show_group = False

    def set_result(self, source, outcome):
        self.beginResetModel()
        self.source = source
        self.items = outcome.items if outcome is not None else []
        self.fields = list(source.fields) if source is not None else []
        self.show_group = any(it.group_label for it in self.items)
        self._head = ["Order", "Group", "Key 1", "fid"] if self.show_group else ["Order", "Key 1", "fid"]
        self.endResetModel()

    def rowCount(self, parent=QModelIndex()):  # noqa: N802
        return 0 if parent.isValid() else len(self.items)

    def columnCount(self, parent=QModelIndex()):  # noqa: N802
        if parent.isValid() or not self.items:
            return 0
        return len(self._head) + len(self.fields)

    def headerData(self, section, orientation, role=Qt.ItemDataRole.DisplayRole):  # noqa: N802
        if role != Qt.ItemDataRole.DisplayRole:
            return None
        if orientation == Qt.Orientation.Vertical:
            return str(section + 1)
        if section < len(self._head):
            return self._head[section]
        return self.fields[section - len(self._head)]

    def data(self, index, role=Qt.ItemDataRole.DisplayRole):
        if not index.isValid():
            return None
        it = self.items[index.row()]
        col = index.column()
        if role == Qt.ItemDataRole.FontRole and col == 0:
            f = QFont()
            f.setBold(True)
            return f
        if role != Qt.ItemDataRole.DisplayRole:
            return None
        head = self._head
        if col < len(head):
            name = head[col]
            if name == "Order":
                return str(it.label)
            if name == "Group":
                return it.group_label
            if name == "Key 1":
                return _fmt(it.value)
            return str(it.fid)
        return _fmt(py_value(self.source.attributes.iat[it.read_index, col - len(head)]))


def _fmt(v):
    if v is None:
        return "NULL"
    if isinstance(v, float):
        return "%.6g" % v if abs(v) < 1e6 else "%.3f" % v
    return str(v)


# ============================================================================
# main window
# ============================================================================
def _group(title):
    box = QGroupBox(title)
    return box


def _compact_combos(widget):
    """Let combo boxes shrink with the panel instead of forcing a scroll bar."""
    for cb in widget.findChildren(QComboBox):
        cb.setSizeAdjustPolicy(QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon)
        cb.setMinimumContentsLength(8)


def describe(level):
    """Level summary with reference paths shortened to file ▸ layer."""
    lv = S.clone(level)
    if lv["params"].get("layer"):
        lv["params"]["layer"] = ref_label(lv["params"]["layer"])
    return S.describe_level(lv)


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle(APP_NAME)
        if os.path.exists(ICON):
            self.setWindowIcon(QIcon(ICON))
        self.settings = QSettings(ORG, APP_NAME)
        self.source = None
        self.levels = []
        self.param_form = None
        self._editing_level = -1
        self._loading = False
        self.outcome = None
        self.outcome_spec = None
        self.thread = None
        self.worker = None
        self._after_run = None
        self._live_timer = QTimer(self)
        self._live_timer.setSingleShot(True)
        self._live_timer.setInterval(450)
        self._live_timer.timeout.connect(self._live_preview)
        self._build()
        self._build_menu()
        self._restore()

    # ------------------------------------------------------------------ layout
    def _build(self):
        splitter = QSplitter(Qt.Orientation.Horizontal)
        self.setCentralWidget(splitter)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        scroll.setMinimumWidth(440)
        panel = QWidget()
        self.panel_lay = QVBoxLayout(panel)
        self.panel_lay.setSpacing(8)
        scroll.setWidget(panel)
        left = QWidget()
        left_lay = QVBoxLayout(left)
        left_lay.setContentsMargins(0, 0, 0, 0)
        left_lay.addWidget(scroll, 1)
        left_lay.addLayout(self._build_buttons())
        splitter.addWidget(left)

        self._build_input()
        self._build_levels()
        self._build_groups()
        self._build_numbering()
        self._build_output()
        self._build_presets()
        self.panel_lay.addStretch(1)
        _compact_combos(panel)

        # right side
        self.tabs = QTabWidget()
        map_page = QWidget()
        mlay = QVBoxLayout(map_page)
        mlay.setContentsMargins(0, 0, 0, 0)
        self.canvas = MapCanvas()
        self.canvas.mouseMoved.connect(self._show_coords)
        mlay.addWidget(self.canvas, 1)
        bar = QHBoxLayout()
        bar.setContentsMargins(6, 0, 6, 4)
        self.show_path = QCheckBox("Path")
        self.show_path.setChecked(True)
        self.show_labels = QCheckBox("Numbers")
        self.show_labels.setChecked(True)
        self.show_path.toggled.connect(self._canvas_options)
        self.show_labels.toggled.connect(self._canvas_options)
        fit = QToolButton()
        fit.setText("Zoom to layer")
        fit.clicked.connect(self.canvas.zoom_full)
        self.coord_label = QLabel()
        self.coord_label.setStyleSheet("color: palette(placeholder-text);")
        bar.addWidget(self.show_path)
        bar.addWidget(self.show_labels)
        bar.addWidget(fit)
        bar.addStretch(1)
        bar.addWidget(self.coord_label)
        mlay.addLayout(bar)
        self.tabs.addTab(map_page, "Map")

        self.table = QTableView()
        self.model = ResultModel(self)
        self.table.setModel(self.model)
        self.table.setAlternatingRowColors(True)
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Interactive)
        self.table.verticalHeader().setDefaultSectionSize(22)
        self.tabs.addTab(self.table, "Table")

        self.log = QPlainTextEdit()
        self.log.setReadOnly(True)
        self.tabs.addTab(self.log, "Log")
        splitter.addWidget(self.tabs)
        splitter.setStretchFactor(1, 1)
        splitter.setSizes([460, 820])
        self.statusBar().showMessage("Ready")

    def _build_buttons(self):
        lay = QVBoxLayout()
        row = QHBoxLayout()
        self.live_check = QCheckBox("Live preview")
        self.live_check.setToolTip("Re-run the preview when settings change "
                                   "(layers up to %d features)" % LIVE_LIMIT)
        self.live_check.setChecked(True)
        self.preview_btn = QPushButton("Preview")
        self.preview_btn.setShortcut(QKeySequence("F5"))
        self.preview_btn.setToolTip("Sort and show the result on the map and in the table (F5)")
        self.preview_btn.clicked.connect(self.preview)
        self.save_btn = QPushButton("Save result")
        self.save_btn.setShortcut(QKeySequence("Ctrl+S"))
        self.save_btn.setDefault(True)
        self.save_btn.clicked.connect(self.save_result)
        self.cancel_btn = QPushButton("Cancel")
        self.cancel_btn.setEnabled(False)
        self.cancel_btn.clicked.connect(self._cancel)
        row.addWidget(self.live_check)
        row.addStretch(1)
        row.addWidget(self.preview_btn)
        row.addWidget(self.cancel_btn)
        row.addWidget(self.save_btn)
        lay.addLayout(row)
        self.progress = QProgressBar()
        self.progress.setRange(0, 100)
        self.progress.setValue(0)
        self.progress.setTextVisible(False)
        self.progress.setFixedHeight(6)
        lay.addWidget(self.progress)
        self.result_label = QLabel()
        self.result_label.setWordWrap(True)
        lay.addWidget(self.result_label)
        lay.setContentsMargins(8, 4, 8, 8)
        return lay

    def _build_input(self):
        box = _group("Input layer")
        form = QFormLayout(box)
        row = QHBoxLayout()
        self.path_edit = QLineEdit()
        self.path_edit.setPlaceholderText("GeoPackage, Shapefile, GeoJSON, FlatGeobuf, CSV…")
        self.path_edit.returnPressed.connect(lambda: self.open_path(self.path_edit.text().strip()))
        browse = QPushButton("Open…")
        browse.clicked.connect(self.browse_input)
        row.addWidget(self.path_edit, 1)
        row.addWidget(browse)
        form.addRow("File", row)
        self.layer_combo = QComboBox()
        self.layer_combo.currentIndexChanged.connect(self._layer_chosen)
        form.addRow("Layer", self.layer_combo)
        self.layer_info = QLabel("Open a vector file.")
        self.layer_info.setWordWrap(True)
        form.addRow("", self.layer_info)
        self.panel_lay.addWidget(box)

    def _build_levels(self):
        box = _group("Sort levels")
        lay = QVBoxLayout(box)
        self.level_list = QListWidget()
        self.level_list.setMaximumHeight(92)
        self.level_list.currentRowChanged.connect(self._select_level)
        lay.addWidget(self.level_list)
        btns = QHBoxLayout()
        for text, tip, slot in (("+", "Add level", self._add_level),
                                ("−", "Remove level", self._remove_level),
                                ("▲", "Move up", lambda: self._move_level(-1)),
                                ("▼", "Move down", lambda: self._move_level(1)),
                                ("⧉", "Duplicate level", self._duplicate_level)):
            b = QToolButton()
            b.setText(text)
            b.setToolTip(tip)
            b.setMinimumWidth(30)
            b.clicked.connect(slot)
            btns.addWidget(b)
        btns.addStretch(1)
        lay.addLayout(btns)

        ed = QFormLayout()
        self.family_combo = QComboBox()
        for key, label in C.FAMILIES:
            self.family_combo.addItem(label, key)
        self.family_combo.currentIndexChanged.connect(self._family_changed)
        ed.addRow("Family", self.family_combo)
        self.criterion_combo = QComboBox()
        self.criterion_combo.currentIndexChanged.connect(self._criterion_changed)
        ed.addRow("Criterion", self.criterion_combo)
        lay.addLayout(ed)
        self.help_label = QLabel()
        self.help_label.setWordWrap(True)
        self.help_label.setStyleSheet("color: palette(placeholder-text);")
        lay.addWidget(self.help_label)
        self.param_host = QWidget()
        self.param_host_lay = QVBoxLayout(self.param_host)
        self.param_host_lay.setContentsMargins(0, 0, 0, 0)
        lay.addWidget(self.param_host)

        ed2 = QFormLayout()
        self.direction_combo = QComboBox()
        self.direction_combo.addItem("Ascending (A→Z, 1→9)", False)
        self.direction_combo.addItem("Descending (Z→A, 9→1)", True)
        self.direction_combo.currentIndexChanged.connect(self._editor_changed)
        ed2.addRow("Direction", self.direction_combo)
        self.nulls_combo = QComboBox()
        self.nulls_combo.addItem("Empty values last", False)
        self.nulls_combo.addItem("Empty values first", True)
        self.nulls_combo.currentIndexChanged.connect(self._editor_changed)
        ed2.addRow("Empty values", self.nulls_combo)
        self.text_mode_combo = QComboBox()
        for key, label in C.TEXT_MODE_OPTIONS:
            self.text_mode_combo.addItem(label, key)
        self.text_mode_combo.currentIndexChanged.connect(self._editor_changed)
        self.text_mode_label = QLabel("Text order")
        ed2.addRow(self.text_mode_label, self.text_mode_combo)
        self.locale_combo = QComboBox()
        self.locale_combo.setEditable(True)
        for code in LOCALES:
            self.locale_combo.addItem(code or "System language", code)
        self.locale_combo.currentTextChanged.connect(self._editor_changed)
        self.locale_label = QLabel("Language")
        ed2.addRow(self.locale_label, self.locale_combo)
        lay.addLayout(ed2)
        self.panel_lay.addWidget(box)

    def _build_groups(self):
        box = _group("Group by (sort and number within groups)")
        form = QFormLayout(box)
        self.partition_fields = CheckList()
        self.partition_fields.changed.connect(self._settings_changed)
        form.addRow("Fields", self.partition_fields)
        self.partition_expr = ExpressionEdit(self._field_names, "optional expression")
        self.partition_expr.changed.connect(self._settings_changed)
        form.addRow("or expression", self.partition_expr)
        self.partition_order = QComboBox()
        for key, label in C.PARTITION_ORDERS:
            self.partition_order.addItem(label, key)
        self.partition_order.currentIndexChanged.connect(self._settings_changed)
        form.addRow("Group order", self.partition_order)
        self.panel_lay.addWidget(box)

    def _build_numbering(self):
        box = _group("Numbering")
        grid = QGridLayout(box)
        grid.addWidget(QLabel("Order field"), 0, 0)
        self.field_name = QLineEdit("sort_order")
        self.field_name.textChanged.connect(self._numbering_changed)
        grid.addWidget(self.field_name, 0, 1, 1, 3)
        grid.addWidget(QLabel("Mode"), 1, 0)
        self.mode_combo = QComboBox()
        for key, label in C.RANK_MODES:
            self.mode_combo.addItem(label, key)
        self.mode_combo.currentIndexChanged.connect(self._numbering_changed)
        grid.addWidget(self.mode_combo, 1, 1, 1, 3)
        grid.addWidget(QLabel("Start"), 2, 0)
        self.start_spin = QSpinBox()
        self.start_spin.setRange(-10 ** 9, 10 ** 9)
        self.start_spin.setValue(1)
        self.start_spin.valueChanged.connect(self._numbering_changed)
        grid.addWidget(self.start_spin, 2, 1)
        grid.addWidget(QLabel("Step"), 2, 2)
        self.step_spin = QSpinBox()
        self.step_spin.setRange(-10 ** 6, 10 ** 6)
        self.step_spin.setValue(1)
        self.step_spin.valueChanged.connect(self._numbering_changed)
        grid.addWidget(self.step_spin, 2, 3)
        self.restart_check = QCheckBox("Restart numbering in each group")
        self.restart_check.setChecked(True)
        self.restart_check.toggled.connect(self._numbering_changed)
        grid.addWidget(self.restart_check, 3, 0, 1, 4)
        grid.addWidget(QLabel("ID template"), 4, 0)
        self.template_edit = QLineEdit()
        self.template_edit.setPlaceholderText("optional, e.g. {group}-P{n:03d}")
        self.template_edit.setToolTip("{n} number · {seq} running number · {group} group · "
                                      "{@FIELD} field value · format like {n:04d}")
        self.template_edit.textChanged.connect(self._numbering_changed)
        grid.addWidget(self.template_edit, 4, 1, 1, 3)
        self.template_sample = QLabel()
        self.template_sample.setStyleSheet("color: palette(placeholder-text);")
        grid.addWidget(self.template_sample, 5, 1, 1, 3)
        self.group_field_check = QCheckBox("Also write group to")
        self.group_field_name = QLineEdit("sort_group")
        self.group_field_check.toggled.connect(self._numbering_changed)
        self.group_field_name.textChanged.connect(self._numbering_changed)
        grid.addWidget(self.group_field_check, 6, 0, 1, 2)
        grid.addWidget(self.group_field_name, 6, 2, 1, 2)
        self.value_field_check = QCheckBox("Also write level-1 value to")
        self.value_field_name = QLineEdit("sort_value")
        self.value_field_check.toggled.connect(self._numbering_changed)
        self.value_field_name.textChanged.connect(self._numbering_changed)
        grid.addWidget(self.value_field_check, 7, 0, 1, 2)
        grid.addWidget(self.value_field_name, 7, 2, 1, 2)
        self.panel_lay.addWidget(box)

    def _build_output(self):
        box = _group("Output")
        form = QFormLayout(box)
        row = QHBoxLayout()
        self.out_path = QLineEdit()
        self.out_path.setPlaceholderText("Choose where to save the sorted copy")
        out_browse = QPushButton("…")
        out_browse.setFixedWidth(32)
        out_browse.clicked.connect(self._browse_output)
        row.addWidget(self.out_path, 1)
        row.addWidget(out_browse)
        form.addRow("Save to", row)
        self.out_layer = QLineEdit()
        self.out_layer.setPlaceholderText("layer name inside the GeoPackage")
        form.addRow("Layer name", self.out_layer)
        self.out_sorted = QRadioButton("Rows in sorted order")
        self.out_original = QRadioButton("Keep the original row order (only add the fields)")
        self.out_sorted.setChecked(True)
        form.addRow("", self.out_sorted)
        form.addRow("", self.out_original)
        self.out_path_layer = QCheckBox("Also save the sequence path (line through the features)")
        form.addRow("", self.out_path_layer)
        self.out_open = QCheckBox("Open the folder after saving")
        form.addRow("", self.out_open)
        self.out_path.textChanged.connect(self._output_changed)
        self.panel_lay.addWidget(box)

    def _build_presets(self):
        box = _group("Presets and sharing")
        lay = QVBoxLayout(box)
        row = QHBoxLayout()
        self.preset_combo = QComboBox()
        row.addWidget(self.preset_combo, 1)
        for text, slot in (("Load", self._load_preset), ("Save as…", self._save_preset),
                           ("Delete", self._delete_preset)):
            b = QPushButton(text)
            b.clicked.connect(slot)
            row.addWidget(b)
        lay.addLayout(row)
        row2 = QHBoxLayout()
        copy_btn = QPushButton("Copy spec")
        copy_btn.setToolTip("Copy the settings as JSON (works in the QGIS plugin's "
                            "Processing ▸ SORT ▸ Sort features)")
        copy_btn.clicked.connect(self._copy_spec)
        paste_btn = QPushButton("Paste spec")
        paste_btn.clicked.connect(self._paste_spec)
        row2.addWidget(copy_btn)
        row2.addWidget(paste_btn)
        row2.addStretch(1)
        lay.addLayout(row2)
        self.panel_lay.addWidget(box)
        self._refresh_presets()

    def _build_menu(self):
        m = self.menuBar().addMenu("&File")
        a = QAction("&Open layer…", self)
        a.setShortcut(QKeySequence.StandardKey.Open)
        a.triggered.connect(self.browse_input)
        m.addAction(a)
        a = QAction("Open &settings (JSON)…", self)
        a.triggered.connect(self._open_spec_file)
        m.addAction(a)
        a = QAction("Save settings (&JSON)…", self)
        a.triggered.connect(self._save_spec_file)
        m.addAction(a)
        m.addSeparator()
        a = QAction("Save &result", self)
        a.triggered.connect(self.save_result)
        m.addAction(a)
        a = QAction("Export the order &table (CSV)…", self)
        a.triggered.connect(self._export_csv)
        m.addAction(a)
        m.addSeparator()
        a = QAction("E&xit", self)
        a.setShortcut(QKeySequence.StandardKey.Quit)
        a.triggered.connect(self.close)
        m.addAction(a)
        h = self.menuBar().addMenu("&Help")
        a = QAction("Expression help", self)
        a.triggered.connect(self._expression_help)
        h.addAction(a)
        a = QAction("Project page", self)
        a.triggered.connect(lambda: QDesktopServices.openUrl(QUrl(DOCS_URL)))
        h.addAction(a)
        a = QAction("About SORT Desktop", self)
        a.triggered.connect(self._about)
        h.addAction(a)

    # ------------------------------------------------------------------ input
    def _last_dir(self):
        return self.settings.value("last_dir", os.path.expanduser("~"))

    def browse_input(self):
        from .data import VECTOR_FILTER
        path, _ = QFileDialog.getOpenFileName(self, "Open a vector layer", self._last_dir(),
                                              VECTOR_FILTER)
        if path:
            self.open_path(path)

    def open_path(self, path, layer=None):
        if not path:
            return
        try:
            layers = list_layers(path)
        except DataError as e:
            self._message(str(e), "warning")
            return
        self.settings.setValue("last_dir", os.path.dirname(path))
        self.path_edit.setText(path)
        self.layer_combo.blockSignals(True)
        self.layer_combo.clear()
        for name, gtype in layers:
            self.layer_combo.addItem("%s  (%s)" % (name, gtype), name)
        idx = self.layer_combo.findData(layer) if layer else 0
        self.layer_combo.setCurrentIndex(max(0, idx))
        self.layer_combo.blockSignals(False)
        self.layer_combo.setEnabled(len(layers) > 1)
        self._layer_chosen()

    def _layer_chosen(self):
        path = self.path_edit.text().strip()
        layer = self.layer_combo.currentData()
        if not path or layer is None:
            return
        QApplication.setOverrideCursor(Qt.CursorShape.WaitCursor)
        try:
            source = read_vector(path, layer)
        except DataError as e:
            QApplication.restoreOverrideCursor()
            self._message(str(e), "warning")
            return
        QApplication.restoreOverrideCursor()
        self.source = source
        self.settings.setValue("last_input", make_ref(path, layer))
        info = "%d feature(s) · %s · %s" % (len(source), source.geom_type_text or "no geometry",
                                            source.crs_label())
        if source.notes:
            info += "\n" + "\n".join(source.notes)
        self.layer_info.setText(info)
        self.canvas.set_geometries(source.geometries)
        checked = self.partition_fields.checked()
        self.partition_fields.set_items(source.fields, checked)
        self.partition_expr._validate()
        self._select_level(self._editing_level)   # rebuild field combos
        self._default_output()
        self._numbering_changed()
        self._log("Opened %s ▸ %s (%d features, %s)" % (os.path.basename(path), source.name,
                                                       len(source), source.crs_label()))
        for n in source.notes:
            self._log("  note: " + n)
        self._invalidate()

    def _default_output(self):
        if self.source is None:
            return
        folder = os.path.dirname(self.source.path)
        base = self.source.name
        self.out_path.setText(os.path.join(folder, "%s_sorted.gpkg" % base))
        self.out_layer.setText("%s_sorted" % base)

    def _field_names(self):
        return list(self.source.fields) if self.source is not None else []

    # -- context for ParamForm ------------------------------------------------------
    def fields(self):
        return self._field_names()

    def last_dir(self):
        return self._last_dir()

    def layer_refs(self, kind=None):
        """Other layers in the input file, for reference-layer combos."""
        if self.source is None:
            return []
        out = []
        try:
            for name, gtype in list_layers(self.source.path):
                if self.source.layer and name == self.source.layer:
                    continue
                if kind == "line" and "line" not in gtype.lower():
                    continue
                out.append(make_ref(self.source.path, name))
        except DataError:
            pass
        return out

    def field_values(self, text):
        if self.source is None or not text:
            self._message("Set the field or expression first.", "info")
            return None
        try:
            expr = Expression(text)
            expr.check_fields(self.source.fields)
        except ExpressionError as e:
            self._message(str(e), "warning")
            return None
        seen = []
        cols = list(self.source.attributes.columns)
        for i, row in enumerate(self.source.attributes.itertuples(index=False, name=None)):
            attrs = {c: py_value(v) for c, v in zip(cols, row)}
            try:
                v = expr.evaluate({"attrs": attrs, "fid": self.source.fids[i],
                                   "geom": self.source.geometries[i], "row_number": i + 1})
            except ExpressionError:
                continue
            if v is not None and str(v) not in seen:
                seen.append(str(v))
            if len(seen) > 500:
                break
        return seen

    def pick_point(self, callback):
        if self.source is None:
            return
        self.tabs.setCurrentIndex(0)
        self.statusBar().showMessage("Click a point on the map (Esc to cancel)")

        def done(x, y):
            callback(x, y)
            self.statusBar().showMessage("Point set: %.3f, %.3f" % (x, y), 5000)
        self.canvas.setFocus()
        self.canvas.start_pick(done)

    # ------------------------------------------------------------------ levels
    def _add_level(self, level=None):
        if level is None or isinstance(level, bool):
            level = S.new_level("attribute")
        self.levels.append(level)
        self._refresh_level_list()
        self.level_list.setCurrentRow(len(self.levels) - 1)
        self._settings_changed()

    def _remove_level(self):
        row = self.level_list.currentRow()
        if row < 0:
            return
        del self.levels[row]
        self._editing_level = -1
        if not self.levels:
            self.levels.append(S.new_level("attribute"))
        self._refresh_level_list()
        self.level_list.setCurrentRow(min(row, len(self.levels) - 1))
        self._select_level(self.level_list.currentRow())
        self._settings_changed()

    def _move_level(self, delta):
        row = self.level_list.currentRow()
        new = row + delta
        if row < 0 or not (0 <= new < len(self.levels)):
            return
        self.levels[row], self.levels[new] = self.levels[new], self.levels[row]
        self._refresh_level_list()
        self.level_list.setCurrentRow(new)
        self._settings_changed()

    def _duplicate_level(self):
        row = self.level_list.currentRow()
        if row >= 0:
            self._add_level(S.clone(self.levels[row]))

    def _refresh_level_list(self):
        self.level_list.blockSignals(True)
        self.level_list.clear()
        for i, lv in enumerate(self.levels, 1):
            self.level_list.addItem(QListWidgetItem("%d. %s" % (i, describe(lv))))
        self.level_list.blockSignals(False)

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
            self.text_mode_combo.setCurrentIndex(max(0, self.text_mode_combo.findData(lv["text_mode"])))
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
                self.criterion_combo.addItem(cdef["label"], key)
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
        self.param_form = ParamForm(cdef["params"], self)
        self.param_form.changed.connect(self._editor_changed)
        _compact_combos(self.param_form)
        self.param_host_lay.addWidget(self.param_form)
        self.help_label.setText(cdef["help"] or "")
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
        lv["locale"] = "" if text == "System language" else text
        self._update_text_widgets(lv["criterion"])
        item = self.level_list.item(self._editing_level)
        if item is not None:
            item.setText("%d. %s" % (self._editing_level + 1, describe(lv)))
        self._settings_changed()

    # ------------------------------------------------------------------ numbering / output
    def _numbering_changed(self, *args):
        tpl = self.template_edit.text()
        names = self._field_names() or None
        problems = numbering.validate_template(tpl, names)
        if not tpl:
            self.template_sample.setText("")
        elif problems:
            self.template_sample.setText("⚠ " + "; ".join(problems))
        else:
            attrs = {}
            if self.source is not None and len(self.source):
                row = self.source.attributes.iloc[0]
                attrs = {n: py_value(row[n]) for n in numbering.template_fields(tpl)
                         if n in self.source.fields}
            sample = numbering.format_template(tpl, self.start_spin.value(),
                                               self.start_spin.value(), "A", attrs)
            self.template_sample.setText("Example: %s" % sample)
        self._settings_changed()

    def _output_changed(self):
        is_gpkg = self.out_path.text().strip().lower().endswith(".gpkg")
        self.out_layer.setEnabled(is_gpkg)

    def _browse_output(self):
        start = self.out_path.text().strip() or self._last_dir()
        path, flt = QFileDialog.getSaveFileName(self, "Save the sorted copy", start,
                                                writers.SAVE_FILTER,
                                                options=QFileDialog.Option.DontConfirmOverwrite)
        if path:
            if not os.path.splitext(path)[1]:
                ext = {"GeoPackage": ".gpkg", "Shapefile": ".shp", "GeoJSON": ".geojson",
                       "FlatGeobuf": ".fgb", "CSV": ".csv"}
                path += next((v for k, v in ext.items() if flt.startswith(k)), ".gpkg")
            self.out_path.setText(path)

    # ------------------------------------------------------------------ spec <-> UI
    def current_spec(self):
        spec = S.new_spec()
        spec["levels"] = S.clone(self.levels)
        spec["partition"]["fields"] = self.partition_fields.checked()
        spec["partition"]["expression"] = self.partition_expr.text()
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
        self._loading = True
        try:
            self.levels = spec["levels"]
            self._refresh_level_list()
            part = spec["partition"]
            self.partition_fields.set_checked(part["fields"])
            self.partition_expr.setText(part["expression"])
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
        finally:
            self._loading = False
        if self.levels:
            self.level_list.setCurrentRow(0)
            self._select_level(0)
        self._numbering_changed()

    # ------------------------------------------------------------------ presets
    def _refresh_presets(self):
        self.preset_combo.clear()
        for name, path, builtin in presets.list_presets():
            self.preset_combo.addItem(("★ " if builtin else "") + name, (path, builtin))

    def _load_preset(self):
        data = self.preset_combo.currentData()
        if not data:
            return
        try:
            self.load_spec(presets.load(data[0]))
        except (OSError, ValueError, S.SpecError) as e:
            self._message("Could not load the preset: %s" % e, "warning")
            return
        self._message("Preset loaded. Check the fields and layers it needs.", "info")

    def _save_preset(self):
        name, ok = QInputDialog.getText(self, "Save preset", "Preset name")
        if ok and name.strip():
            presets.save(name.strip(), self.current_spec())
            self._refresh_presets()
            self.preset_combo.setCurrentIndex(self.preset_combo.findText(name.strip()))

    def _delete_preset(self):
        data = self.preset_combo.currentData()
        if not data:
            return
        if data[1]:
            self._message("Built-in presets cannot be deleted.", "warning")
            return
        presets.delete(data[0])
        self._refresh_presets()

    def _copy_spec(self):
        QGuiApplication.clipboard().setText(S.to_json(self.current_spec()))
        self._message("Settings copied to the clipboard as JSON.", "info")

    def _paste_spec(self):
        try:
            self.load_spec(QGuiApplication.clipboard().text())
        except S.SpecError as e:
            self._message("The clipboard does not hold SORT settings: %s" % e, "warning")

    def _open_spec_file(self):
        path, _ = QFileDialog.getOpenFileName(self, "Open SORT settings", self._last_dir(),
                                              "JSON (*.json)")
        if path:
            try:
                with open(path, encoding="utf-8") as fh:
                    self.load_spec(json.load(fh))
            except (OSError, ValueError, S.SpecError) as e:
                self._message("Could not open %s: %s" % (os.path.basename(path), e), "warning")

    def _save_spec_file(self):
        path, _ = QFileDialog.getSaveFileName(self, "Save SORT settings", self._last_dir(),
                                              "JSON (*.json)")
        if path:
            if not path.lower().endswith(".json"):
                path += ".json"
            with open(path, "w", encoding="utf-8") as fh:
                fh.write(S.to_json(self.current_spec()))

    # ------------------------------------------------------------------ running
    def _settings_changed(self, *args):
        if self._loading:
            return
        self._invalidate()
        if (self.live_check.isChecked() and self.source is not None
                and len(self.source) <= LIVE_LIMIT):
            self._live_timer.start()

    def _invalidate(self):
        if self.outcome is not None:
            self.outcome = None
            self.canvas.clear_order()
            self.result_label.setText("Settings changed. Press Preview to update.")

    def _live_preview(self):
        if self.thread is not None:
            self._live_timer.start()
            return
        self._start(quiet=True)

    def preview(self):
        self._start(quiet=False)

    def _validated_spec(self, quiet):
        if self.source is None:
            if not quiet:
                self._message("Open a layer first.", "warning")
            return None
        spec = self.current_spec()
        try:
            return S.normalize(spec)
        except S.SpecError as e:
            if quiet:
                self.result_label.setText("⚠ %s" % e)
            else:
                self._message(str(e), "warning")
            return None

    def _start(self, quiet=False, after=None):
        if self.thread is not None:
            return
        spec = self._validated_spec(quiet)
        if spec is None:
            return
        self._after_run = after
        self._run_quiet = quiet
        self.progress.setValue(0)
        self.preview_btn.setEnabled(False)
        self.save_btn.setEnabled(False)
        self.cancel_btn.setEnabled(True)
        self.result_label.setText("Sorting…")
        self.thread = QThread(self)
        self.worker = SortWorker(self.source, spec)
        self.worker.moveToThread(self.thread)
        self.thread.started.connect(self.worker.run)
        self.worker.progress.connect(self._on_progress)
        self.worker.finished.connect(self._run_finished)
        self.worker.failed.connect(self._run_failed)
        self.worker.finished.connect(self.thread.quit)
        self.worker.failed.connect(self.thread.quit)
        self.thread.finished.connect(self._thread_done)
        self._running_spec = spec
        self.thread.start()

    def _on_progress(self, value):
        self.progress.setValue(int(value))

    def _thread_done(self):
        self.thread.deleteLater()
        self.worker.deleteLater()
        self.thread = None
        self.worker = None
        self.preview_btn.setEnabled(True)
        self.save_btn.setEnabled(True)
        self.cancel_btn.setEnabled(False)
        after, self._after_run = self._after_run, None
        if after is not None and self.outcome is not None:
            after()

    def _cancel(self):
        if self.worker is not None:
            self.worker.cancel()

    def _run_finished(self, outcome):
        self.outcome = outcome
        self.outcome_spec = self._running_spec
        self.progress.setValue(100)
        self.canvas.set_order(outcome)
        self.model.set_result(self.source, outcome)
        self.table.resizeColumnsToContents()
        text = outcome.summary()
        if outcome.warnings:
            text += "\n⚠ " + "\n⚠ ".join(outcome.warnings[:3])
        self.result_label.setText(text)
        self._log("Sorted: " + outcome.summary())
        for w in outcome.warnings:
            self._log("  warning: " + w)

    def _run_failed(self, kind, message):
        self.progress.setValue(0)
        self._after_run = None
        if kind == "cancelled":
            self.result_label.setText("Cancelled.")
            return
        self.result_label.setText("⚠ " + message.splitlines()[0])
        self._log(("Problem: " if kind == "setup" else "Error: ") + message)
        if not self._run_quiet or kind == "error":
            self._message(message if kind == "setup" else
                          "Unexpected error: %s\n(details in the Log tab)" % message.splitlines()[0],
                          "warning")

    # ------------------------------------------------------------------ saving
    def save_result(self):
        if self.source is None:
            self._message("Open a layer first.", "warning")
            return
        path = self.out_path.text().strip()
        if not path:
            self._browse_output()
            path = self.out_path.text().strip()
            if not path:
                return
        spec = self._validated_spec(False)
        if spec is None:
            return
        if self.outcome is None or self.outcome_spec != spec:
            self._start(quiet=False, after=self._write)
        else:
            self._write()

    def _write(self):
        path = self.out_path.text().strip()
        layer = self.out_layer.text().strip() or None
        ext = os.path.splitext(path)[1].lower()
        if os.path.exists(path) and ext != ".gpkg":
            r = QMessageBox.question(self, APP_NAME, "%s already exists. Replace it?"
                                     % os.path.basename(path))
            if r != QMessageBox.StandardButton.Yes:
                return
        if ext == ".gpkg" and os.path.exists(path):
            try:
                existing = [n for n, _ in list_layers(path)]
            except DataError:
                existing = []
            target = layer or os.path.splitext(os.path.basename(path))[0]
            if target in existing:
                r = QMessageBox.question(self, APP_NAME, "Layer '%s' already exists in %s. "
                                         "Replace it?" % (target, os.path.basename(path)))
                if r != QMessageBox.StandardButton.Yes:
                    return
        notes = []
        try:
            writers.save_result(self.source, self.outcome_spec, self.outcome, path, layer,
                                sorted_rows=self.out_sorted.isChecked())
            notes.append("Saved %s" % (path if ext != ".gpkg" else "%s ▸ %s" % (
                path, layer or os.path.splitext(os.path.basename(path))[0])))
            if self.out_path_layer.isChecked() and self.source.has_geometry:
                where = writers.save_sequence_path(
                    self.outcome, self.source.crs, path if ext != ".csv" else
                    os.path.splitext(path)[0] + ".gpkg",
                    layer_name="%s_path" % (layer or self.source.name))
                notes.append("Sequence path: %s" % where)
        except writers.WriteError as e:
            self._message(str(e), "warning")
            return
        for n in notes:
            self._log(n)
        self.result_label.setText("\n".join(notes))
        self.statusBar().showMessage(notes[0], 8000)
        if self.out_open.isChecked():
            QDesktopServices.openUrl(QUrl.fromLocalFile(os.path.dirname(os.path.abspath(path))))

    def _export_csv(self):
        if self.outcome is None:
            self._message("Preview first, then export the order table.", "info")
            return
        start = os.path.splitext(self.out_path.text().strip() or "order")[0] + "_order.csv"
        path, _ = QFileDialog.getSaveFileName(self, "Export the order table", start, "CSV (*.csv)")
        if path:
            try:
                writers.save_result(self.source, self.outcome_spec, self.outcome, path)
                self._log("Saved %s" % path)
            except writers.WriteError as e:
                self._message(str(e), "warning")

    # ------------------------------------------------------------------ misc
    def _canvas_options(self):
        self.canvas.show_path = self.show_path.isChecked()
        self.canvas.show_labels = self.show_labels.isChecked()
        self.canvas.update()

    def _show_coords(self, x, y):
        self.coord_label.setText("%.3f, %.3f" % (x, y))

    def _log(self, text):
        self.log.appendPlainText(text)

    def _message(self, text, level="info"):
        if level == "warning":
            QMessageBox.warning(self, APP_NAME, text)
        else:
            self.statusBar().showMessage(text, 6000)

    def _expression_help(self):
        from .widgets import _EXPR_HELP
        QMessageBox.information(self, "Expressions", _EXPR_HELP)

    def _about(self):
        QMessageBox.about(
            self, "About SORT Desktop",
            "<b>SORT Desktop %s</b><br>Spatial Ordering &amp; Ranking Toolkit<br><br>"
            "Sort, number and sequence vector features by any criterion, without QGIS. "
            "Uses the same engine and presets as the SORT plugin for QGIS.<br><br>"
            "Language-aware text sorting: %s<br><br>"
            "© 2026 Mustafa Mohammedain · GPL-2.0-or-later<br>"
            "<a href='%s'>%s</a>" % (__version__,
                                     "available" if qt_collation_available() else "not available",
                                     DOCS_URL, DOCS_URL))

    def _restore(self):
        geo = self.settings.value("geometry")
        if geo is not None:
            self.restoreGeometry(geo)
        else:
            self.resize(1320, 860)
        text = self.settings.value("spec", "")
        try:
            if text:
                self.load_spec(json.loads(text))
        except (ValueError, S.SpecError):
            self.levels = []
        if not self.levels:
            self._loading = True
            self.levels = [S.new_level("attribute")]
            self._refresh_level_list()
            self._loading = False
            self.level_list.setCurrentRow(0)
            self._select_level(0)
        self.live_check.setChecked(self.settings.value("live", "true") in (True, "true"))
        self._output_changed()
        last = self.settings.value("last_input", "")
        if last:
            from .data import parse_ref
            path, layer = parse_ref(last)
            if os.path.exists(path):
                QTimer.singleShot(0, lambda: self.open_path(path, layer))

    def closeEvent(self, event):  # noqa: N802
        if self.worker is not None:
            self.worker.cancel()
        if self.thread is not None:
            self.thread.quit()
            self.thread.wait(3000)
        self.settings.setValue("geometry", self.saveGeometry())
        self.settings.setValue("spec", S.to_json(self.current_spec(), indent=None))
        self.settings.setValue("live", self.live_check.isChecked())
        super().closeEvent(event)


def main(argv=None):
    argv = list(sys.argv if argv is None else argv)
    app = QApplication(argv)
    app.setApplicationName(APP_NAME)
    app.setOrganizationName(ORG)
    app.setApplicationVersion(__version__)
    if os.path.exists(ICON):
        app.setWindowIcon(QIcon(ICON))
    win = MainWindow()
    win.show()
    args = [a for a in argv[1:] if not a.startswith("-")]
    if args:
        from .data import parse_ref
        path, layer = parse_ref(args[0])
        QTimer.singleShot(0, lambda: win.open_path(path, layer))
    return app.exec()
