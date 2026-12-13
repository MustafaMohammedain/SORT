<p align="center">
  <img src="assets/icon.svg" alt="SORT logo" width="96" height="96" />
</p>

<h1 align="center">SORT — Spatial Ordering &amp; Ranking Toolkit</h1>

<p align="center">
  <b>Sort, number, and sequence vector features by any criterion — with unlimited levels, groups, language-aware text order, formatted IDs, non-destructive outputs, and Processing algorithms</b><br/>
  A QGIS plugin and a standalone desktop app sharing one engine · 21 criteria (20 geometry measures) · 8 representative points · Rotated serpentine, Hilbert, Z-order &amp; NN paths
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Version-0.1.0-fa1228?style=flat-square" alt="Version 0.1.0" />
  <img src="https://img.shields.io/badge/QGIS-3.34%20%E2%80%93%204.99-589632?style=flat-square&logo=qgis&logoColor=white" alt="QGIS 3.34 - 4.99" />
  <img src="https://img.shields.io/badge/Qt-Qt5%20%7C%20Qt6-41CD52?style=flat-square&logo=qt&logoColor=white" alt="Qt5 | Qt6" />
  <img src="https://img.shields.io/badge/Desktop-Windows%20%7C%20Linux%20%7C%20macOS-1b222c?style=flat-square" alt="Desktop app: Windows, Linux, macOS" />
  <img src="https://img.shields.io/badge/License-GPL--2.0--or--later-6b7280?style=flat-square" alt="GPL-2.0-or-later" />
</p>

<p align="center">
  <a href="https://mustafamohammedain.github.io/sort/">Complete Web Guide</a> ·
  <a href="docs/index.html">Local Docs</a> ·
  <a href="sample_data/README.md">Sample Data</a> ·
  <a href="#install">Install</a> ·
  <a href="#desktop-app">Desktop App</a> ·
  <a href="#presets">8 Presets</a> ·
  <a href="#processing">Processing</a> ·
  <a href="#brand--logo-assets">Logo Studio</a>
</p>

---

<p align="center">
  <img src="docs/assets/img/desktop-preview.png" alt="SORT Desktop (Light theme) numbering parcels block by block in serpentine reading order, with the Quick Sort rail and collapsible advanced cards" width="100%" />
</p>
<p align="center">
  <img src="docs/assets/img/desktop-preview-dark.png" alt="SORT Desktop (Dark theme) running a one-click East / North sort on points_simple" width="100%" />
</p>

## Simple First, Power When You Need It

SORT opens in **Simple mode** with a one-click **Quick Sort** rail for the tasks GIS users need most—while keeping all **21 criteria**, unlimited multi-level tie-breakers, grouping, ID templates, text collation, and output extras tucked neatly behind collapsible cards and the **Advanced** toggle:

| Everyday GIS Task | Quick Sort / Preset | Try It On (`sample_data/`) |
|---|---|---|
| Number boreholes / poles **West → East** or **North → South** | **East / North** | `points_simple.gpkg` |
| Sort alphabetically or numerically (`A2` before `A10`) | **Field** (`Natural` text order by default) | `parcels` |
| Number map sheets or parcels in **reading / serpentine order** | **Reading** (`Top-L` / `Serpentine` / `Grid rotation`) | `rotated_map_sheets`, `parcels` |
| Rank polygons or lines **largest / longest first** | **Size** (`Area` / `Length` / `Perimeter`) | `ne_110m_admin_0_countries.geojson` |
| Station points along a road (**chainage & left/right offset**) | **Advanced** → *Relative to a reference* / Preset 03 | `survey_points_3d` + `road_corridor` |
| Shortest field-visit sequence or **Hilbert / Z-order** curve | **Advanced** → *Spatial orders* / Preset 07 | `survey_points_3d`, `landmarks_radial` |
| Sample **DEM elevation** at each feature | **Advanced** → *Raster value at point* | `survey_points_3d` + `sort_demo_dem.tif` |

