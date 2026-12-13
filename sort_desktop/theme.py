# -*- coding: utf-8 -*-
"""Raster Optimizer visual theme & design tokens for SORT Desktop.

Mirrors the GeoTools / Raster Optimizer design system:
- Plain tinted canvas (#e6ebee light / #0a1318 dark) with floating rounded panels
- Neutral chrome + one bold accent (GeoTools Crimson #d42029 / #e0242d)
- Two-tone icons (Cool Silver + GeoTools Crimson)
- Outfit UI typography + Cascadia Mono / Consolas for paths, coordinates & logs
"""

import os

from PySide6.QtCore import QByteArray, QRectF, QSize, Qt
from PySide6.QtGui import QColor, QFont, QFontDatabase, QIcon, QPainter, QPixmap
from PySide6.QtSvg import QSvgRenderer

FONTS_DIR = os.path.join(os.path.dirname(__file__), "fonts")

LIGHT = {
    "name": "light",
    "canvas": "#e6ebee",
    "panel": "#fbfcfc",
    "panel_edge": "#d7dfe4",
    "surface": "#ffffff",
    "surface_2": "#f3f5f7",
    "raised": "#e9edf0",
    "hover": "#edf1f4",
    "sel": "#e6ecf0",
    "seg_on": "#ffffff",
    "border": "#dde3e7",
    "rule": "#e8ecef",
    "line_strong": "#7c8993",
    "control": "#7c8993",
    "text": "#0e1b24",
    "text_2": "#344550",
    "muted": "#56636c",
    "faint": "#5e6b74",
    "ink": "#0e1b24",
    "on_ink": "#ffffff",
    "brand": "#e0242d",
    "mark": "#e0242d",
    "red": "#d42029",
    "red_h": "#bb1c24",
    "red_ink": "#b91c24",
    "red_soft": "#fce9ea",
    "mod_silver": "#7d8a98",
    "mod_red": "#fa1228",
    "ok": "#1d7543",
    "ok_fill": "#2e8b57",
    "ok_soft": "#e4f1e8",
    "ok_line": "#a8d0b6",
    "warn": "#8a5300",
    "warn_soft": "#f8eedc",
    "warn_line": "#e0c38c",
    "err": "#b42318",
    "err_soft": "#fbe7e5",
    "err_line": "#ecb0aa",
    "log_bg": "#0f1a20",
    "log_ink": "#d5e0e5",
    # Map canvas
    "map_bg": "#f5f7f9",
    "map_grid": "#e2e8ec",
    "feat_fill": (182, 192, 203, 95),
    "feat_line": "#6e7a87",
    "path_color": "#d42029",
    "dot_color": "#0e1b24",
    "first_color": "#fa1228",
    "last_color": "#1d7543",
    "label_bg": (255, 255, 255, 232),
    "label_border": "#cfd8de",
    "label_text": "#0e1b24",
}

DARK = {
    "name": "dark",
    "canvas": "#0a1318",
    "panel": "#121c22",
    "panel_edge": "#24323c",
    "surface": "#16212a",
    "surface_2": "#1a2730",
    "raised": "#22313b",
    "hover": "#1f2d37",
    "sel": "#273743",
    "seg_on": "#34454f",
    "border": "#263540",
    "rule": "#1e2c36",
    "line_strong": "#6a808c",
    "control": "#6a808c",
    "text": "#edf2f5",
    "text_2": "#c6d0d6",
    "muted": "#9aaab3",
    "faint": "#8a9aa3",
    "ink": "#edf2f5",
    "on_ink": "#0e1b24",
    "brand": "#e0242d",
    "mark": "#ff6b74",
    "red": "#d42029",
    "red_h": "#bb1c24",
    "red_ink": "#ff8a8f",
    "red_soft": "#3a2326",
    "mod_silver": "#b6c0cb",
    "mod_red": "#fa1228",
    "ok": "#63cf94",
    "ok_fill": "#3fae70",
    "ok_soft": "#183229",
    "ok_line": "#2f6a4e",
    "warn": "#f0b657",
    "warn_soft": "#302a1c",
    "warn_line": "#6c5a2c",
    "err": "#ff8f85",
    "err_soft": "#35211f",
    "err_line": "#7a3f3d",
    "log_bg": "#0a1216",
    "log_ink": "#d5e0e5",
    # Map canvas
    "map_bg": "#0e181e",
    "map_grid": "#1a2832",
    "feat_fill": (125, 138, 152, 70),
    "feat_line": "#7d8f9e",
    "path_color": "#ff5a63",
    "dot_color": "#edf2f5",
    "first_color": "#fa1228",
    "last_color": "#63cf94",
    "label_bg": (22, 33, 42, 232),
    "label_border": "#334654",
    "label_text": "#edf2f5",
}

