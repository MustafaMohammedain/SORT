# -*- coding: utf-8 -*-
"""SORT Desktop main window — reorganized Simple/Advanced UX with Raster Optimizer theme."""

import json
import os
import sys
import traceback

from PySide6.QtCore import (
    QAbstractTableModel,
    QModelIndex,
    QObject,
    QSettings,
    QSize,
    Qt,
    QThread,
    QTimer,
    QUrl,
    Signal,
)
from PySide6.QtGui import QDesktopServices, QFont, QGuiApplication, QIcon, QKeySequence, QShortcut
from PySide6.QtWidgets import (
    QApplication,
    QButtonGroup,
    QCheckBox,
    QComboBox,
    QDoubleSpinBox,
    QFileDialog,
    QFormLayout,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QHeaderView,
    QInputDialog,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QMainWindow,
    QMenu,
    QMessageBox,
    QPlainTextEdit,
    QProgressBar,
    QPushButton,
    QRadioButton,
    QScrollArea,
    QSpinBox,
    QStackedWidget,
    QTableView,
    QToolButton,
    QVBoxLayout,
    QWidget,
)

from sort_toolkit.core import criteria as C
from sort_toolkit.core import numbering
from sort_toolkit.core import spec as S
from sort_toolkit.core.collation import qt_collation_available

from . import __version__, presets, theme, writers
from .canvas import MapCanvas
from .data import DataError, list_layers, make_ref, py_value, read_vector
from .expressions import Expression, ExpressionError
from .runner import CancelledError, SortSetupError, run_sort
from .ui_components import (
    EmptyStartCard,
    FoldCard,
    HelpBadge,
    PresetsDialog,
    QuickSortRail,
    SegmentedControl,
    SettingsDialog,
)
from .widgets import CheckList, ExpressionEdit, ParamForm, ref_label

APP_NAME = "SORT Desktop"
ORG = "GeoTools"
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
ICON = os.path.join(ROOT, "sort_toolkit", "resources", "sort.svg")
LOCAL_DOCS = os.path.join(ROOT, "docs", "index.html")
DOCS_URL = "https://mustafamohammedain.github.io/sort/"
SAMPLE_SIMPLE = os.path.join(ROOT, "sample_data", "points_simple.gpkg")
SAMPLE_PACK = os.path.join(ROOT, "sample_data", "sort_demo_pack.gpkg")
SAMPLE_NE_PLACES = os.path.join(ROOT, "sample_data", "natural_earth", "ne_110m_populated_places.geojson")
SAMPLE_NE_COUNTRIES = os.path.join(ROOT, "sample_data", "natural_earth", "ne_110m_admin_0_countries.geojson")
PRESETS_DIR = os.path.join(ROOT, "sort_toolkit", "resources", "presets")
LOCALES = ["", "en", "fr", "de", "es", "it", "pt", "nl", "sv", "tr"]
LIVE_LIMIT = 20000  # features; above this the preview runs only on demand


def tr(text):
    return text


def _bundled_samples():
    """Return list of (label, path, layer, preset_file) for existing sample datasets."""
    candidates = [
        ("Simple Points — 20 points (East / North)", SAMPLE_SIMPLE, "points_simple", ""),
        ("Parcels by Block — 24 polygons (Group & IDs)", SAMPLE_PACK, "parcels", "02_parcels_within_blocks.json"),
        ("Map Sheets — 48 tilted sheets (Grid zig-zag)", SAMPLE_PACK, "rotated_map_sheets", "01_map_sheets_serpentine.json"),
        ("Survey Stations — 36 points along road (Chainage)", SAMPLE_PACK, "survey_points_3d", "03_survey_by_chainage.json"),
        ("Flight Strips — 30 UAV frames (Columns)", SAMPLE_PACK, "flight_strips", "08_flight_strips.json"),
        ("Landmarks — 16 radial points (Clockwise)", SAMPLE_PACK, "landmarks_radial", "05_clockwise_around_centre.json"),
        ("World Cities — 243 points (Natural Earth)", SAMPLE_NE_PLACES, "", ""),
        ("World Countries — 177 polygons (Largest first)", SAMPLE_NE_COUNTRIES, "", "04_largest_first.json"),
    ]
    out = []
    pack_layers = None
    for label, path, layer, preset_file in candidates:
        if not os.path.exists(path):
            continue
        if path == SAMPLE_PACK and layer:
            if pack_layers is None:
                try:
                    pack_layers = {n for n, _ in list_layers(path)}
                except DataError:
                    pack_layers = set()
            if layer not in pack_layers:
                continue
        out.append((label, path, layer, preset_file))
    return out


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
        self._head = ["Order", "Key 1", "fid"]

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


def _compact_combos(widget):
    """Let combo boxes shrink with the panel instead of forcing a scroll bar."""
    for cb in widget.findChildren(QComboBox):
        cb.setSizeAdjustPolicy(QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon)
        cb.setMinimumContentsLength(6)
        cb.setMinimumWidth(0)


def describe(level):
    """Level summary with reference paths shortened to file ▸ layer."""
    lv = S.clone(level)
    if lv["params"].get("layer"):
        lv["params"]["layer"] = ref_label(lv["params"]["layer"])
    return S.describe_level(lv)


