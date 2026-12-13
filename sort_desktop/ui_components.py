# -*- coding: utf-8 -*-
"""Reusable Raster-Optimizer-styled UI components for SORT Desktop."""

import os

from PySide6.QtCore import QSize, Qt, Signal
from PySide6.QtGui import QIcon, QPixmap
from PySide6.QtWidgets import (
    QButtonGroup,
    QDialog,
    QFrame,
    QHBoxLayout,
    QLabel,
    QListWidget,
    QListWidgetItem,
    QMenu,
    QMessageBox,
    QPushButton,
    QSizePolicy,
    QToolButton,
    QVBoxLayout,
    QWidget,
)

from . import theme


class HelpBadge(QToolButton):
    """Inline '?' parameter help badge, hidden unless Param Help mode is enabled."""

    def __init__(self, title, body, tip="", parent=None):
        super().__init__(parent)
        self.setProperty("role", "phelp")
        self.setText("?")
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self._title = title
        self._body = body
        self._tip = tip
        html = "<b>%s</b><br>%s" % (title, body)
        if tip:
            html += "<br><span style='opacity:0.8'><i>Tip: %s</i></span>" % tip
        self.setToolTip(html)
        self.clicked.connect(self._show_popup)
        self.setVisible(False)

    def _show_popup(self):
        msg = self._body + ("\n\nTip: " + self._tip if self._tip else "")
        QMessageBox.information(self, self._title, msg)


class SegmentedControl(QFrame):
    """Pill-track segmented radio buttons with crimson active underline."""

    currentChanged = Signal(object)

    def __init__(self, options, parent=None):
        """options: list of (value, label) tuples."""
        super().__init__(parent)
        self.setObjectName("SegTrack")
        self.setFixedHeight(38)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        lay = QHBoxLayout(self)
        lay.setContentsMargins(3, 3, 3, 3)
        lay.setSpacing(2)
        self._group = QButtonGroup(self)
        self._group.setExclusive(True)
        self._buttons = []
        self._values = []
        for idx, (val, label) in enumerate(options):
            btn = QPushButton(label)
            btn.setCheckable(True)
            btn.setProperty("role", "seg-btn")
            btn.setCursor(Qt.CursorShape.PointingHandCursor)
            btn.setMinimumWidth(0)
            btn.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Fixed)
            self._group.addButton(btn, idx)
            self._buttons.append(btn)
            self._values.append(val)
            lay.addWidget(btn, 1)
        if self._buttons:
            self._buttons[0].setChecked(True)
        self._group.idClicked.connect(self._on_clicked)

    def _on_clicked(self, idx):
        if 0 <= idx < len(self._values):
            self.currentChanged.emit(self._values[idx])

    def currentData(self):
        idx = self._group.checkedId()
        return self._values[idx] if 0 <= idx < len(self._values) else None

    def setCurrentData(self, value, emit=False):
        for idx, v in enumerate(self._values):
            if v == value:
                self._buttons[idx].setChecked(True)
                if emit:
                    self.currentChanged.emit(v)
                return


    def setOptionLabel(self, index, label):
        if 0 <= index < len(self._buttons):
            self._buttons[index].setText(label)