_FONT_LOADED = False
_UI_FAMILY = "Segoe UI"


def palette(theme_name="light"):
    return DARK if theme_name == "dark" else LIGHT


def load_fonts():
    """Load bundled Outfit font into Qt if available; return chosen UI family."""
    global _FONT_LOADED, _UI_FAMILY
    if _FONT_LOADED:
        return _UI_FAMILY
    _FONT_LOADED = True
    outfit = os.path.join(FONTS_DIR, "outfit.woff")
    if os.path.exists(outfit):
        fid = QFontDatabase.addApplicationFont(outfit)
        if fid >= 0:
            fams = QFontDatabase.applicationFontFamilies(fid)
            if fams:
                _UI_FAMILY = fams[0]
    return _UI_FAMILY


def ui_font(size=10, bold=False):
    f = QFont(load_fonts(), size)
    if bold:
        f.setWeight(QFont.Weight.DemiBold)
    return f


def mono_font(size=9):
    for name in ("Geist Mono", "Cascadia Mono", "Consolas", "Courier New"):
        f = QFont(name, size)
        f.setStyleHint(QFont.StyleHint.Monospace)
        return f
    return QFont("Consolas", size)


def svg_icon(svg_markup, theme_name="light", size=20):
    """Render an SVG string with {silver}, {red}, {ink}, {muted} placeholders to a QIcon."""
    t = palette(theme_name)
    text = (svg_markup
            .replace("{silver}", t["mod_silver"])
            .replace("{red}", t["mod_red"])
            .replace("{ink}", t["text"])
            .replace("{text2}", t["text_2"])
            .replace("{muted}", t["muted"]))
    renderer = QSvgRenderer(QByteArray(text.encode("utf-8")))
    px = QPixmap(size * 2, size * 2)
    px.setDevicePixelRatio(2.0)
    px.fill(Qt.GlobalColor.transparent)
    painter = QPainter(px)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
    renderer.render(painter, QRectF(0, 0, size, size))
    painter.end()
    return QIcon(px)