## What is in SORT v0.1.0

| Capability | Details |
|---|---|
| **Unlimited Sort Levels** | Stack as many levels as needed; every criterion works at any level, each with its own **direction**, **NULL placement** (`first` / `last` regardless of direction), and **text rules**. Feature ID is the deterministic tie-breaker. |
| **21 Criteria (7 Families)** | **Attributes:** field value, expression, custom category order (`Critical, High, Medium, Low`), text length · **Row:** original row order, feature ID, seeded random · **Coordinates:** `X/E`, `Y/N`, `Z`, `M` of the point you choose (optionally in another CRS), position along any azimuth · **20 Geometry Measures:** area, perimeter, length (ellipsoidal Auto/Always/Never), vertex/part/ring/hole counts, bbox W/H/area/Xmin/Ymin/Xmax/Ymax, compactness (`4πA/P²`), orientation, sinuosity, Z min/max/mean · **Relative to Reference:** distance to point or nearest feature of another layer, **chainage** &amp; **signed offset** (`−` left / `+` right) along a road/line, angle around a centre, corner distance · **Spatial Orders:** **reading order / serpentine** (rows/columns, any corner, rotated grids), **Hilbert** &amp; **Z-order (Morton)** curves, **nearest-neighbour path** (+ 2-opt) · **Raster:** DEM / raster band value at the feature |
| **8 Representative Points** | Choose how lines &amp; polygons are represented: centroid, mean of vertices (closing vertex excluded), point on surface, pole of inaccessibility, bbox centre, first/last vertex, or line midpoint |
| **Groups &amp; Per-Group Spatial Order** | Group by fields or an expression; spatial orders use each group's own extent and numbering can restart per group (`key_asc`, `key_desc`, `size_desc`, `size_asc`, `first_seen`) |
| **Natural &amp; Language-Aware Text** | Natural numeric chunks (`P2` before `P10`) + Qt `QCollator` language rules, case/accent-insensitive or exact code-point order |
| **Numbering &amp; ID Templates** | Row number (`1,2,3,4`), competition rank (`1,2,2,4`), dense rank (`1,2,2,3`), start/step, and ID templates such as `{@block}-P{n:03d}` (`{n}`, `{n:04d}`, `{seq}`, `{group}`, `{@FIELD}`) |
| **Outputs &amp; Map Preview** | QGIS: write to the layer as **one undo step** (leaves open edits untouched) · save immediately / fast direct write · new sorted layer or file (GPKG/FGB/SHP/GeoJSON keeping `orig_fid`) · **layer drawing order** · **attribute-table sort** · **sequence-path layer** (any geometry type) · select first *N* · live **on-map preview** with order numbers |
| **Processing (3 Algorithms)** | `sort:sortfeatures` (full JSON spec), `sort:spatialorder` (modeler-friendly), `sort:sequencepath` (points, lines, or polygons) |
| **Desktop App** | The same engine and presets without QGIS: open GeoPackage / Shapefile / GeoJSON / FlatGeobuf / CSV, live map + table preview, save a sorted copy (see [Desktop App](#desktop-app)) |
| **Presets &amp; Sharing** | **8 built-in presets** + your own saved presets · settings copy/paste as JSON between the plugin, the desktop app and Processing |

---

## Visual Overview & Sample Data Showcase

<p align="center">
  <img src="docs/assets/img/sample-atlas.png" alt="SORT Sample Data Atlas showing all 8 vector layers and Float32 DEM" width="100%" />
</p>

<p align="center">
  <img src="docs/assets/img/compare-orders.png" alt="Real-data order comparisons computed directly by SORT Core" width="100%" />
</p>

<p align="center">
  <img src="docs/assets/img/diag-reading-serpentine.svg" alt="Reading order vs 25 degree rotated serpentine grid" width="100%" />
</p>

<p align="center">
  <img src="docs/assets/img/diag-curves-nn.svg" alt="Hilbert curve, Z-order curve, and Nearest-neighbour + 2-opt path comparison" width="100%" />
</p>

<p align="center">
  <img src="docs/assets/img/diag-groups-templates.svg" alt="Per-group spatial ordering and {@block}-P{n:03d} ID templates" width="100%" />
</p>

---

<a id="install"></a>
## Install the QGIS plugin

1. Download [`sort_toolkit-0.1.0.zip`](https://github.com/MustafaMohammedain/sort/releases/latest) (or build it with `python scripts/build_zip.py`).
2. In QGIS: **Plugins ▸ Manage and Install Plugins ▸ Install from ZIP**.
3. Choose `sort_toolkit-0.1.0.zip`.
4. Open the panel from **Vector ▸ SORT** or the toolbar icon.

---

<a id="desktop-app"></a>
## Desktop App (no QGIS needed)

**SORT Desktop** runs the plugin's own engine (`sort_toolkit/core`) and presets as a standalone window, so results match the plugin.

**Run it**

1. Install [Python 3.12](https://www.python.org/downloads/) (3.10 – 3.13 work).
2. Double-click **`SORT Desktop.bat`**. The first run creates a private environment in `.venv-desktop` and installs [`requirements-desktop.txt`](requirements-desktop.txt) (PySide6, GeoPandas, pyogrio, Shapely, pyproj, rasterio). Later runs open the app straight away.
   `SORT Desktop.pyw` does the same once the environment exists. On Linux / macOS: `./run_desktop.sh`. From a terminal: `python -m sort_desktop [file]`.

**Use it**

1. **File ▸ Open layer** (GeoPackage, Shapefile, GeoJSON, FlatGeobuf, CSV, KML, …). Multi-layer files show a layer list.
2. Set the sort levels, **Group by**, and **Numbering** exactly as in the plugin. Reference lines/layers can be other layers of the same GeoPackage or any file.
3. The **Map** tab shows the order path and numbers (pan, wheel-zoom, double-click to fit, **Pick** points for distance/angle/start criteria); the **Table** tab lists the features in order. **Live preview** updates as you change settings (or press **Preview** / F5).
4. **Save result** (Ctrl+S) writes a sorted copy — GeoPackage (as a layer, so it can go into the input GeoPackage under a new name), Shapefile, GeoJSON, FlatGeobuf, or CSV (with the representative point's x/y) — with the order fields and `orig_fid`. Options: keep the original row order, and save a **sequence path** layer.
5. **Presets and sharing:** the same built-in presets as the plugin; **Copy spec / Paste spec** moves settings to and from the plugin and `sort:sortfeatures`; **File ▸ Open/Save settings** keeps them as JSON files.

**Differences from the plugin:** expressions are a QGIS-style subset (`"field"`, `'text'`, arithmetic, `||`, comparisons, `AND/OR/NOT`, `IS NULL`, `IN`, `LIKE/ILIKE`, `CASE`, `$id $area $length $perimeter $x $y`, and common functions such as `upper`, `lower`, `substr`, `left`, `right`, `lpad`, `concat`, `coalesce`, `if`, `round`, `to_int`, `regexp_substr`; see **Help ▸ Expression help**). M values are not read (GDAL/pyogrio drops them). Polygon *Orientation* is the azimuth of the long side of the minimum rotated rectangle. Results are saved as a new file rather than edited in place.

---

## Sample Data (`sample_data/`)

The repository includes a tailored **SORT Showcase Pack** (`EPSG:32640`) and **open datasets** so every feature can be tried immediately — see [`sample_data/README.md`](sample_data/README.md) for the full cookbook:

- `sample_data/points_simple.gpkg` — 20 well-spaced points: the easiest file to try **East / North** and **Grid** sorting.
- `sample_data/sort_demo_pack.gpkg` — 6 pre-shuffled layers, each in its own non-overlapping zone: `rotated_map_sheets` (48 sheets rotated 25°), `parcels` (24 parcels across `BLK1`–`BLK3` with `A1`, `A2`, `A10`, ties &amp; `NULL`s), `road_corridor` (1.8 km curved `LineStringZ`), `survey_points_3d` (`PointZ` stations left &amp; right with `priority`), `flight_strips` (30 rotated UAV footprints), and `landmarks_radial` (16 radial landmarks).
- `sample_data/recipes/` — 4 ready-to-load JSON specs paired with the sample layers.
- `sample_data/sort_demo_dem.tif` — Aligned Float32 DEM (`160×140`, 20 m, with corner NoData patch).
- `sample_data/natural_earth/` — Public Domain Natural Earth GeoJSONs: `ne_110m_populated_places.geojson` (243 cities), `ne_110m_admin_0_countries.geojson` (177 countries for ellipsoidal area/compactness), `ne_110m_rivers_lake_centerlines.geojson` (13 rivers).
- `sample_data/qgis_training/srtm_41_19.tif` — QGIS Training Manual SRTM GeoTIFF DEM (`CC-BY-SA`).

---

<a id="processing"></a>
## Quick Start &amp; Processing

1. Pick the layer. Level 1 defaults to *Field value*. Choose a family and criterion, then set its parameters.
2. Add tie-breaker levels with **+**.
3. Optional: **Group by** a field (e.g. `block`) to sort spatially and restart numbering within each group.
4. Set the order field and, optionally, an ID template (`{@block}-P{n:03d}`).
5. Click **Preview on map** to inspect the path and numbers on the canvas, then click **Run**.

```python
import json, processing

spec = {
  "levels": [{"criterion": "reading_order",
              "params": {"start_corner": "TL", "serpentine": True, "rotation": 25}}],
  "partition": {"fields": ["block"]},
  "numbering": {"field": "parcel_id", "template": "{@block}-P{n:03d}"}
}
processing.run("sort:sortfeatures", {"INPUT": layer, "SPEC": json.dumps(spec),
                                     "OUTPUT": "memory:"})
```

The dock panel's **Copy as Processing spec** button exports this exact JSON for `sort:sortfeatures` (and the desktop app's **Paste spec** accepts it). You can also invoke `sort:spatialorder` and `sort:sequencepath` directly from Model Designer or Batch Processing.

<a id="presets"></a>
## 8 Built-in Presets

1. **Map sheets: serpentine from top-left** (`reading_order`, `S{n:03d}`)
2. **Parcels within blocks** (`reading_order` + `point_on_surface`, grouped, `{group}-P{n:03d}`)
3. **Survey points by road chainage** (`chainage` → `offset`, writes `station` + `chainage`)
4. **Largest area first** (`measure: area` ↓, competition rank `size_rank`)
5. **Clockwise around the centre** (`angle` from North `0°`)
6. **Alphabetical, language rules** (`attribute` with `text_mode: "locale"`, QGIS / system language)
7. **Field visit order** (`nn_chain` + 2-opt, `visit_no`)
8. **Flight strips** (`reading_order` columns, BL, serpentine, configurable rotation)

---

## Tests &amp; Measured Speed

* `tests/core` — 33 pure-Python engine tests (no QGIS).
* `tests/qgis` — 36 QGIS integration tests: rotated grids, block parcels + templates + one-step undo + open edit sessions, road chainage &amp; signed offset, Z/DEM sampling, NULL/empty/multipart geometries, ellipsoidal WGS 84 area, GPKG round-trips, rendering order, attribute-table sort, 10-char shapefile names, all 3 Processing algorithms, dock forms, and plugin load/unload (run inside QGIS 3.34+).
* `tests/desktop` — 20 desktop tests: expressions, geometry keys, every sample layer, ellipsoidal area, writers (GPKG/GeoJSON/FGB/CSV), sequence path, and a window smoke test.

| Criterion (QGIS plugin, random points, read + sort + number) | 10,000 pts | 100,000 pts |
|---|---|---|
| Number field | 0.07 s | 1.2 s |
| Text, natural | 0.13 s | 1.9 s |
| Text, language rules | 0.19 s | 3.2 s |
| X coordinate | 0.11 s | 1.5 s |
| Hilbert curve | 0.14 s | 2.1 s |
| Reading order (serpentine) | 0.15 s | 2.3 s |
| Nearest-neighbour path (no 2-opt) | 0.17 s | 2.8 s |
| Write in place (100,000, one undo step) | — | 0.34 s |

## Known Limitations (v0.1)

* **QGIS 4 readiness:** Uses `qgis.PyQt` shims and scoped enums for QGIS 4 (Qt6); the full suite ran on QGIS 3.34 (Qt5).
* **Large in-place undo:** Writing 100,000 features takes ~0.34 s, but QGIS's own undo/rollback scales quadratically with edits (≈ 4 s for 10,000). Above 10,000 features, use *Save edits immediately*, *direct write*, or a *new sorted layer*.
* **Threading:** The plugin panel runs on the main thread with progress + Cancel; Processing algorithms flag `NoThreading` because reference layers are read from the project. The desktop app sorts in a background thread.
* **Nearest-neighbour path:** Straight-line Euclidean path, not obstacle-aware road routing.
* **Chainage:** Uses the merged reference line; disconnected segments accumulate positions sequentially.
* **Automatic band tolerance:** Heuristic based on largest gap in row spacing; specify a manual tolerance on irregular layouts.

---

## Brand &amp; Logo Assets

Designed following the **GeoTools** visual standard (Cool Silver `#b6c0cb` + GeoTools Crimson `#fa1228` + Pure White `#ffffff` interior knockouts on a transparent `64×64` canvas):

- **Primary Logo (`V3-N1. Numbered Tour`):** [`assets/icon.svg`](assets/icon.svg) · [`assets/icon.png`](assets/icon.png) (`256×256`) · [`assets/sort.ico`](assets/sort.ico) (9-frame `16`–`256 px`) · [`sort_toolkit/resources/sort.svg`](sort_toolkit/resources/sort.svg)
- **Optional Alt (`V5-N2B. Pure Open 1·2·3`):** [`assets/icon-alt-v5n2b.svg`](assets/icon-alt-v5n2b.svg)
- **Interactive Studio &amp; Concept Sheet:** [`assets/logo-studio.html`](assets/logo-studio.html) · [`assets/logo_concepts.png`](assets/logo_concepts.png)

---

## Repository Structure

```text
SORT/
├── assets/                 brand icon (SVG, PNG, 9-frame ICO), alt icon, interactive logo studio
├── docs/                   GitHub Pages guide (Light/Dark/Auto)
├── sample_data/            showcase GeoPackage & DEM + Natural Earth & QGIS SRTM samples
├── scripts/                build_zip.py, build_brand_assets.py, build_sample_data.py
├── sort_toolkit/           QGIS plugin package (core, qgis_bridge, processing, gui, resources)
├── sort_desktop/           desktop app (PySide6 window, GeoPandas/Shapely/pyproj/rasterio reader & writers)
├── tests/                  core, QGIS integration, and desktop tests
├── SORT Desktop.bat        Windows launcher (sets up .venv-desktop on first run)
├── SORT Desktop.pyw        double-click launcher once the environment exists
├── run_desktop.sh          Linux / macOS launcher
├── requirements-desktop.txt
├── README.md
└── SORT_Plan.md            design & roadmap
```

## Develop

```bash
pip install pytest
python -m pytest tests/core                                   # engine, no QGIS
pip install -r requirements-desktop.txt
QT_QPA_PLATFORM=offscreen python -m pytest tests/desktop      # desktop app
QT_QPA_PLATFORM=offscreen python -m pytest tests/qgis         # needs PyQGIS on PYTHONPATH
python scripts/build_zip.py                                   # dist/sort_toolkit-<version>.zip
```

## License

© 2026 Mustafa Mohammedain · `mustafazadk@gmail.com` · [GPL-2.0-or-later](LICENSE)
