# Changelog

All notable changes to **SORT — Spatial Ordering & Ranking Toolkit** are documented here.

## Unreleased — UX Simplification & GeoTools Visual Alignment

### SORT Desktop
- **Raster Optimizer / GeoTools Visual System**: Adopted the floating rounded-panel aesthetic, `Outfit` + `Geist Mono` typography, neutral chrome + GeoTools Crimson primary CTA, and a built-in **Light / Dark** theme toggle.
- **Simple / Advanced Progressive Disclosure**: Added a **Quick Sort** two-tone icon rail (`East / North`, `Field`, `Grid`, `Size`, `Advanced`) up front for everyday sorting in 1–2 clicks, while tucking multi-level stacking, all 21 criteria, grouping, numbering modes/ID templates, NULL/text rules, and output extras into clean collapsible fold-cards with live summary badges.
- **Param Help (`?`) & Floating Start Card**: Added toggleable inline parameter help badges, a drag-and-drop empty-state start card with a one-click **Try a sample** launcher, and top-bar **Presets** and **Settings & Spec Sharing** dialogs.
- **Richer Map Canvas**: Light/Dark map palettes, distinct Start (crimson ring) and End (green square) markers, directional arrowheads, and per-group path colors.

### QGIS Plugin Dock
- Added a **Quick Sort** strip (`E / N`, `Field`, `Reading`, `Size`, `More…`) at the top of the dock.
- Collapsed multi-level stack, NULL & text rules, advanced criterion parameters (`More criterion options`), advanced numbering/templates, and advanced outputs by default with live summary subtitles.
- Styled the primary **Run** button with the GeoTools Crimson accent.

### Sample Data, Visuals & Documentation
- Added `sample_data/points_simple.gpkg` (20 well-spaced points) as the easiest starter file, spread the 6 showcase layers in `sort_demo_pack.gpkg` into separate non-overlapping zones with generous spacing, and added 4 ready-to-run JSON recipes in `sample_data/recipes/`.
- Plain-language names everywhere: `East / North`, `Grid` (zig-zag), `Size`, `Save As`, `Numbering`, `More save options`; the QGIS dock now starts in Simple mode and only shows Category / Method / Sort levels / NULL & text rules after clicking **Advanced**.
- Added `scripts/render_sample_visuals.py` to reproducibly generate `sample-atlas.png`, `compare-orders.png`, and Light/Dark desktop previews.
- Aligned `docs/` styling with the GeoTools / Raster Optimizer design tokens.

## 0.1.0 — Initial Release
- 21 sort criteria across 7 families, 20 geometry measures, 8 representative points, unlimited sort levels, per-group spatial ordering, natural & locale-aware text collation, rank modes & ID templates, non-destructive QGIS outputs, 3 Processing algorithms, standalone PySide6 desktop app, and 89 automated tests.