# Two-tone GeoTools icons (Cool Silver + Crimson) matching Raster Optimizer
ICONS = {
    "en": (
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none">'
        '<path d="M4 19H20M17 16L20 19L17 22" stroke="{silver}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>'
        '<path d="M5 19V4M2 7L5 4L8 7" stroke="{red}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>'
        '<circle cx="11" cy="13" r="1.8" fill="{silver}"/>'
        '<circle cx="16" cy="8" r="1.8" fill="{red}"/>'
        '</svg>'
    ),
    "field": (
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none">'
        '<path d="M4 6H14M4 12H12M4 18H10" stroke="{silver}" stroke-width="2" stroke-linecap="round"/>'
        '<path d="M17 6V18M14 15L17 18L20 15" stroke="{red}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>'
        '</svg>'
    ),
    "reading": (
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none">'
        '<rect x="3.5" y="4" width="17" height="16" rx="2.5" stroke="{silver}" stroke-width="1.8"/>'
        '<path d="M6.5 8.5H17.5V12H6.5V15.5H16.5" stroke="{red}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>'
        '<path d="M14.5 13.5L17 15.5L14.5 17.5" stroke="{red}" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"/>'
        '</svg>'
    ),
    "size": (
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none">'
        '<rect x="3.5" y="13.5" width="4.5" height="6.5" rx="1.2" fill="{silver}"/>'
        '<rect x="9.75" y="9" width="4.5" height="11" rx="1.2" fill="{silver}"/>'
        '<rect x="16" y="4" width="4.5" height="16" rx="1.2" fill="{red}"/>'
        '</svg>'
    ),
    "more": (
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none">'
        '<path d="M4 7H11M15 7H20M4 12H7M11 12H20M4 17H13M17 17H20" stroke="{silver}" stroke-width="2" stroke-linecap="round"/>'
        '<circle cx="13" cy="7" r="2" fill="{red}"/>'
        '<circle cx="9" cy="12" r="2" fill="{red}"/>'
        '<circle cx="15" cy="17" r="2" fill="{red}"/>'
        '</svg>'
    ),
    "sun": (
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="{ink}" stroke-width="1.9" stroke-linecap="round">'
        '<circle cx="12" cy="12" r="4"/>'
        '<path d="M12 2.5V4.5M12 19.5V21.5M4.5 12H2.5M21.5 12H19.5M5.3 5.3L6.8 6.8M17.2 17.2L18.7 18.7M18.7 5.3L17.2 6.8M6.8 17.2L5.3 18.7"/>'
        '</svg>'
    ),
    "moon": (
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="{ink}" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round">'
        '<path d="M20.5 14.5A8.5 8.5 0 1 1 9.5 3.5a6.8 6.8 0 0 0 11 11z"/>'
        '</svg>'
    ),
    "settings": (
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="{text2}" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">'
        '<circle cx="12" cy="12" r="3"/>'
        '<path d="M19.4 15a1.65 1.65 0 0 0 .33 1.82l.06.06a2 2 0 1 1-2.83 2.83l-.06-.06a1.65 1.65 0 0 0-1.82-.33 1.65 1.65 0 0 0-1 1.51V21a2 2 0 1 1-4 0v-.09A1.65 1.65 0 0 0 9 19.4a1.65 1.65 0 0 0-1.82.33l-.06.06a2 2 0 1 1-2.83-2.83l.06-.06a1.65 1.65 0 0 0 .33-1.82 1.65 1.65 0 0 0-1.51-1H3a2 2 0 1 1 0-4h.09A1.65 1.65 0 0 0 4.6 9a1.65 1.65 0 0 0-.33-1.82l-.06-.06a2 2 0 1 1 2.83-2.83l.06.06a1.65 1.65 0 0 0 1.82.33H9a1.65 1.65 0 0 0 1-1.51V3a2 2 0 1 1 4 0v.09a1.65 1.65 0 0 0 1 1.51 1.65 1.65 0 0 0 1.82-.33l.06-.06a2 2 0 1 1 2.83 2.83l-.06.06a1.65 1.65 0 0 0-.33 1.82V9a1.65 1.65 0 0 0 1.51 1H21a2 2 0 1 1 0 4h-.09a1.65 1.65 0 0 0-1.51 1z"/>'
        '</svg>'
    ),
    "presets": (
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="{text2}" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">'
        '<path d="M12 3l2.6 5.3 5.9.9-4.3 4.2 1 5.9L12 16.5 6.8 19.3l1-5.9-4.3-4.2 5.9-.9z"/>'
        '</svg>'
    ),
    "folder": (
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="{text2}" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">'
        '<path d="M3 7a2 2 0 0 1 2-2h4l2 2h8a2 2 0 0 1 2 2v8a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2z"/>'
        '</svg>'
    ),
    "help": (
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="{text2}" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">'
        '<path d="M4 5.5A2.5 2.5 0 0 1 6.5 3H20v17H6.5A2.5 2.5 0 0 0 4 22z"/>'
        '<path d="M4 5.5V20"/>'
        '</svg>'
    ),
}