class QuickSortRail(QWidget):
    """5 two-tone icon pills for everyday sorts (mirrors Raster Optimizer's preset rail)."""

    selected = Signal(str)

    ITEMS = [
        ("en", "East / North", "en", "Sort West→East, South→North, or by height (Z)"),
        ("field", "Field", "field", "Sort by any column in your attribute table"),
        ("reading", "Grid", "reading", "Number in rows or columns, like reading a page"),
        ("size", "Size", "size", "Biggest or smallest features first (area, length)"),
        ("more", "Advanced", "more", "All 21 sort methods, multi-level rules & expressions"),
    ]

    def __init__(self, theme_name="light", parent=None):
        super().__init__(parent)
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(6)

        row = QHBoxLayout()
        row.setContentsMargins(0, 0, 0, 0)
        row.setSpacing(4)

        self._group = QButtonGroup(self)
        self._group.setExclusive(True)
        self._buttons = {}
        self._descs = {}

        for key, label, icon_key, desc in self.ITEMS:
            btn = QToolButton()
            btn.setCheckable(True)
            btn.setProperty("role", "quick-pill")
            btn.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextUnderIcon)
            btn.setIconSize(QSize(24, 24))
            btn.setText(label)
            btn.setToolTip(desc)
            btn.setCursor(Qt.CursorShape.PointingHandCursor)
            btn.setMinimumWidth(0)
            btn.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Fixed)
            btn.setMinimumHeight(60)
            self._group.addButton(btn)
            self._buttons[key] = (btn, icon_key)
            self._descs[key] = desc
            btn.clicked.connect(lambda _chk=False, k=key: self._pick(k))
            row.addWidget(btn, 1)

        outer.addLayout(row)
        self.caption = QLabel("")
        self.caption.setProperty("role", "muted")
        self.caption.setWordWrap(True)
        outer.addWidget(self.caption)
        self.refresh_icons(theme_name)

    def refresh_icons(self, theme_name):
        for key, (btn, icon_key) in self._buttons.items():
            btn.setIcon(theme.svg_icon(theme.ICONS[icon_key], theme_name, 24))

    def _pick(self, key):
        self.caption.setText(self._descs.get(key, ""))
        self.selected.emit(key)

    def set_active(self, key):
        if key in self._buttons:
            self._buttons[key][0].setChecked(True)
            self.caption.setText(self._descs.get(key, ""))
        else:
            self._group.setExclusive(False)
            for btn, _ in self._buttons.values():
                btn.setChecked(False)
            self._group.setExclusive(True)
            self.caption.setText("Custom multi-level or advanced sort")


class FoldCard(QFrame):
    """Collapsible section with chevron, title, optional '?' help badge, and live summary."""

    toggled = Signal(bool)

    def __init__(self, title, summary="", help_badge=None, collapsed=True, parent=None):
        super().__init__(parent)
        self.setObjectName("FoldCard")
        self._title = title
        self._collapsed = collapsed

        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 4, 0, 4)
        outer.setSpacing(0)

        head_row = QHBoxLayout()
        head_row.setContentsMargins(0, 0, 0, 0)
        head_row.setSpacing(6)

        self.header_btn = QPushButton()
        self.header_btn.setProperty("role", "fold-header")
        self.header_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.header_btn.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self.header_btn.clicked.connect(self.toggle)
        head_row.addWidget(self.header_btn, 0)

        if help_badge is not None:
            head_row.addWidget(help_badge, 0)

        head_row.addStretch(1)

        self.summary_label = QLabel(summary)
        self.summary_label.setProperty("role", "muted")
        self.summary_label.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        head_row.addWidget(self.summary_label, 0)

        outer.addLayout(head_row)

        self.body = QWidget()
        self.body_layout = QVBoxLayout(self.body)
        self.body_layout.setContentsMargins(4, 8, 4, 8)
        self.body_layout.setSpacing(8)
        outer.addWidget(self.body)

        self.set_collapsed(collapsed)

    def toggle(self):
        self.set_collapsed(not self._collapsed)

    def set_collapsed(self, collapsed):
        self._collapsed = bool(collapsed)
        arrow = "+" if self._collapsed else "−"
        self.header_btn.setText("%s  %s" % (arrow, self._title.replace("&", "&&")))
        self.body.setVisible(not self._collapsed)
        self.toggled.emit(not self._collapsed)

    def is_collapsed(self):
        return self._collapsed

    def set_summary(self, text):
        self.summary_label.setText(text)


