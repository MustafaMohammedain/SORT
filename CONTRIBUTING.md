# Contributing to SORT

Thank you for your interest in improving **SORT — Spatial Ordering & Ranking Toolkit**!

## Project Layout

- `sort_toolkit/core/` — Pure-Python sorting, sequencing, numbering, and spec validation engine (shared by QGIS and Desktop).
- `sort_toolkit/gui/` — QGIS dock panel and parameter widgets.
- `sort_toolkit/processing/` — QGIS Processing Toolbox algorithms (`sort:sortfeatures`, `sort:spatialorder`, `sort:sequencepath`).
- `sort_desktop/` — Standalone PySide6 desktop application with the GeoTools / Raster Optimizer visual theme.
- `sample_data/` — Showcase GeoPackage, Float32 DEM, Natural Earth / SRTM samples, and JSON recipes.
- `scripts/` — Reproducible builders for sample data, brand assets, release ZIPs, and showcase visualizations.
- `tests/` — `core/`, `desktop/`, and `qgis/` automated test suites.

## Running Tests

```bash
# Pure-Python engine tests
pytest tests/core

# Desktop engine, writers, and GUI smoke tests
.venv-desktop/Scripts/python.exe -m pytest tests/desktop

# QGIS integration tests (inside OSGeo4W / QGIS Python)
pytest tests/qgis
```

## Rebuilding Sample Data & Visuals

```bash
.venv-desktop/Scripts/python.exe scripts/build_sample_data.py
.venv-desktop/Scripts/python.exe scripts/render_sample_visuals.py
```

## Guidelines

- Keep `sort_toolkit/core/` free of QGIS and Qt widget imports so both the QGIS plugin and Desktop app stay 100% identical in behavior.
- Preserve progressive disclosure in both UIs: everyday tasks should stay 1–2 clicks in Simple mode while power-user options live in collapsible sections or Advanced mode.
- Follow the GeoTools visual standard (Cool Silver + GeoTools Crimson accents, Light & Dark theme parity).
