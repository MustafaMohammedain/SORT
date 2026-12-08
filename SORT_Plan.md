# SORT — Spatial Ordering & Ranking Toolkit

**Design & roadmap v0.2 · 2026-12-08 · Author: Mustafa Mohammedain**

> One engine to sort, number and sequence vector features by **any** criterion: attributes, coordinates (E/N/Z/M of any representative point), geometry measures, position relative to other layers, space-filling curves, serpentine/reading order, nearest-neighbour paths, and raster values. It handles multiple levels and groups, sorts text with natural and language-aware rules, and offers both destructive and non-destructive outputs. It ships as a **QGIS plugin** and as a **standalone desktop app** that share the same core.

---

## 1. Goals

* **Any criterion at any level.** Every criterion can be used as the first key or as a tie-breaker, with its own direction, NULL placement and text rules.
* **Order within groups.** Spatial orders (curves, reading order, nearest-neighbour paths) are computed per group, from each group's own extent, and numbering can restart per group.
* **Choose the representative point.** Lines and polygons are reduced to the point the user picks, not a fixed centroid.
* **Readable numbers.** Row numbers, ranks and formatted IDs (`{@block}-P{n:03d}`) rather than plain integers only.
* **See before you write.** Map preview with order numbers and the sequence path, and outputs that do not have to touch the source data.
* **One engine, two front ends.** The pure-Python core (`sort_toolkit/core`) has no QGIS imports, so the plugin and the desktop app give the same results from the same JSON specification.

---

## 2. Criteria catalogue

Every criterion produces a **sort key per feature**. Keys are combined by the multi-level engine (section 3).

### 2.1 Attribute & expression
* Any field (int, real, text, date, datetime, bool), with type-aware comparison.
* Any expression (QGIS expressions in the plugin; a QGIS-style subset in the desktop app).
* Text length.
* **Custom category order** (value list, e.g. `Critical, High, Medium, Low`); unlisted values go first or last.

### 2.2 Row / identity
* Original row order (as read).
* Feature ID.
* Seeded random shuffle (reproducible, useful for QA sampling).

### 2.3 Coordinates
* **Representative point:** centroid (area-weighted) · vertex mean, *excluding the duplicated closing vertex of rings so it isn't biased* · point on surface · pole of inaccessibility (with tolerance) · bbox centre · first vertex · last vertex · line midpoint (half length).
* **Axis:** E/X, N/Y, Z, M.
* **CRS:** the layer CRS (default) or any CRS the user chooses (e.g. sort by Lat/Lon or by UTM).
* **Along azimuth θ** (clockwise from north): key = `x·sin θ + y·cos θ`. This handles grids and flight strips that are not north-aligned.

### 2.4 Geometry measures
* Area, perimeter, length (planar or ellipsoidal: Auto/Always/Never, with Auto turning on for geographic CRSs).
* Vertex count, part count, ring/hole count.
* Bbox width, height, area, Xmin, Ymin, Xmax, Ymax.
* Compactness (`4πA/P²`).
* Orientation (line start→end azimuth; polygon long-axis azimuth) and sinuosity (length ÷ straight-line distance).
* Z min/max/mean (3D geometries).

### 2.5 Relative to a reference
* Distance to a point (typed or picked on the map).
* Distance to the **nearest feature of a reference layer of any geometry type**, reprojected automatically.
* **Chainage** along a reference line, and a **signed offset** (left −, right +).
* **Angle around a centre:** clockwise or counter-clockwise, with a start azimuth (key = `(atan2(dx, dy)° − start + 360) mod 360`).
* Distance from a chosen extent corner (TL/TR/BL/BR).

### 2.6 Spatial orders (whole layer or per group)
* **Space-filling curves:** Hilbert (default) and Morton/Z-order.
* **Reading order with row tolerance:** cluster features into rows/columns using a tolerance (default derived from the row spacing), then sort within each row. Options: start corner, band axis, **rotation angle**, and **alternate direction** (serpentine/boustrophedon as a flag on this mode).
* **Nearest-neighbour chain:** greedy Euclidean path from a start corner or point, with optional **2-opt** improvement under a time budget.

### 2.7 Raster-driven
* Value of raster band *b* at the representative point (DEM, NDVI, slope, …), with NoData giving NULL.

---

## 3. Sort engine design

### 3.1 Key chain
* An ordered list of **levels**. Each level has: criterion + parameters · direction (asc/desc) · NULL placement (first/last, **independent of direction**) · text mode.
* Implementation: **multi-pass stable sort**, least-significant level first. Python's sort is stable, and `reverse=True` keeps equal elements in their original order, so descending text and language keys work without negating strings.
* **Final implicit tie-breaker: feature id**, so results are deterministic between runs.

### 3.2 Partitions (group-by)
* Partition by one or more fields or an expression. Each partition is sorted independently, and whole-layer orders (curves, reading order, NN) use that **partition's own extent**.
* Partition order: by partition key (ascending/descending), by size (largest/smallest first) or by first appearance.