class EmptyStartCard(QWidget):
    """Floating empty-state start card shown on the stage before a layer is loaded."""

    openRequested = Signal()
    sampleSelected = Signal(str, str, str)  # path, layer, preset_filename_or_empty

    def __init__(self, icon_path, samples, parent=None):
        super().__init__(parent)
        outer = QVBoxLayout(self)
        outer.setContentsMargins(24, 24, 24, 24)
        outer.addStretch(1)

        card = QFrame()
        card.setObjectName("EmptyCard")
        card.setMaximumWidth(520)
        clay = QVBoxLayout(card)
        clay.setContentsMargins(36, 32, 36, 28)
        clay.setSpacing(12)
        clay.setAlignment(Qt.AlignmentFlag.AlignHCenter)

        if icon_path and os.path.exists(icon_path):
            logo = QLabel()
            logo.setAlignment(Qt.AlignmentFlag.AlignCenter)
            logo.setPixmap(QIcon(icon_path).pixmap(64, 64))
            clay.addWidget(logo)

        h = QLabel("Open a vector layer to sort")
        h.setProperty("role", "hero")
        h.setAlignment(Qt.AlignmentFlag.AlignCenter)
        clay.addWidget(h)

        p = QLabel("Drop a GeoPackage, Shapefile, GeoJSON, FlatGeobuf, or CSV anywhere in this "
                   "window—or pick a bundled sample dataset to try SORT right away.")
        p.setProperty("role", "body-muted")
        p.setWordWrap(True)
        p.setAlignment(Qt.AlignmentFlag.AlignCenter)
        clay.addWidget(p)

        acts = QHBoxLayout()
        acts.setSpacing(10)
        acts.addStretch(1)

        btn_open = QPushButton("Open layer…")
        btn_open.setProperty("role", "primary")
        btn_open.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_open.clicked.connect(self.openRequested.emit)
        acts.addWidget(btn_open)

        if samples:
            btn_sample = QPushButton("Try a sample")
            btn_sample.setCursor(Qt.CursorShape.PointingHandCursor)
            menu = QMenu(btn_sample)
            for label, path, layer, preset_file in samples:
                act = menu.addAction(label)
                act.triggered.connect(
                    lambda _chk=False, p=path, l=layer, pr=preset_file:
                    self.sampleSelected.emit(p, l, pr)
                )
            btn_sample.setMenu(menu)
            acts.addWidget(btn_sample)

        acts.addStretch(1)
        clay.addSpacing(4)
        clay.addLayout(acts)

        note = QLabel("Your source files are only read. Results are always saved to a new file.")
        note.setProperty("role", "muted")
        note.setAlignment(Qt.AlignmentFlag.AlignCenter)
        note.setWordWrap(True)
        clay.addSpacing(8)
        clay.addWidget(note)

        row = QHBoxLayout()
        row.addStretch(1)
        row.addWidget(card)
        row.addStretch(1)
        outer.addLayout(row)
        outer.addStretch(1)