def build_stylesheet(theme_name="light"):
    """Build the complete Qt Style Sheet mirroring Raster Optimizer's CSS."""
    t = palette(theme_name)
    fam = load_fonts()
    return f"""
    QMainWindow, QDialog {{
        background-color: {t['canvas']};
        color: {t['text']};
        font-family: "{fam}", "Segoe UI", sans-serif;
        font-size: 13px;
    }}
    QWidget {{
        color: {t['text']};
        font-family: "{fam}", "Segoe UI", sans-serif;
        font-size: 13px;
    }}
    QWidget#RootCanvas {{
        background-color: {t['canvas']};
    }}

    /* Floating pills in top bar */
    QFrame#BrandPill, QFrame#RightPill {{
        background-color: {t['panel']};
        border: 1px solid {t['panel_edge']};
        border-radius: 22px;
    }}
    QFrame#ModePill {{
        background-color: {t['raised']};
        border: 1px solid {t['panel_edge']};
        border-radius: 22px;
    }}
    QLabel#BrandTitle {{
        font-size: 15px;
        font-weight: 700;
        color: {t['text']};
        background: transparent;
    }}

    /* Floating main panels */
    QFrame#StageCard, QFrame#RecipeCard, QFrame#ActionBar {{
        background-color: {t['panel']};
        border: 1px solid {t['panel_edge']};
        border-radius: 18px;
    }}
    QFrame#EmptyCard {{
        background-color: {t['panel']};
        border: 1px solid {t['panel_edge']};
        border-radius: 22px;
    }}
    QFrame#OutCard, QFrame#SubCard {{
        background-color: {t['surface']};
        border: 1px solid {t['border']};
        border-radius: 14px;
    }}
    QFrame#StageHeader {{
        background: transparent;
        border: none;
        border-bottom: 1px solid {t['rule']};
    }}
    QFrame#RecipeHeader {{
        background: transparent;
        border: none;
        border-bottom: 1px solid {t['rule']};
    }}
    QFrame#MapFooter {{
        background: transparent;
        border: none;
        border-top: 1px solid {t['rule']};
    }}

    /* Labels */
    QLabel {{
        background: transparent;
    }}
    QLabel[role="title"] {{
        font-size: 16px;
        font-weight: 700;
        color: {t['text']};
    }}
    QLabel[role="hero"] {{
        font-size: 22px;
        font-weight: 700;
        color: {t['text']};
    }}
    QLabel[role="sec-title"] {{
        font-size: 14px;
        font-weight: 700;
        color: {t['text']};
    }}
    QLabel[role="muted"] {{
        font-size: 12px;
        color: {t['muted']};
    }}
    QLabel[role="body-muted"] {{
        font-size: 13px;
        color: {t['text_2']};
    }}
    QLabel[role="mono"] {{
        font-family: "Cascadia Mono", "Consolas", monospace;
        font-size: 12px;
        color: {t['text_2']};
    }}
    QLabel[role="pill-badge"] {{
        background-color: {t['surface_2']};
        border: 1px solid {t['border']};
        border-radius: 11px;
        padding: 3px 10px;
        font-size: 12px;
        font-weight: 600;
        color: {t['text_2']};
    }}
    QLabel[role="warn-badge"] {{
        background-color: {t['warn_soft']};
        border: 1px solid {t['warn_line']};
        border-radius: 10px;
        padding: 4px 10px;
        font-size: 12px;
        color: {t['warn']};
    }}
    QLabel[role="ok-badge"] {{
        background-color: {t['ok_soft']};
        border: 1px solid {t['ok_line']};
        border-radius: 10px;
        padding: 4px 10px;
        font-size: 12px;
        color: {t['ok']};
    }}

    /* Buttons */
    QPushButton, QToolButton {{
        background-color: {t['surface']};
        color: {t['text']};
        border: 1px solid {t['border']};
        border-radius: 10px;
        padding: 6px 13px;
        min-height: 22px;
        font-weight: 500;
    }}
    QPushButton:hover, QToolButton:hover {{
        border-color: {t['line_strong']};
        background-color: {t['hover']};
    }}
    QPushButton:disabled, QToolButton:disabled {{
        opacity: 0.45;
        color: {t['muted']};
        background-color: {t['raised']};
        border-color: {t['border']};
    }}
    QPushButton[role="primary"] {{
        background-color: {t['red']};
        border: 1px solid {t['red']};
        color: #ffffff;
        font-weight: 700;
        border-radius: 12px;
        padding: 8px 20px;
    }}
    QPushButton[role="primary"]:hover {{
        background-color: {t['red_h']};
        border-color: {t['red_h']};
    }}
    QPushButton[role="primary"]:disabled {{
        background-color: {t['raised']};
        border-color: {t['raised']};
        color: {t['muted']};
    }}
    QPushButton[role="big-primary"] {{
        background-color: {t['red']};
        border: 1px solid {t['red']};
        color: #ffffff;
        font-size: 14px;
        font-weight: 700;
        border-radius: 14px;
        padding: 10px 24px;
        min-height: 26px;
    }}
    QPushButton[role="big-primary"]:hover {{
        background-color: {t['red_h']};
        border-color: {t['red_h']};
    }}
    QPushButton[role="big-primary"]:disabled {{
        background-color: {t['raised']};
        border-color: {t['raised']};
        color: {t['muted']};
    }}
    QPushButton[role="ghost"], QToolButton[role="ghost"] {{
        background: transparent;
        border: 1px solid transparent;
        color: {t['text_2']};
        border-radius: 16px;
        padding: 5px 11px;
    }}
    QPushButton[role="ghost"]:hover, QToolButton[role="ghost"]:hover {{
        background-color: {t['hover']};
        color: {t['text']};
        border-color: transparent;
    }}
    QPushButton[role="ghost"]:checked, QToolButton[role="ghost"]:checked {{
        background-color: {t['sel']};
        color: {t['text']};
        font-weight: 600;
    }}
    QPushButton[role="link"] {{
        background: transparent;
        border: none;
        color: {t['text']};
        font-size: 12px;
        font-weight: 600;
        text-decoration: underline;
        padding: 2px 4px;
    }}
    QPushButton[role="link"]:hover {{
        color: {t['red']};
    }}

    /* Top mode pill buttons */
    QPushButton[role="nav-tab"] {{
        background: transparent;
        border: none;
        border-radius: 17px;
        color: {t['text_2']};
        font-weight: 500;
        padding: 6px 16px;
        min-height: 22px;
    }}
    QPushButton[role="nav-tab"]:hover {{
        background-color: {t['hover']};
        color: {t['text']};
    }}
    QPushButton[role="nav-tab"]:checked {{
        background-color: {t['seg_on']};
        color: {t['text']};
        font-weight: 700;
    }}

    /* Segmented control */
    QFrame#SegTrack {{
        background-color: {t['raised']};
        border-radius: 11px;
        border: none;
    }}
    QPushButton[role="seg-btn"] {{
        background: transparent;
        border: none;
        border-radius: 8px;
        color: {t['text_2']};
        font-size: 12px;
        font-weight: 500;
        padding: 4px 4px;
        min-height: 20px;
        min-width: 0px;
    }}
    QPushButton[role="seg-btn"]:hover {{
        color: {t['text']};
        background-color: {t['hover']};
    }}
    QPushButton[role="seg-btn"]:checked {{
        background-color: {t['seg_on']};
        color: {t['text']};
        font-weight: 700;
        border-bottom: 2.5px solid {t['mark']};
    }}

    /* Quick sort icon pills */
    QToolButton[role="quick-pill"] {{
        background: transparent;
        border: 1px solid transparent;
        border-radius: 13px;
        color: {t['text_2']};
        font-size: 11px;
        font-weight: 500;
        padding: 5px 1px;
    }}
    QToolButton[role="quick-pill"]:hover {{
        background-color: {t['hover']};
        color: {t['text']};
    }}
    QToolButton[role="quick-pill"]:checked {{
        background-color: {t['sel']};
        color: {t['text']};
        font-weight: 700;
        border: 1px solid {t['border']};
    }}

    /* Collapsible fold cards */
    QFrame#FoldCard {{
        background-color: transparent;
        border: none;
        border-top: 1px solid {t['rule']};
    }}
    QPushButton[role="fold-header"] {{
        background: transparent;
        border: none;
        border-radius: 8px;
        text-align: left;
        padding: 8px 4px;
        font-size: 13.5px;
        font-weight: 700;
        color: {t['text']};
    }}
    QPushButton[role="fold-header"]:hover {{
        background-color: {t['hover']};
    }}

    /* Inline param help (?) badge */
    QToolButton[role="phelp"] {{
        background-color: {t['surface_2']};
        border: 1px solid {t['line_strong']};
        border-radius: 6px;
        color: {t['text_2']};
        font-size: 11px;
        font-weight: 700;
        min-width: 18px;
        max-width: 18px;
        min-height: 18px;
        max-height: 18px;
        padding: 0px;
    }}
    QToolButton[role="phelp"]:hover {{
        background-color: {t['ink']};
        border-color: {t['ink']};
        color: {t['on_ink']};
    }}

    /* Inputs */
    QLineEdit, QComboBox, QSpinBox, QDoubleSpinBox, QPlainTextEdit {{
        background-color: {t['surface']};
        color: {t['text']};
        border: 1px solid {t['line_strong']};
        border-radius: 9px;
        padding: 5px 10px;
        min-height: 22px;
        selection-background-color: {t['sel']};
        selection-color: {t['text']};
    }}
    QLineEdit:focus, QComboBox:focus, QSpinBox:focus, QDoubleSpinBox:focus, QPlainTextEdit:focus {{
        border: 1.5px solid {t['ink']};
    }}
    QLineEdit:disabled, QComboBox:disabled, QSpinBox:disabled, QDoubleSpinBox:disabled {{
        background-color: {t['surface_2']};
        color: {t['muted']};
        border-color: {t['border']};
    }}
    QComboBox::drop-down {{
        border: none;
        width: 24px;
    }}
    QSpinBox::up-button, QDoubleSpinBox::up-button,
    QSpinBox::down-button, QDoubleSpinBox::down-button {{
        width: 18px;
        border: none;
        background: transparent;
    }}
    QComboBox QAbstractItemView {{
        background-color: {t['surface']};
        color: {t['text']};
        border: 1px solid {t['border']};
        selection-background-color: {t['sel']};
        selection-color: {t['text']};
        outline: none;
    }}

    QListWidget {{
        background-color: {t['surface']};
        color: {t['text']};
        border: 1px solid {t['border']};
        border-radius: 10px;
        padding: 4px;
        outline: none;
    }}
    QListWidget::item {{
        padding: 5px 8px;
        border-radius: 6px;
    }}
    QListWidget::item:selected {{
        background-color: {t['sel']};
        color: {t['text']};
        font-weight: 600;
    }}

    /* Checkboxes & Radios */
    QCheckBox, QRadioButton {{
        spacing: 8px;
        color: {t['text']};
        background: transparent;
    }}
    QCheckBox::indicator {{
        width: 16px;
        height: 16px;
        border-radius: 5px;
        border: 1.5px solid {t['line_strong']};
        background-color: {t['surface']};
    }}
    QCheckBox::indicator:hover {{
        border-color: {t['ink']};
    }}
    QCheckBox::indicator:checked {{
        background-color: {t['ink']};
        border-color: {t['ink']};
    }}

    /* Progress bar */
    QProgressBar {{
        background-color: {t['raised']};
        border: none;
        border-radius: 3px;
        max-height: 6px;
        min-height: 6px;
    }}
    QProgressBar::chunk {{
        background-color: {t['brand']};
        border-radius: 3px;
    }}

    /* Result table */
    QTableView {{
        background-color: {t['surface']};
        alternate-background-color: {t['surface_2']};
        color: {t['text']};
        border: none;
        gridline-color: {t['rule']};
        selection-background-color: {t['sel']};
        selection-color: {t['text']};
    }}
    QHeaderView::section {{
        background-color: {t['panel']};
        color: {t['muted']};
        font-weight: 600;
        font-size: 12px;
        border: none;
        border-bottom: 1px solid {t['rule']};
        border-right: 1px solid {t['rule']};
        padding: 6px 10px;
    }}

    /* Log console (dark terminal look just like Raster Optimizer) */
    QPlainTextEdit#LogView {{
        background-color: {t['log_bg']};
        color: {t['log_ink']};
        border: none;
        border-radius: 12px;
        font-family: "Cascadia Mono", "Consolas", monospace;
        font-size: 12px;
        padding: 12px;
    }}

    /* Scroll areas & scrollbars */
    QScrollArea {{
        background: transparent;
        border: none;
    }}
    QScrollArea > QWidget > QWidget {{
        background: transparent;
    }}
    QScrollBar:vertical {{
        background: transparent;
        width: 10px;
        margin: 2px;
    }}
    QScrollBar::handle:vertical {{
        background: {t['border']};
        border-radius: 4px;
        min-height: 28px;
    }}
    QScrollBar::handle:vertical:hover {{
        background: {t['control']};
    }}
    QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{
        height: 0px;
    }}
    QScrollBar:horizontal {{
        background: transparent;
        height: 10px;
        margin: 2px;
    }}
    QScrollBar::handle:horizontal {{
        background: {t['border']};
        border-radius: 4px;
        min-width: 28px;
    }}
    QScrollBar::handle:horizontal:hover {{
        background: {t['control']};
    }}
    QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal {{
        width: 0px;
    }}

    QToolTip {{
        background-color: {t['surface']};
        color: {t['text']};
        border: 1px solid {t['border']};
        border-radius: 8px;
        padding: 6px 10px;
        font-size: 12px;
    }}
    """