### 3.3 Ranking & numbering
* Modes: **row number** (1,2,3,4) · **competition rank** (1,2,2,4) · **dense rank** (1,2,2,3).
* Start, step, restart per partition.
* **Template formatter:** `{n}`, `{n:04d}`, `{seq}`, `{group}`, any field `{@NAME}`. Example: `{@block}-P{n:03d}`.

### 3.4 Text modes
* binary (code point) · case- and accent-insensitive · **natural** (numbers inside text compared as numbers, the default) · **language rules** via Qt `QCollator` (numeric-aware), falling back to natural when `QCollator` is unavailable · custom category list.

### 3.5 Robustness rules
* NULL or empty geometry, and invalid/mixed types: placed last (configurable) and **reported** rather than dropped silently.
* Mixed-type values in one field: compared through a type-ranked key so the sort never crashes.
* Geographic CRS + planar measure: warning, with Auto switching to ellipsoidal.
* Reference layers in another CRS: **always reprojected** to the input layer's CRS.
* Map-clicked reference points are in the input layer's CRS.

---

## 4. Outputs & UI

### 4.1 QGIS plugin actions (choose one or more)

| Action | Destructive? | Notes |
|---|---|---|
| Write order / rank / ID to a field (in place) | Yes, undoable | Wrapped in one edit command (one Ctrl+Z). If the layer is **already in edit mode**, write into the edit buffer and don't commit. Values are cast to an existing field's type. Optional extra fields: level-1 value, group label. Shapefile 10-char field-name check. |
| New sorted layer (memory or file: GPKG, FlatGeobuf, SHP, GeoJSON, …) | No | Physically reordered, with an `orig_fid` field. |
| Set **feature rendering order** | No | Uses the computed order. |
| Set **attribute table default sort** | No | Sort expression on the order. |
| Select first N | No | E.g. "select the 10 largest parcels". |
| **Sequence path layer** | No | Line through representative points in order, per group, with an arrow style. |

### 4.2 Desktop app
* Open any OGR vector file (GeoPackage, Shapefile, GeoJSON, FlatGeobuf, CSV, …); pick the layer of a multi-layer file.
* Same level editor, groups, numbering, presets and JSON spec as the plugin.
* **Map preview** (order numbers, path with arrows, first feature highlighted; pan/zoom; pick points) and **table** of the features in order; live preview on layers up to 20,000 features; sorting runs in a background thread with Cancel.
* **Save result:** sorted copy (or original row order with the new fields) to GPKG/SHP/GeoJSON/FGB/CSV, plus an optional sequence-path layer.

### 4.3 Built-in presets
* Map sheet / tile numbering: reading order with serpentine, top-left.
* Parcel numbering within blocks: partition by block, reading order, `{group}-P###`.
* Survey points by road chainage: chainage + signed offset.
* Flight-line / strip order: serpentine columns with rotation.
* Largest-first.
* Clockwise around a centre (e.g. roundabout lots, radial plots).
* Alphabetical with language rules.
* Field-visit order (NN chain + 2-opt).

### 4.4 Processing provider (batch, modeler, headless)
| Algorithm | Purpose |
|---|---|
| `sort:sortfeatures` | Multi-level sort from a JSON spec → sorted layer and/or order field. |
| `sort:spatialorder` | Curves, reading/serpentine, NN chain (per group), modeler-friendly parameters. |
| `sort:sequencepath` | Path layer from an order. |

---

## 5. Architecture

### 5.1 Folder layout
```
sort_toolkit/                 # QGIS plugin (display name "SORT")
├── core/                     # PURE PYTHON – no QGIS imports; shared with the desktop app
│   ├── criteria.py           #   criterion catalogue (labels, parameters)
│   ├── spec.py               #   JSON specification + validation
│   ├── collation.py          #   binary / casefold / natural / QCollator + fallback
│   ├── curves.py             #   Hilbert, Morton
│   ├── sequencing.py         #   reading order/serpentine, NN chain, 2-opt, angle
│   ├── engine.py             #   multi-pass stable sort, partitions, tie-break
│   └── numbering.py          #   row/rank/dense + template formatter
├── qgis_bridge/              # keys from QgsFeatures, writers, layer actions
├── gui/                      # dock, parameter widgets, preview overlay, presets
├── processing/               # provider + algorithms
└── resources/presets/*.json  # shared with the desktop app

sort_desktop/                 # standalone app (PySide6 + GeoPandas/pyogrio, Shapely, pyproj, rasterio)
├── data.py                   # reading vectors/rasters
├── expressions.py            # QGIS-style expression subset
├── keys.py                   # keys from Shapely geometries (same rules as qgis_bridge)
├── runner.py · writers.py    # run a spec; save sorted copy / sequence path
└── app.py · canvas.py · widgets.py · presets.py
```