class PresetsDialog(QDialog):
    """Clean dialog for browsing 8 built-in presets + managing user presets."""

    def __init__(self, list_fn, load_fn, save_fn, delete_fn, parent=None):
        super().__init__(parent)
        self.setWindowTitle("SORT Presets")
        self.resize(460, 400)
        self._list_fn = list_fn
        self._load_fn = load_fn
        self._save_fn = save_fn
        self._delete_fn = delete_fn

        lay = QVBoxLayout(self)
        lay.setContentsMargins(18, 18, 18, 18)
        lay.setSpacing(12)

        h = QLabel("Presets")
        h.setProperty("role", "title")
        lay.addWidget(h)

        sub = QLabel("Built-in presets (★) and your saved presets. Double-click any preset to apply it.")
        sub.setProperty("role", "muted")
        sub.setWordWrap(True)
        lay.addWidget(sub)

        self.list_widget = QListWidget()
        self.list_widget.itemDoubleClicked.connect(self._apply)
        lay.addWidget(self.list_widget, 1)

        row = QHBoxLayout()
        row.setSpacing(8)
        btn_save = QPushButton("Save current…")
        btn_save.clicked.connect(self._save)
        btn_del = QPushButton("Delete")
        btn_del.clicked.connect(self._delete)
        btn_apply = QPushButton("Apply preset")
        btn_apply.setProperty("role", "primary")
        btn_apply.clicked.connect(self._apply)
        btn_close = QPushButton("Close")
        btn_close.clicked.connect(self.reject)
        row.addWidget(btn_save)
        row.addWidget(btn_del)
        row.addStretch(1)
        row.addWidget(btn_close)
        row.addWidget(btn_apply)
        lay.addLayout(row)
        self._refresh()

    def _refresh(self):
        self.list_widget.clear()
        for name, path, builtin in self._list_fn():
            it = QListWidgetItem(("★  " if builtin else "    ") + name)
            it.setData(Qt.ItemDataRole.UserRole, (path, builtin))
            self.list_widget.addItem(it)

    def _apply(self):
        it = self.list_widget.currentItem()
        if it is None:
            return
        path, _ = it.data(Qt.ItemDataRole.UserRole)
        self._load_fn(path)
        self.accept()

    def _save(self):
        self._save_fn()
        self._refresh()

    def _delete(self):
        it = self.list_widget.currentItem()
        if it is None:
            return
        path, builtin = it.data(Qt.ItemDataRole.UserRole)
        self._delete_fn(path, builtin)
        self._refresh()


class SettingsDialog(QDialog):
    """Settings & Spec Sharing modal (mirrors Raster Optimizer's top-bar Settings button)."""

    def __init__(self, callbacks, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Settings & Spec Sharing")
        self.resize(460, 360)

        lay = QVBoxLayout(self)
        lay.setContentsMargins(18, 18, 18, 18)
        lay.setSpacing(14)

        h = QLabel("Settings & Spec Sharing")
        h.setProperty("role", "title")
        lay.addWidget(h)

        # Card 1: Spec JSON portability
        c1 = QFrame()
        c1.setObjectName("SubCard")
        c1l = QVBoxLayout(c1)
        c1l.setContentsMargins(14, 12, 14, 12)
        c1l.setSpacing(8)
        t1 = QLabel("Processing & QGIS Spec Portability")
        t1.setProperty("role", "sec-title")
        c1l.addWidget(t1)
        d1 = QLabel("Copy or paste settings as JSON between SORT Desktop, the QGIS dock panel, "
                    "and Processing ▸ SORT ▸ Sort features.")
        d1.setProperty("role", "muted")
        d1.setWordWrap(True)
        c1l.addWidget(d1)
        r1 = QHBoxLayout()
        for text, key in (("Copy spec JSON", "copy_spec"),
                          ("Paste spec JSON", "paste_spec"),
                          ("Open JSON…", "open_spec"),
                          ("Save JSON…", "save_spec")):
            b = QPushButton(text)
            b.clicked.connect(callbacks[key])
            r1.addWidget(b)
        c1l.addLayout(r1)
        lay.addWidget(c1)

        # Card 2: Export & Reference
        c2 = QFrame()
        c2.setObjectName("SubCard")
        c2l = QVBoxLayout(c2)
        c2l.setContentsMargins(14, 12, 14, 12)
        c2l.setSpacing(8)
        t2 = QLabel("Export & Help")
        t2.setProperty("role", "sec-title")
        c2l.addWidget(t2)
        r2 = QHBoxLayout()
        for text, key in (("Export order table (CSV)…", "export_csv"),
                          ("Expression help", "expr_help"),
                          ("About SORT", "about")):
            b = QPushButton(text)
            b.clicked.connect(callbacks[key])
            r2.addWidget(b)
        c2l.addLayout(r2)
        lay.addWidget(c2)

        lay.addStretch(1)
        foot = QHBoxLayout()
        foot.addStretch(1)
        close_btn = QPushButton("Done")
        close_btn.setProperty("role", "primary")
        close_btn.clicked.connect(self.accept)
        foot.addWidget(close_btn)
        lay.addLayout(foot)