# ============================================================================
# main window
# ============================================================================
class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle(APP_NAME)
        if os.path.exists(ICON):
            self.setWindowIcon(QIcon(ICON))
        self.setAcceptDrops(True)
        self.settings = QSettings(ORG, APP_NAME)
        self._theme_name = self.settings.value("theme", "light")
        if self._theme_name not in ("light", "dark"):
            self._theme_name = "light"
        self._param_help_on = False
        self._help_badges = []
        self._config_mode = "simple"  # "simple" | "advanced"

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
        self._live_timer.setInterval(400)
        self._live_timer.timeout.connect(self._live_preview)

        self._build()
        self._bind_shortcuts()
        self._apply_theme(self._theme_name)
        self._restore()

    def _help(self, title, body, tip=""):
        b = HelpBadge(title, body, tip)
        self._help_badges.append(b)
        b.setVisible(self._param_help_on)
        return b

    # ------------------------------------------------------------------ layout
    def _build(self):
        root = QWidget()
        root.setObjectName("RootCanvas")
        self.setCentralWidget(root)
        root_lay = QVBoxLayout(root)
        root_lay.setContentsMargins(12, 12, 12, 12)
        root_lay.setSpacing(12)

        # 1. Floating 3-pill top bar
        root_lay.addLayout(self._build_topbar())

        # 2. Main workspace grid: left (Stage + ActionBar) | right (Configure RecipeCard)
        work = QGridLayout()
        work.setContentsMargins(0, 0, 0, 0)
        work.setHorizontalSpacing(12)
        work.setVerticalSpacing(12)
        work.setColumnStretch(0, 1)
        work.setColumnStretch(1, 0)
        work.setRowStretch(0, 1)
        work.setRowStretch(1, 0)

        work.addWidget(self._build_stage(), 0, 0)
        work.addWidget(self._build_actionbar(), 1, 0)
        work.addWidget(self._build_recipe(), 0, 1, 2, 1)

        root_lay.addLayout(work, 1)

    def _build_topbar(self):
        bar = QHBoxLayout()
        bar.setContentsMargins(0, 0, 0, 0)
        bar.setSpacing(12)

        # Left pill: Brand
        brand = QFrame()
        brand.setObjectName("BrandPill")
        brand.setFixedHeight(44)
        bl = QHBoxLayout(brand)
        bl.setContentsMargins(10, 0, 16, 0)
        bl.setSpacing(8)
        if os.path.exists(ICON):
            ic = QLabel()
            ic.setPixmap(QIcon(ICON).pixmap(26, 26))
            bl.addWidget(ic)
        title = QLabel("SORT")
        title.setObjectName("BrandTitle")
        bl.addWidget(title)
        sub = QLabel("Spatial Ordering")
        sub.setProperty("role", "muted")
        bl.addWidget(sub)
        bar.addWidget(brand, 0)

        bar.addStretch(1)

        # Center pill: Stage view switcher (Map | Table | Log)
        mode_pill = QFrame()
        mode_pill.setObjectName("ModePill")
        mode_pill.setFixedHeight(44)
        ml = QHBoxLayout(mode_pill)
        ml.setContentsMargins(4, 4, 4, 4)
        ml.setSpacing(2)
        self._nav_group = QButtonGroup(self)
        self._nav_group.setExclusive(True)
        self._nav_btns = {}
        for idx, (key, label) in enumerate((("map", "Map"), ("table", "Table"), ("log", "Log"))):
            btn = QPushButton(label)
            btn.setCheckable(True)
            btn.setProperty("role", "nav-tab")
            btn.setCursor(Qt.CursorShape.PointingHandCursor)
            self._nav_group.addButton(btn, idx)
            self._nav_btns[key] = btn
            ml.addWidget(btn)
        self._nav_btns["map"].setChecked(True)
        self._nav_group.idClicked.connect(self._switch_stage_tab)
        bar.addWidget(mode_pill, 0)

        bar.addStretch(1)

        # Right pill: Presets, Param help (?), Settings, Help, Theme
        right = QFrame()
        right.setObjectName("RightPill")
        right.setFixedHeight(44)
        rl = QHBoxLayout(right)
        rl.setContentsMargins(6, 4, 6, 4)
        rl.setSpacing(2)

        self.btn_presets = QToolButton()
        self.btn_presets.setProperty("role", "ghost")
        self.btn_presets.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextBesideIcon)
        self.btn_presets.setText("Presets")
        self.btn_presets.setToolTip("Browse 8 built-in presets or manage your saved presets")
        self.btn_presets.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_presets.clicked.connect(self._open_presets_dialog)
        rl.addWidget(self.btn_presets)

        self.btn_phelp = QToolButton()
        self.btn_phelp.setProperty("role", "ghost")
        self.btn_phelp.setCheckable(True)
        self.btn_phelp.setText("?  Param help")
        self.btn_phelp.setToolTip("Show or hide inline '?' parameter help badges")
        self.btn_phelp.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_phelp.toggled.connect(self._toggle_param_help)
        rl.addWidget(self.btn_phelp)

        self.btn_settings = QToolButton()
        self.btn_settings.setProperty("role", "ghost")
        self.btn_settings.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextBesideIcon)
        self.btn_settings.setText("Settings")
        self.btn_settings.setToolTip("Copy/paste Processing JSON spec, CSV export & help")
        self.btn_settings.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_settings.clicked.connect(self._open_settings_dialog)
        rl.addWidget(self.btn_settings)

        self.btn_docs = QToolButton()
        self.btn_docs.setProperty("role", "ghost")
        self.btn_docs.setToolTip("Open SORT User Guide (F1)")
        self.btn_docs.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_docs.clicked.connect(self._open_docs)
        rl.addWidget(self.btn_docs)

        self.btn_theme = QToolButton()
        self.btn_theme.setProperty("role", "ghost")
        self.btn_theme.setToolTip("Switch Light / Dark theme")
        self.btn_theme.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_theme.clicked.connect(self._toggle_theme)
        rl.addWidget(self.btn_theme)

        bar.addWidget(right, 0)
        return bar

    def _build_stage(self):
        card = QFrame()
        card.setObjectName("StageCard")
        lay = QVBoxLayout(card)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(0)

        # Stage header bar (layer info + switcher + Open / Sample buttons)
        head = QFrame()
        head.setObjectName("StageHeader")
        head.setFixedHeight(52)
        hl = QHBoxLayout(head)
        hl.setContentsMargins(16, 0, 12, 0)
        hl.setSpacing(8)

        self.layer_badge = QLabel("No layer loaded")
        self.layer_badge.setProperty("role", "pill-badge")
        hl.addWidget(self.layer_badge, 0)

        self.layer_combo = QComboBox()
        self.layer_combo.setMaximumWidth(210)
        self.layer_combo.setVisible(False)
        self.layer_combo.currentIndexChanged.connect(self._layer_chosen)
        hl.addWidget(self.layer_combo, 0)

        self.layer_meta = QLabel("")
        self.layer_meta.setProperty("role", "muted")
        hl.addWidget(self.layer_meta, 1)

        samples = _bundled_samples()
        if samples:
            self.btn_sample_top = QPushButton("Samples")
            self.btn_sample_top.setCursor(Qt.CursorShape.PointingHandCursor)
            smenu = QMenu(self.btn_sample_top)
            for label, path, layer, preset_file in samples:
                act = smenu.addAction(label)
                act.triggered.connect(
                    lambda _chk=False, p=path, l=layer, pr=preset_file:
                    self._open_sample(p, l, pr)
                )
            self.btn_sample_top.setMenu(smenu)
            hl.addWidget(self.btn_sample_top, 0)

        self.btn_open_top = QPushButton("Open layer…")
        self.btn_open_top.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_open_top.clicked.connect(self.browse_input)
        hl.addWidget(self.btn_open_top, 0)
        lay.addWidget(head)

        # Hidden path_edit kept for compatibility
        self.path_edit = QLineEdit()
        self.path_edit.setVisible(False)

        # Stage stack: 0 = EmptyStartCard, 1 = Map, 2 = Table, 3 = Log
        self.stage_stack = QStackedWidget()

        self.empty_card = EmptyStartCard(ICON, samples)
        self.empty_card.openRequested.connect(self.browse_input)
        self.empty_card.sampleSelected.connect(self._open_sample)
        self.stage_stack.addWidget(self.empty_card)

        # Map page
        map_page = QWidget()
        mlay = QVBoxLayout(map_page)
        mlay.setContentsMargins(0, 0, 0, 0)
        mlay.setSpacing(0)
        self.canvas = MapCanvas()
        self.canvas.mouseMoved.connect(self._show_coords)
        mlay.addWidget(self.canvas, 1)

        mfoot = QFrame()
        mfoot.setObjectName("MapFooter")
        mfoot.setFixedHeight(38)
        mfl = QHBoxLayout(mfoot)
        mfl.setContentsMargins(14, 0, 14, 0)
        mfl.setSpacing(12)
        self.show_path = QCheckBox("Path")
        self.show_path.setChecked(True)
        self.show_labels = QCheckBox("Numbers")
        self.show_labels.setChecked(True)
        self.show_path.toggled.connect(self._canvas_options)
        self.show_labels.toggled.connect(self._canvas_options)
        fit_btn = QPushButton("Zoom to fit")
        fit_btn.setProperty("role", "ghost")
        fit_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        fit_btn.clicked.connect(self.canvas.zoom_full)
        self.coord_label = QLabel("")
        self.coord_label.setProperty("role", "mono")
        mfl.addWidget(self.show_path)
        mfl.addWidget(self.show_labels)
        mfl.addWidget(fit_btn)
        mfl.addStretch(1)
        mfl.addWidget(self.coord_label)
        mlay.addWidget(mfoot)
        self.stage_stack.addWidget(map_page)

        # Table page
        self.table = QTableView()
        self.model = ResultModel(self)
        self.table.setModel(self.model)
        self.table.setAlternatingRowColors(True)
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Interactive)
        self.table.verticalHeader().setDefaultSectionSize(26)
        self.stage_stack.addWidget(self.table)

        # Log page
        log_wrap = QWidget()
        llay = QVBoxLayout(log_wrap)
        llay.setContentsMargins(12, 12, 12, 12)
        self.log = QPlainTextEdit()
        self.log.setObjectName("LogView")
        self.log.setReadOnly(True)
        llay.addWidget(self.log)
        self.stage_stack.addWidget(log_wrap)

        self.stage_stack.setCurrentIndex(0)
        lay.addWidget(self.stage_stack, 1)
        return card

    def _build_actionbar(self):
        bar = QFrame()
        bar.setObjectName("ActionBar")
        bar.setMinimumHeight(74)
        hl = QHBoxLayout(bar)
        hl.setContentsMargins(18, 12, 14, 12)
        hl.setSpacing(14)

        # Left summary + progress
        left = QVBoxLayout()
        left.setSpacing(4)
        self.action_title = QLabel("Ready to sort")
        self.action_title.setProperty("role", "sec-title")
        self.result_label = QLabel("Open a vector layer or try a sample to preview the sort order.")
        self.result_label.setProperty("role", "muted")
        self.result_label.setWordWrap(True)
        self.progress = QProgressBar()
        self.progress.setRange(0, 100)
        self.progress.setValue(0)
        self.progress.setTextVisible(False)
        self.progress.setVisible(False)
        left.addWidget(self.action_title)
        left.addWidget(self.result_label)
        left.addWidget(self.progress)
        hl.addLayout(left, 1)

        # Right controls
        self.live_check = QCheckBox("Live")
        self.live_check.setToolTip("Automatically refresh the preview when settings change "
                                   "(layers up to %d features)" % LIVE_LIMIT)
        self.live_check.setChecked(True)
        hl.addWidget(self.live_check)

        self.preview_btn = QPushButton("Preview")
        self.preview_btn.setToolTip("Sort and preview on map and table (F5)")
        self.preview_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.preview_btn.clicked.connect(self.preview)
        hl.addWidget(self.preview_btn)

        self.cancel_btn = QPushButton("Cancel")
        self.cancel_btn.setEnabled(False)
        self.cancel_btn.setVisible(False)
        self.cancel_btn.clicked.connect(self._cancel)
        hl.addWidget(self.cancel_btn)

        self.save_btn = QPushButton("Save Result")
        self.save_btn.setProperty("role", "big-primary")
        self.save_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.save_btn.setToolTip("Save the sorted layer and order field (Ctrl+S)")
        self.save_btn.clicked.connect(self.save_result)
        hl.addWidget(self.save_btn)
        return bar

    def _build_recipe(self):
        card = QFrame()
        card.setObjectName("RecipeCard")
        card.setFixedWidth(416)
        outer = QVBoxLayout(card)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)

        # Recipe header: Configure + Simple/Advanced toggle + Save preset link
        rhead = QFrame()
        rhead.setObjectName("RecipeHeader")
        rhead.setFixedHeight(52)
        rhl = QHBoxLayout(rhead)
        rhl.setContentsMargins(18, 0, 14, 0)
        rhl.setSpacing(8)
        t = QLabel("Configure")
        t.setProperty("role", "title")
        rhl.addWidget(t)
        rhl.addStretch(1)

        self.mode_seg = SegmentedControl([("simple", "Simple"), ("advanced", "Advanced")])
        self.mode_seg.setFixedWidth(154)
        self.mode_seg.currentChanged.connect(self._set_config_mode)
        rhl.addWidget(self.mode_seg)

        save_pre = QPushButton("+ Save")
        save_pre.setProperty("role", "link")
        save_pre.setToolTip("Save current configuration as a custom preset")
        save_pre.setCursor(Qt.CursorShape.PointingHandCursor)
        save_pre.clicked.connect(self._save_preset)
        rhl.addWidget(save_pre)
        outer.addWidget(rhead)

        # Scrollable recipe body
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        body = QWidget()
        body.setMaximumWidth(402)
        self.panel_lay = QVBoxLayout(body)
        self.panel_lay.setContentsMargins(16, 14, 16, 16)
        self.panel_lay.setSpacing(12)

        # 1. Quick Sort Rail (always at top for fast everyday access)
        qhead = QHBoxLayout()
        qhead.setSpacing(6)
        qlbl = QLabel("Quick sort")
        qlbl.setProperty("role", "sec-title")
        qhead.addWidget(qlbl)
        qhead.addWidget(self._help(
            "Quick Sort",
            "Pick one of the everyday sort modes (Easting/Northing, Field, Reading order, Size) "
            "or click Advanced to access all 21 criteria, expressions, road chainage, curves, and DEM sampling.",
            "Everything you choose here updates the exact same SORT specification used in QGIS."
        ))
        qhead.addStretch(1)
        self.panel_lay.addLayout(qhead)

        self.quick_rail = QuickSortRail(self._theme_name)
        self.quick_rail.selected.connect(self._quick_sort_picked)
        self.panel_lay.addWidget(self.quick_rail)

        # 2. Primary Sort Controls (Simple panel OR Advanced multi-level editor)
        self.sort_stack = QStackedWidget()
        self._simple_panel = self._build_simple_sort_panel()
        self._advanced_panel = self._build_advanced_sort_panel()
        self.sort_stack.addWidget(self._simple_panel)    # index 0
        self.sort_stack.addWidget(self._advanced_panel)  # index 1
        self.sort_stack.currentChanged.connect(self._fit_sort_stack)
        self.panel_lay.addWidget(self.sort_stack)

        # 3. Output & Order Field Card (always visible, compact)
        self.panel_lay.addWidget(self._build_output_card())

        # 4. Collapsible FoldCards (everything else neatly tucked away with live summaries)
        self._build_fold_groups()
        self._build_fold_numbering()
        self._build_fold_advanced_sort()
        self._build_fold_output_extras()

        self.panel_lay.addStretch(1)
        _compact_combos(body)
        scroll.setWidget(body)
        outer.addWidget(scroll, 1)
        return card

    # ---- Simple Sort Panel (E/N, Field, Reading, Size) ---------------------
    def _build_simple_sort_panel(self):
        box = QFrame()
        box.setObjectName("SubCard")
        lay = QVBoxLayout(box)
        lay.setContentsMargins(14, 12, 14, 12)
        lay.setSpacing(10)

        self.simple_pages = QStackedWidget()

        # Page 0: East / North (Coordinates)
        p_en = QWidget()
        enl = QVBoxLayout(p_en)
        enl.setContentsMargins(0, 0, 0, 0)
        enl.setSpacing(8)
        enl.addWidget(self._lbl_with_help("Sort by", "East / North / Height",
                      "Sort features by Easting (X), Northing (Y), or Height (Z).",
                      "Switch to Advanced to change the representative point or coordinate system."))
        self.q_en_axis = SegmentedControl([("x", "Easting (X)"), ("y", "Northing (Y)"), ("z", "Height (Z)")])
        self.q_en_axis.currentChanged.connect(self._simple_en_changed)
        enl.addWidget(self.q_en_axis)

        enl.addWidget(QLabel("Order"))
        self.q_en_dir = SegmentedControl([(False, "West → East"), (True, "East → West")])
        self.q_en_dir.currentChanged.connect(self._simple_en_changed)
        enl.addWidget(self.q_en_dir)

        enl.addWidget(self._lbl_with_help("Then by (optional)", "Tie-Breaker",
                      "If two features have the same coordinate, break ties along the other direction."))
        self.q_en_tie = SegmentedControl([("none", "None"), ("y_desc", "N → S"), ("y_asc", "S → N"), ("x_asc", "W → E")])
        self.q_en_tie.currentChanged.connect(self._simple_en_changed)
        enl.addWidget(self.q_en_tie)
        self.simple_pages.addWidget(p_en)

        # Page 1: Field
        p_fld = QWidget()
        fl = QVBoxLayout(p_fld)
        fl.setContentsMargins(0, 0, 0, 0)
        fl.setSpacing(8)
        fl.addWidget(QLabel("Column"))
        self.q_field_combo = QComboBox()
        self.q_field_combo.currentIndexChanged.connect(self._simple_field_changed)
        fl.addWidget(self.q_field_combo)
        fl.addWidget(QLabel("Order"))
        self.q_field_dir = SegmentedControl([(False, "A → Z  /  1 → 9"), (True, "Z → A  /  9 → 1")])
        self.q_field_dir.currentChanged.connect(self._simple_field_changed)
        fl.addWidget(self.q_field_dir)
        fl.addStretch(1)
        self.simple_pages.addWidget(p_fld)

        # Page 2: Grid (Reading order / Zig-zag)
        p_read = QWidget()
        rl = QVBoxLayout(p_read)
        rl.setContentsMargins(0, 0, 0, 0)
        rl.setSpacing(8)
        rl.addWidget(self._lbl_with_help("Start corner", "Grid Order",
                     "Numbers features row-by-row or column-by-column, like reading a page."))
        self.q_read_corner = SegmentedControl([("TL", "Top-L"), ("TR", "Top-R"), ("BL", "Bot-L"), ("BR", "Bot-R")])
        self.q_read_corner.currentChanged.connect(self._simple_reading_changed)
        rl.addWidget(self.q_read_corner)

        rrow = QHBoxLayout()
        rrow.setSpacing(8)
        self.q_read_axis = SegmentedControl([("rows", "Rows"), ("columns", "Cols")])
        self.q_read_axis.currentChanged.connect(self._simple_reading_changed)
        rrow.addWidget(self.q_read_axis, 1)
        self.q_read_serp = QCheckBox("Zig-zag")
        self.q_read_serp.setToolTip("Serpentine: alternate left→right and right→left on each row")
        self.q_read_serp.toggled.connect(self._simple_reading_changed)
        rrow.addWidget(self.q_read_serp)
        rl.addLayout(rrow)

        rot_row = QHBoxLayout()
        rot_row.addWidget(QLabel("Angle"))
        self.q_read_rot = QDoubleSpinBox()
        self.q_read_rot.setRange(-180.0, 180.0)
        self.q_read_rot.setDecimals(1)
        self.q_read_rot.setSuffix("°")
        self.q_read_rot.valueChanged.connect(self._simple_reading_changed)
        rot_row.addWidget(self.q_read_rot)
        rl.addLayout(rot_row)
        rl.addStretch(1)
        self.simple_pages.addWidget(p_read)

        # Page 3: Size (Area / Length / Perimeter)
        p_sz = QWidget()
        sl = QVBoxLayout(p_sz)
        sl.setContentsMargins(0, 0, 0, 0)
        sl.setSpacing(8)
        sl.addWidget(QLabel("Measure"))
        self.q_size_measure = SegmentedControl([("area", "Area"), ("length", "Length"), ("perimeter", "Perimeter")])
        self.q_size_measure.currentChanged.connect(self._simple_size_changed)
        sl.addWidget(self.q_size_measure)
        sl.addWidget(QLabel("Order"))
        self.q_size_dir = SegmentedControl([(True, "Largest first"), (False, "Smallest first")])
        self.q_size_dir.currentChanged.connect(self._simple_size_changed)
        sl.addWidget(self.q_size_dir)
        sl.addStretch(1)
        self.simple_pages.addWidget(p_sz)

        lay.addWidget(self.simple_pages)

        # Subtle footer button to jump straight to Advanced multi-level stack
        foot = QHBoxLayout()
        self.simple_levels_note = QLabel("1 sort level")
        self.simple_levels_note.setProperty("role", "muted")
        foot.addWidget(self.simple_levels_note)
        foot.addStretch(1)
        btn_adv = QPushButton("All options →")
        btn_adv.setProperty("role", "link")
        btn_adv.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_adv.clicked.connect(lambda: self.mode_seg.setCurrentData("advanced", emit=True))
        foot.addWidget(btn_adv)
        lay.addLayout(foot)
        return box

    # ---- Advanced Sort Panel (full multi-level + all 21 criteria) ----------
    def _build_advanced_sort_panel(self):
        box = QFrame()
        box.setObjectName("SubCard")
        lay = QVBoxLayout(box)
        lay.setContentsMargins(14, 12, 14, 12)
        lay.setSpacing(8)

        lh = QHBoxLayout()
        t = QLabel("Sort levels")
        t.setProperty("role", "sec-title")
        lh.addWidget(t)
        lh.addWidget(self._help(
            "Unlimited Sort Levels",
            "Stack as many sort levels as needed. Level 1 sorts first; Level 2 breaks ties, and so on.",
            "Every criterion works at any level, with its own direction, NULL placement, and text rules."
        ))
        lh.addStretch(1)
        for text, tip, slot in (("+", "Add level", self._add_level),
                                ("−", "Remove level", self._remove_level),
                                ("▲", "Move up", lambda: self._move_level(-1)),
                                ("▼", "Move down", lambda: self._move_level(1)),
                                ("⧉", "Duplicate level", self._duplicate_level)):
            b = QToolButton()
            b.setText(text)
            b.setToolTip(tip)
            b.setFixedSize(26, 26)
            b.clicked.connect(slot)
            lh.addWidget(b)
        lay.addLayout(lh)

        self.level_list = QListWidget()
        self.level_list.setMaximumHeight(92)
        self.level_list.currentRowChanged.connect(self._select_level)
        lay.addWidget(self.level_list)

        ed = QFormLayout()
        ed.setContentsMargins(0, 4, 0, 0)
        ed.setSpacing(6)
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
        self.help_label.setProperty("role", "muted")
        self.help_label.setWordWrap(True)
        lay.addWidget(self.help_label)

        self.param_host = QWidget()
        self.param_host_lay = QVBoxLayout(self.param_host)
        self.param_host_lay.setContentsMargins(0, 0, 0, 0)
        lay.addWidget(self.param_host)

        ed2 = QFormLayout()
        ed2.setContentsMargins(0, 2, 0, 0)
        ed2.setSpacing(6)
        self.direction_combo = QComboBox()
        self.direction_combo.addItem("Ascending (A→Z, 1→9)", False)
        self.direction_combo.addItem("Descending (Z→A, 9→1)", True)
        self.direction_combo.currentIndexChanged.connect(self._editor_changed)
        ed2.addRow("Direction", self.direction_combo)
        lay.addLayout(ed2)
        return box

    # ---- Compact Output & Order Field Card (always visible) ----------------
    def _build_output_card(self):
        card = QFrame()
        card.setObjectName("OutCard")
        lay = QVBoxLayout(card)
        lay.setContentsMargins(14, 12, 14, 12)
        lay.setSpacing(8)

        h = QHBoxLayout()
        t = QLabel("Save As")
        t.setProperty("role", "sec-title")
        h.addWidget(t)
        h.addWidget(self._help(
            "Save As",
            "Name of the new number column (default: sort_order) and where to save the sorted copy.",
            "Your original file is never modified."
        ))
        h.addStretch(1)
        lay.addLayout(h)

        form = QFormLayout()
        form.setContentsMargins(0, 0, 0, 0)
        form.setSpacing(6)
        self.field_name = QLineEdit("sort_order")
        self.field_name.textChanged.connect(self._numbering_changed)
        form.addRow("New field", self.field_name)

        prow = QHBoxLayout()
        prow.setSpacing(6)
        self.out_path = QLineEdit()
        self.out_path.setPlaceholderText("Choose where to save the sorted copy…")
        self.out_path.textChanged.connect(self._output_changed)
        out_browse = QPushButton("…")
        out_browse.setFixedWidth(34)
        out_browse.setToolTip("Browse output file")
        out_browse.clicked.connect(self._browse_output)
        prow.addWidget(self.out_path, 1)
        prow.addWidget(out_browse)
        form.addRow("Save to", prow)
        lay.addLayout(form)
        return card

    # ---- Collapsible FoldCards (Advanced & secondary sections) -------------
    def _build_fold_groups(self):
        self.fold_groups = FoldCard(
            "Group by", "Off",
            help_badge=self._help(
                "Group by (Partitions)",
                "Sort and restart numbering independently inside each group (for example, parcels within each block).",
                "Spatial orders use each group's own bounding box."
            ),
            collapsed=True,
        )
        form = QFormLayout()
        form.setContentsMargins(0, 0, 0, 0)
        form.setSpacing(6)
        self.partition_fields = CheckList()
        self.partition_fields.changed.connect(self._settings_changed)
        form.addRow("Fields", self.partition_fields)
        self.partition_expr = ExpressionEdit(self._field_names, "optional expression")
        self.partition_expr.changed.connect(self._settings_changed)
        form.addRow("or expr", self.partition_expr)
        self.partition_order = QComboBox()
        for key, label in C.PARTITION_ORDERS:
            self.partition_order.addItem(label, key)
        self.partition_order.currentIndexChanged.connect(self._settings_changed)
        form.addRow("Order", self.partition_order)
        self.fold_groups.body_layout.addLayout(form)
        self.panel_lay.addWidget(self.fold_groups)

    def _build_fold_numbering(self):
        self.fold_numbering = FoldCard(
            "Numbering", "1, 2, 3…",
            help_badge=self._help(
                "Numbering & IDs",
                "Change start number, step, tie ranking, or add a prefix/template like {@block}-P{n:03d}.",
                "Tokens: {n}, {n:04d}, {seq}, {group}, {@FIELD}"
            ),
            collapsed=True,
        )
        grid = QGridLayout()
        grid.setContentsMargins(0, 0, 0, 0)
        grid.setSpacing(6)
        grid.addWidget(QLabel("Mode"), 0, 0)
        self.mode_combo = QComboBox()
        for key, label in C.RANK_MODES:
            self.mode_combo.addItem(label, key)
        self.mode_combo.currentIndexChanged.connect(self._numbering_changed)
        grid.addWidget(self.mode_combo, 0, 1, 1, 3)

        grid.addWidget(QLabel("Start"), 1, 0)
        self.start_spin = QSpinBox()
        self.start_spin.setRange(-10 ** 9, 10 ** 9)
        self.start_spin.setValue(1)
        self.start_spin.valueChanged.connect(self._numbering_changed)
        grid.addWidget(self.start_spin, 1, 1)

        grid.addWidget(QLabel("Step"), 1, 2)
        self.step_spin = QSpinBox()
        self.step_spin.setRange(-10 ** 6, 10 ** 6)
        self.step_spin.setValue(1)
        self.step_spin.valueChanged.connect(self._numbering_changed)
        grid.addWidget(self.step_spin, 1, 3)

        self.restart_check = QCheckBox("Restart numbering in each group")
        self.restart_check.setChecked(True)
        self.restart_check.toggled.connect(self._numbering_changed)
        grid.addWidget(self.restart_check, 2, 0, 1, 4)

        grid.addWidget(QLabel("ID template"), 3, 0)
        self.template_edit = QLineEdit()
        self.template_edit.setPlaceholderText("e.g. {group}-P{n:03d}")
        self.template_edit.setToolTip("{n} number · {seq} running number · {group} group · "
                                      "{@FIELD} field value · format like {n:04d}")
        self.template_edit.textChanged.connect(self._numbering_changed)
        grid.addWidget(self.template_edit, 3, 1, 1, 3)

        self.template_sample = QLabel()
        self.template_sample.setProperty("role", "muted")
        grid.addWidget(self.template_sample, 4, 1, 1, 3)

        self.group_field_check = QCheckBox("Write group to")
        self.group_field_name = QLineEdit("sort_group")
        self.group_field_check.toggled.connect(self._numbering_changed)
        self.group_field_name.textChanged.connect(self._numbering_changed)
        grid.addWidget(self.group_field_check, 5, 0, 1, 2)
        grid.addWidget(self.group_field_name, 5, 2, 1, 2)

        self.value_field_check = QCheckBox("Write level-1 value")
        self.value_field_name = QLineEdit("sort_value")
        self.value_field_check.toggled.connect(self._numbering_changed)
        self.value_field_name.textChanged.connect(self._numbering_changed)
        grid.addWidget(self.value_field_check, 6, 0, 1, 2)
        grid.addWidget(self.value_field_name, 6, 2, 1, 2)

        self.fold_numbering.body_layout.addLayout(grid)
        self.panel_lay.addWidget(self.fold_numbering)

    def _build_fold_advanced_sort(self):
        self.fold_adv_sort = FoldCard(
            "NULL & Text order", "NULLs last · Natural",
            help_badge=self._help(
                "NULL Placement & Text Collation",
                "Control whether empty (NULL) values appear first or last regardless of sort direction, "
                "and choose Natural (P2 before P10) or language-aware collation.",
            ),
            collapsed=True,
        )
        form = QFormLayout()
        form.setContentsMargins(0, 0, 0, 0)
        form.setSpacing(6)
        self.nulls_combo = QComboBox()
        self.nulls_combo.addItem("Empty values last", False)
        self.nulls_combo.addItem("Empty values first", True)
        self.nulls_combo.currentIndexChanged.connect(self._editor_changed)
        form.addRow("Empty values", self.nulls_combo)

        self.text_mode_combo = QComboBox()
        for key, label in C.TEXT_MODE_OPTIONS:
            self.text_mode_combo.addItem(label, key)
        self.text_mode_combo.currentIndexChanged.connect(self._editor_changed)
        self.text_mode_label = QLabel("Text order")
        form.addRow(self.text_mode_label, self.text_mode_combo)

        self.locale_combo = QComboBox()
        self.locale_combo.setEditable(True)
        for code in LOCALES:
            self.locale_combo.addItem(code or "System language", code)
        self.locale_combo.currentTextChanged.connect(self._editor_changed)
        self.locale_label = QLabel("Language")
        form.addRow(self.locale_label, self.locale_combo)

        self.fold_adv_sort.body_layout.addLayout(form)
        self.panel_lay.addWidget(self.fold_adv_sort)

    def _build_fold_output_extras(self):
        self.fold_output = FoldCard(
            "More save options", "Sorted · GPKG",
            help_badge=self._help(
                "More Save Options",
                "Set GeoPackage layer name, keep original row order (only add rank fields), "
                "or also save a line layer tracing the sort path.",
            ),
            collapsed=True,
        )
        form = QFormLayout()
        form.setContentsMargins(0, 0, 0, 0)
        form.setSpacing(6)
        self.out_layer = QLineEdit()
        self.out_layer.setPlaceholderText("layer name inside the GeoPackage")
        form.addRow("Layer name", self.out_layer)

        self.out_sorted = QRadioButton("Write rows in sorted order")
        self.out_original = QRadioButton("Keep original row order (add fields only)")
        self.out_sorted.setChecked(True)
        self.out_sorted.toggled.connect(self._update_summaries)
        form.addRow("", self.out_sorted)
        form.addRow("", self.out_original)

        self.out_path_layer = QCheckBox("Also save sequence path layer")
        self.out_path_layer.toggled.connect(self._update_summaries)
        form.addRow("", self.out_path_layer)

        self.out_open = QCheckBox("Open folder after saving")
        form.addRow("", self.out_open)

        self.fold_output.body_layout.addLayout(form)
        self.panel_lay.addWidget(self.fold_output)

    def _lbl_with_help(self, text, title, body, tip=""):
        w = QWidget()
        hl = QHBoxLayout(w)
        hl.setContentsMargins(0, 0, 0, 0)
        hl.setSpacing(6)
        hl.addWidget(QLabel(text))
        hl.addWidget(self._help(title, body, tip))
        hl.addStretch(1)
        return w

    def _bind_shortcuts(self):
        QShortcut(QKeySequence.StandardKey.Open, self, self.browse_input)
        QShortcut(QKeySequence("F5"), self, self.preview)
        QShortcut(QKeySequence("Ctrl+S"), self, self.save_result)
        QShortcut(QKeySequence("F1"), self, self._open_docs)

    # ------------------------------------------------------------------ theme & nav
    def _apply_theme(self, name):
        self._theme_name = name
        self.settings.setValue("theme", name)
        app = QApplication.instance()
        if app is not None:
            app.setStyleSheet(theme.build_stylesheet(name))
        else:
            self.setStyleSheet(theme.build_stylesheet(name))
        self.canvas.set_theme(name)
        self.quick_rail.refresh_icons(name)
        self.btn_presets.setIcon(theme.svg_icon(theme.ICONS["presets"], name, 16))
        self.btn_settings.setIcon(theme.svg_icon(theme.ICONS["settings"], name, 16))
        self.btn_docs.setIcon(theme.svg_icon(theme.ICONS["help"], name, 17))
        self.btn_theme.setIcon(
            theme.svg_icon(theme.ICONS["sun" if name == "dark" else "moon"], name, 17)
        )

    def _toggle_theme(self):
        self._apply_theme("dark" if self._theme_name == "light" else "light")

    def _toggle_param_help(self, on):
        self._param_help_on = bool(on)
        for b in self._help_badges:
            b.setVisible(self._param_help_on)

    def _switch_stage_tab(self, idx):
        if self.source is None and idx == 0:
            self.stage_stack.setCurrentIndex(0)
        else:
            self.stage_stack.setCurrentIndex(idx + 1)

    def _set_config_mode(self, mode):
        self._config_mode = mode
        is_adv = (mode == "advanced")
        self.fold_adv_sort.setVisible(is_adv)
        if is_adv:
            self.sort_stack.setCurrentIndex(1)
            self.quick_rail.set_active("more")
        else:
            self.sort_stack.setCurrentIndex(0)
            self._sync_simple_from_levels()
        self._fit_sort_stack()

    def _fit_sort_stack(self, *_):
        from PySide6.QtWidgets import QSizePolicy
        cur = self.sort_stack.currentIndex()
        for i in range(self.sort_stack.count()):
            w = self.sort_stack.widget(i)
            if i == cur:
                w.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)
            else:
                w.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Ignored)
        self.sort_stack.adjustSize()
        if cur == 0:
            scur = self.simple_pages.currentIndex()
            for i in range(self.simple_pages.count()):
                w = self.simple_pages.widget(i)
                if i == scur:
                    w.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)
                else:
                    w.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Ignored)
            self.simple_pages.adjustSize()

    # ------------------------------------------------------------------ drag & drop
    def dragEnterEvent(self, event):  # noqa: N802
        if event.mimeData().hasUrls():
            event.acceptProposedAction()

    def dropEvent(self, event):  # noqa: N802
        for url in event.mimeData().urls():
            path = url.toLocalFile()
            if path and os.path.isfile(path):
                self.open_path(path)
                return

    # ------------------------------------------------------------------ quick sort <-> levels
    def _quick_sort_picked(self, key):
        if key == "more":
            self.mode_seg.setCurrentData("advanced", emit=True)
            return
        self.mode_seg.setCurrentData("simple", emit=False)
        self._config_mode = "simple"
        self.sort_stack.setCurrentIndex(0)
        if key == "en":
            self.simple_pages.setCurrentIndex(0)
            if not self.levels or self.levels[0]["criterion"] != "coordinate":
                self._apply_simple_levels([S.new_level("coordinate", axis="x"),
                                           S.new_level("coordinate", descending=True, axis="y")])
            self._sync_simple_from_levels()
        elif key == "field":
            self.simple_pages.setCurrentIndex(1)
            if not self.levels or self.levels[0]["criterion"] != "attribute":
                fld = self._default_field()
                self._apply_simple_levels([S.new_level("attribute", field=fld)])
            self._sync_simple_from_levels()
        elif key == "reading":
            self.simple_pages.setCurrentIndex(2)
            if not self.levels or self.levels[0]["criterion"] != "reading_order":
                self._apply_simple_levels([S.new_level("reading_order", start_corner="TL", serpentine=True)])
            self._sync_simple_from_levels()
        elif key == "size":
            self.simple_pages.setCurrentIndex(3)
            if not self.levels or self.levels[0]["criterion"] != "measure":
                self._apply_simple_levels([S.new_level("measure", descending=True, measure="area")])
            self._sync_simple_from_levels()

    def _default_field(self):
        names = self._field_names()
        return names[0] if names else ""

    def _apply_simple_levels(self, levels):
        self._loading = True
        try:
            self.levels = levels
            self._refresh_level_list()
            self.level_list.setCurrentRow(0)
            self._select_level(0)
        finally:
            self._loading = False
        self._settings_changed()

    def _update_en_dir_labels(self, axis):
        if axis == "y":
            self.q_en_dir.setOptionLabel(0, "South → North")
            self.q_en_dir.setOptionLabel(1, "North → South")
        elif axis == "z":
            self.q_en_dir.setOptionLabel(0, "Low → High")
            self.q_en_dir.setOptionLabel(1, "High → Low")
        else:
            self.q_en_dir.setOptionLabel(0, "West → East")
            self.q_en_dir.setOptionLabel(1, "East → West")

    def _simple_en_changed(self, *_):
        if self._loading:
            return
        axis = self.q_en_axis.currentData() or "x"
        self._update_en_dir_labels(axis)
        desc = bool(self.q_en_dir.currentData())
        tie = self.q_en_tie.currentData() or "none"
        # Preserve existing point_mode / crs if level 0 is already coordinate
        params = dict(self.levels[0]["params"]) if (self.levels and self.levels[0]["criterion"] == "coordinate") else C.default_params("coordinate")
        params["axis"] = axis
        lv1 = S.new_level("coordinate", descending=desc, **params)
        if self.levels:
            lv1["nulls_first"] = self.levels[0].get("nulls_first", False)
        levels = [lv1]
        if tie == "y_desc":
            levels.append(S.new_level("coordinate", descending=True, axis="y",
                                      point_mode=params.get("point_mode", "centroid"),
                                      crs=params.get("crs", "")))
        elif tie == "y_asc":
            levels.append(S.new_level("coordinate", descending=False, axis="y",
                                      point_mode=params.get("point_mode", "centroid"),
                                      crs=params.get("crs", "")))
        elif tie == "x_asc":
            levels.append(S.new_level("coordinate", descending=False, axis="x",
                                      point_mode=params.get("point_mode", "centroid"),
                                      crs=params.get("crs", "")))
        self._apply_simple_levels(levels)

    def _simple_field_changed(self, *_):
        if self._loading:
            return
        fld = self.q_field_combo.currentData() or ""
        desc = bool(self.q_field_dir.currentData())
        lv = S.new_level("attribute", descending=desc, field=fld)
        if self.levels:
            lv["nulls_first"] = self.levels[0].get("nulls_first", False)
            lv["text_mode"] = self.levels[0].get("text_mode", "natural")
            lv["locale"] = self.levels[0].get("locale", "")
        levels = [lv] + list(self.levels[1:]) if len(self.levels) > 1 else [lv]
        self._apply_simple_levels(levels)

    def _simple_reading_changed(self, *_):
        if self._loading:
            return
        params = dict(self.levels[0]["params"]) if (self.levels and self.levels[0]["criterion"] == "reading_order") else C.default_params("reading_order")
        params["start_corner"] = self.q_read_corner.currentData() or "TL"
        params["axis"] = self.q_read_axis.currentData() or "rows"
        params["serpentine"] = self.q_read_serp.isChecked()
        params["rotation"] = self.q_read_rot.value()
        lv = S.new_level("reading_order", **params)
        self._apply_simple_levels([lv])

    def _simple_size_changed(self, *_):
        if self._loading:
            return
        params = dict(self.levels[0]["params"]) if (self.levels and self.levels[0]["criterion"] == "measure") else C.default_params("measure")
        params["measure"] = self.q_size_measure.currentData() or "area"
        desc = bool(self.q_size_dir.currentData())
        lv = S.new_level("measure", descending=desc, **params)
        self._apply_simple_levels([lv])

    def _sync_simple_from_levels(self):
        """Reflect self.levels into the Simple UI & Quick Sort rail."""
        if not self.levels:
            return
        lv = self.levels[0]
        crit = lv["criterion"]
        p = lv["params"]
        was_loading = self._loading
        self._loading = True
        try:
            self.simple_levels_note.setText(
                "%d sort level%s" % (len(self.levels), "" if len(self.levels) == 1 else "s")
            )
            if crit == "coordinate" and p.get("axis", "x") in ("x", "y", "z"):
                self.quick_rail.set_active("en")
                self.simple_pages.setCurrentIndex(0)
                axis = p.get("axis", "x")
                self.q_en_axis.setCurrentData(axis)
                self._update_en_dir_labels(axis)
                self.q_en_dir.setCurrentData(bool(lv["descending"]))
                tie = "none"
                if len(self.levels) == 2 and self.levels[1]["criterion"] == "coordinate":
                    a2 = self.levels[1]["params"].get("axis")
                    d2 = bool(self.levels[1]["descending"])
                    if a2 == "y" and d2:
                        tie = "y_desc"
                    elif a2 == "y" and not d2:
                        tie = "y_asc"
                    elif a2 == "x" and not d2:
                        tie = "x_asc"
                self.q_en_tie.setCurrentData(tie)
            elif crit == "attribute":
                self.quick_rail.set_active("field")
                self.simple_pages.setCurrentIndex(1)
                idx = self.q_field_combo.findData(p.get("field", ""))
                self.q_field_combo.setCurrentIndex(max(0, idx))
                self.q_field_dir.setCurrentData(bool(lv["descending"]))
            elif crit == "reading_order":
                self.quick_rail.set_active("reading")
                self.simple_pages.setCurrentIndex(2)
                self.q_read_corner.setCurrentData(p.get("start_corner", "TL"))
                self.q_read_axis.setCurrentData(p.get("axis", "rows"))
                self.q_read_serp.setChecked(bool(p.get("serpentine", False)))
                self.q_read_rot.setValue(float(p.get("rotation", 0.0)))
            elif crit == "measure" and p.get("measure") in ("area", "length", "perimeter"):
                self.quick_rail.set_active("size")
                self.simple_pages.setCurrentIndex(3)
                self.q_size_measure.setCurrentData(p.get("measure", "area"))
                self.q_size_dir.setCurrentData(bool(lv["descending"]))
            else:
                self.quick_rail.set_active("more")
                if self._config_mode != "advanced":
                    self._config_mode = "advanced"
                    self.mode_seg.setCurrentData("advanced", emit=False)
                    self.sort_stack.setCurrentIndex(1)
        finally:
            self._loading = was_loading
        self._fit_sort_stack()

    def _refresh_quick_fields(self):
        cur = self.q_field_combo.currentData() or ""
        self.q_field_combo.blockSignals(True)
        self.q_field_combo.clear()
        self.q_field_combo.addItem("(choose field)", "")
        for name in self._field_names():
            self.q_field_combo.addItem(name, name)
        idx = self.q_field_combo.findData(cur)
        self.q_field_combo.setCurrentIndex(max(0, idx))
        self.q_field_combo.blockSignals(False)

    # ------------------------------------------------------------------ live fold summaries
    def _update_summaries(self, *_):
        # Groups summary
        gfields = self.partition_fields.checked()
        gexpr = self.partition_expr.text()
        if gfields:
            self.fold_groups.set_summary(", ".join(gfields))
        elif gexpr:
            self.fold_groups.set_summary("Expr")
        else:
            self.fold_groups.set_summary("Off")

        # Numbering summary
        tpl = self.template_edit.text().strip()
        if tpl:
            self.fold_numbering.set_summary(tpl)
        else:
            s = self.start_spin.value()
            st = self.step_spin.value()
            self.fold_numbering.set_summary("%d, %d, %d…" % (s, s + st, s + 2 * st))

        # NULL & Text summary
        n_txt = "NULLs first" if self.nulls_combo.currentData() else "NULLs last"
        t_txt = self.text_mode_combo.currentData() or "natural"
        self.fold_adv_sort.set_summary("%s · %s" % (n_txt, t_txt.capitalize()))

        # Output summary
        ext = os.path.splitext(self.out_path.text().strip())[1].lstrip(".").upper() or "GPKG"
        row_txt = "Sorted" if self.out_sorted.isChecked() else "Original order"
        extra = " + path" if self.out_path_layer.isChecked() else ""
        self.fold_output.set_summary("%s · %s%s" % (row_txt, ext, extra))

        # Action bar title (plain English)
        if self.levels:
            desc = self._human_summary(self.levels[0])
            if len(self.levels) > 1:
                desc += " (+%d tie-breaker)" % (len(self.levels) - 1) if len(self.levels) == 2 else " (+%d more)" % (len(self.levels) - 1)
            fld = self.field_name.text().strip() or "sort_order"
            self.action_title.setText("%s  ·  writes %s" % (desc, fld))

    @staticmethod
    def _human_summary(lv):
        crit = lv["criterion"]
        p = lv["params"]
        desc = bool(lv.get("descending"))
        if crit == "coordinate":
            ax = p.get("axis", "x")
            if ax == "x":
                return "Easting (%s)" % ("East → West" if desc else "West → East")
            if ax == "y":
                return "Northing (%s)" % ("North → South" if desc else "South → North")
            if ax == "z":
                return "Height Z (%s)" % ("High → Low" if desc else "Low → High")
        if crit == "attribute":
            fld = p.get("field") or "field"
            return "Field '%s' (%s)" % (fld, "Z → A" if desc else "A → Z")
        if crit == "reading_order":
            corners = {"TL": "Top-Left", "TR": "Top-Right", "BL": "Bottom-Left", "BR": "Bottom-Right"}
            c = corners.get(p.get("start_corner", "TL"), "Top-Left")
            ax = "Rows" if p.get("axis", "rows") == "rows" else "Columns"
            zz = ", zig-zag" if p.get("serpentine") else ""
            rot = float(p.get("rotation") or 0.0)
            rt = ", %.0f°" % rot if abs(rot) > 0.01 else ""
            return "Grid from %s (%s%s%s)" % (c, ax, zz, rt)
        if crit == "measure":
            m = p.get("measure", "area").replace("_", " ").capitalize()
            return "%s (%s)" % (m, "Largest first" if desc else "Smallest first")
        return describe(lv)

    # ------------------------------------------------------------------ input
    def _last_dir(self):
        return self.settings.value("last_dir", os.path.expanduser("~"))

    def browse_input(self):
        from .data import VECTOR_FILTER
        path, _ = QFileDialog.getOpenFileName(self, "Open a vector layer", self._last_dir(),
                                              VECTOR_FILTER)
        if path:
            self.open_path(path)

    def _open_sample(self, path, layer, preset_file):
        self.open_path(path, layer or None)
        if preset_file:
            p = os.path.join(PRESETS_DIR, preset_file)
            if os.path.exists(p):
                try:
                    self.load_spec(presets.load(p))
                except (OSError, ValueError, S.SpecError):
                    pass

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
        multi = len(layers) > 1
        self.layer_combo.setVisible(multi)
        self.layer_badge.setVisible(not multi)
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
        self.layer_badge.setText(source.name)
        self.layer_meta.setText("%d feature(s) · %s · %s" % (
            len(source), source.geom_type_text or "no geometry", source.crs_label()))
        self.canvas.set_geometries(source.geometries)
        if self.stage_stack.currentIndex() == 0:
            self.stage_stack.setCurrentIndex(1)
            self._nav_btns["map"].setChecked(True)

        checked = self.partition_fields.checked()
        self.partition_fields.set_items(source.fields, checked)
        self.partition_expr._validate()
        self._refresh_quick_fields()
        self._select_level(self._editing_level)
        self._sync_simple_from_levels()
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

    # -- context for ParamForm -----------------------------------------------
    def fields(self):
        return self._field_names()

    def last_dir(self):
        return self._last_dir()

    def layer_refs(self, kind=None):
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
        self._nav_btns["map"].setChecked(True)
        self.stage_stack.setCurrentIndex(1)
        self.result_label.setText("Click a point on the map (Esc to cancel)")

        def done(x, y):
            callback(x, y)
            self.result_label.setText("Point set: %.3f, %.3f" % (x, y))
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
            self.levels.append(S.new_level("coordinate", axis="x"))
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
        self._update_summaries()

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
        self.param_form = ParamForm(cdef["params"], self, split_advanced=True)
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
        self._update_summaries()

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
            self._sync_simple_from_levels()
        self._numbering_changed()

    # ------------------------------------------------------------------ dialogs (presets / settings)
    def _open_presets_dialog(self):
        dlg = PresetsDialog(
            presets.list_presets,
            self._load_preset_path,
            self._save_preset,
            self._delete_preset_path,
            self,
        )
        dlg.exec()

    def _load_preset_path(self, path):
        try:
            self.load_spec(presets.load(path))
        except (OSError, ValueError, S.SpecError) as e:
            self._message("Could not load the preset: %s" % e, "warning")
            return
        self.result_label.setText("Preset loaded. Check any fields or reference layers it needs.")

    def _save_preset(self):
        name, ok = QInputDialog.getText(self, "Save preset", "Preset name")
        if ok and name.strip():
            presets.save(name.strip(), self.current_spec())
            self.result_label.setText("Saved preset '%s'." % name.strip())

    def _delete_preset_path(self, path, builtin):
        if builtin:
            self._message("Built-in presets cannot be deleted.", "warning")
            return
        presets.delete(path)

    def _open_settings_dialog(self):
        dlg = SettingsDialog({
            "copy_spec": self._copy_spec,
            "paste_spec": self._paste_spec,
            "open_spec": self._open_spec_file,
            "save_spec": self._save_spec_file,
            "export_csv": self._export_csv,
            "expr_help": self._expression_help,
            "about": self._about,
        }, self)
        dlg.exec()

    def _open_docs(self):
        if os.path.exists(LOCAL_DOCS):
            QDesktopServices.openUrl(QUrl.fromLocalFile(LOCAL_DOCS))
        else:
            QDesktopServices.openUrl(QUrl(DOCS_URL))

    def _copy_spec(self):
        QGuiApplication.clipboard().setText(S.to_json(self.current_spec()))
        self.result_label.setText("Settings copied to clipboard as Processing JSON spec.")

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
        self._update_summaries()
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
            self.result_label.setText("Settings changed. Press Preview (F5) to update.")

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
        self.progress.setVisible(True)
        self.preview_btn.setEnabled(False)
        self.save_btn.setEnabled(False)
        self.cancel_btn.setEnabled(True)
        self.cancel_btn.setVisible(True)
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
        self.cancel_btn.setVisible(False)
        self.progress.setVisible(False)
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
        self._nav_btns["table"].setText("Table (%d)" % len(outcome.items))
        text = outcome.summary()
        if outcome.warnings:
            text += "  ·  ⚠ " + "; ".join(outcome.warnings[:2])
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
        self.result_label.setText("  ·  ".join(notes))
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
            self.result_label.setText(text)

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
            self.resize(1340, 860)
        text = self.settings.value("spec", "")
        try:
            if text:
                self.load_spec(json.loads(text))
        except (ValueError, S.SpecError):
            self.levels = []
        if not self.levels:
            self._loading = True
            self.levels = [S.new_level("coordinate", axis="x"),
                           S.new_level("coordinate", descending=True, axis="y")]
            self._refresh_level_list()
            self._loading = False
            self.level_list.setCurrentRow(0)
            self._select_level(0)
            self._sync_simple_from_levels()
        self.live_check.setChecked(self.settings.value("live", "true") in (True, "true"))
        self.fold_adv_sort.setVisible(self._config_mode == "advanced")
        self._output_changed()
        self._update_summaries()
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
    theme.load_fonts()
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