### 5.2 Compatibility
* Plugin: `qgisMinimumVersion=3.34` · `qgisMaximumVersion=4.99`; all Qt imports through the `qgis.PyQt` shim, so one ZIP runs on QGIS 3 (Qt5) and QGIS 4 (Qt6); no external dependencies.
* Desktop: Python 3.10 – 3.13 with the packages in `requirements-desktop.txt`; Windows, Linux and macOS.

### 5.3 Performance strategy
* Read once, requesting only the needed attributes, and skip geometry when no key uses it (plugin).
* Keep only `(fid, key₁…keyₙ)` tuples in memory.
* Build `QCollator.sortKey()` keys once per value.
* Use a spatial index for NN chains and reference-layer distances (grid buckets in the core; `QgsSpatialIndex` / Shapely `STRtree` in the front ends). Run 2-opt under a time budget.
* Write in batches; offer a direct-write mode (**no undo**, with an explicit warning) for very large layers.

---

## 6. Testing & QA

* **Unit tests (core, no QGIS):** collation modes, curves (known Hilbert/Morton indices), reading-order clustering, NN/2-opt (tour length never increases), ranks, templates, NULL/tie behaviour, determinism.
* **QGIS integration tests:** in-place undo, edit-buffer behaviour, each writer format, CRS reprojection, geographic-CRS measures, Processing algorithms, dock and plugin lifecycle.
* **Desktop tests:** expressions, geometry keys, every sample layer, writers (GPKG/GeoJSON/FGB/CSV), sequence path, window smoke test (offscreen Qt).
* **Golden datasets** (`sample_data/sort_demo_pack.gpkg` + DEM): rotated map-sheet grid, parcels in blocks, survey points along a curved road, 3D points with a matching DEM, radial landmarks, rotated flight strips.
* **Platform check for `QCollator`:** keep the pure-Python natural-sort fallback for builds without ICU.

---

## 7. Roadmap

| Phase | Version | Scope | Status |
|---|---|---|---|
| **1 – Engine & plugin** | 0.1 | Unlimited levels, partitions, tie-break · all criteria of section 2 · ranks + templates · in-place (undo) + new layer · rendering order, attribute-table sort, sequence path, select first N · dock UI with map preview · presets · 3 Processing algorithms | Done |
| **2 – Desktop app** | 0.1 | Standalone PySide6 app on the shared core: file reader, expression subset, map + table preview, presets/JSON spec, save sorted copy + sequence path, launchers (`SORT Desktop.bat` / `.pyw` / `run_desktop.sh`) | Done |
| **3 – Publish** | 1.0 | Release on plugins.qgis.org · GitHub release with the plugin ZIP · docs site | Next |
| **4 – Desktop packaging** | 1.x | **Single-file Windows `.exe`** of the desktop app (PyInstaller), so it runs without installing Python; signed installer later | Planned |
| **5 – Later** | 1.x | Zonal raster statistics (mean/min/max inside polygons) · Peano curve · network-distance ordering · atlas helper · command-line runner over `core/` (`python -m sort_desktop --spec spec.json in.gpkg out.gpkg`) · M values in the desktop reader | Driven by user feedback |

---

## 8. Packaging & publishing checklist

* `metadata.txt`: name=SORT · author=Mustafa Mohammedain · email=mustafazadk@gmail.com · repository/tracker = `https://github.com/MustafaMohammedain/sort` · homepage = `https://mustafamohammedain.github.io/sort/` · category=Vector · `hasProcessingProvider=yes` · `experimental=False`.
* Include the `LICENSE` file in the ZIP; the ZIP folder name equals the package name (`sort_toolkit`) — build with `python scripts/build_zip.py`.
* Changelog in `metadata.txt` · SVG icon that works on light and dark themes.
* Desktop: `requirements-desktop.txt` pinned to minimum versions; `.venv-desktop/` and `build/` are git-ignored.
* Local location: `D:\PROJECTS & APPS\03 GeoTools\SORT`.

---

## 9. Licence

* **GPL-2.0-or-later**, matching QGIS.
* Positioning statement (plugin "about"): *"Multi-level, group-aware sorting, numbering and sequencing of vector features: attributes, coordinates (X/Y/Z/M), geometry, reference layers, space-filling curves, serpentine/reading order, nearest-neighbour paths and raster values, with natural and language-aware text sorting and non-destructive outputs."*

---

## 10. Platform references

* QGIS Python API: https://qgis.org/pyqgis/master/
* Migrate plugins to QGIS 4: https://plugins.qgis.org/docs/migrate-qgis4
* Qt `QCollator`: https://doc.qt.io/qt-6/qcollator.html
* Shapely: https://shapely.readthedocs.io/ · pyogrio: https://pyogrio.readthedocs.io/ · pyproj: https://pyproj4.github.io/pyproj/ · rasterio: https://rasterio.readthedocs.io/
