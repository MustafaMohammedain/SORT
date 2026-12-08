# SORT Sample Data Pack

Ready-to-use vector and raster datasets for testing every criterion, grouping mode, text collation rule, ID template, output mode, and Processing algorithm in **SORT v0.1.0**.

---

## 1. Included Datasets

### A. `sort_demo_pack.gpkg` + `sort_demo_dem.tif` *(SORT Showcase Pack — EPSG:32640)*
Generated reproducibly by [`scripts/build_sample_data.py`](../scripts/build_sample_data.py) around `E=600000, N=2600000` (WGS 84 / UTM Zone 40N). Every vector layer is pre-shuffled so input row order never masks sorting bugs.

| Layer / File | Type | Features / Size | Key Fields | Ideal For Testing |
|---|---|---|---|---|
| `rotated_map_sheets` | Polygon | 48 sheets (6×8 grid, **25° CCW**) | `sheet_code`, `row_hint`, `col_hint` | **Reading order / serpentine** on rotated grids (Preset 01) |
| `parcels` | Polygon | 24 parcels in `BLK1`–`BLK3` | `block`, `name` (`A1`, `A2`, `A10`, `B2`, `B10`, `Barka`, `Muscat`, `Nizwa`…), `score` (ties + `NULL`s) | **Natural text order**, **Group by** (`block`), **ID templates** (`{@block}-P{n:03d}`), **Row / Rank / Dense rank**, **NULL first/last** (Presets 02, 04, 06) |
| `road_corridor` | LineStringZ | 1 curved 1.8 km corridor | `road_name`, `highway_cls` | Reference line for **Chainage** & **Signed offset**, **Sinuosity**, **Orientation**, **Z min/max/mean** |
| `survey_points_3d` | PointZM | 36 stations left & right of road | `station_tag`, `priority` (`Critical/High/Medium/Low/Archive`), `design_off` | **Chainage + signed offset** (Preset 03), **Distance to layer**, **Z & M coordinates**, **Custom category order**, **Nearest-neighbour path** (Preset 07), **Raster DEM value** |
| `flight_strips` | Polygon | 30 rotated UAV footprints (18°) | `frame_id`, `strip_hint` | **Flight strips** serpentine columns (Preset 08), **Position along azimuth**, **20 geometry measures** |
| `landmarks_radial` | Point | 16 radial landmarks | `name_en`, `radius_m` | **Angle around centre** (Preset 05), **Distance to point**, **Extent corner distance**, **Hilbert & Z-order curves** |
| `sort_demo_dem.tif` | Raster (Float32) | 160×140 px (20 m) + corner NoData | Band 1 elevation (15–185 m) | **Raster value at point** (elevations match `survey_points_3d` Z values) |

### B. Downloaded Real-World Open-Source GIS Datasets

| File | Source & License | Geometry / Size | Ideal For Testing |
|---|---|---|---|
| `natural_earth/ne_110m_populated_places.geojson` | [Natural Earth](https://github.com/nvkelso/natural-earth-vector) (`Public Domain / CC0`) | Points (243 cities with `NAME`, `POP_MAX`, `ADM0NAME`, `ELEVATION`) | Multi-level sort (`POP_MAX` ↓, then `NAME`), **Hilbert / Z-order** on geographic CRS (`EPSG:4326`), **CRS transform** |
| `natural_earth/ne_110m_admin_0_countries.geojson` | [Natural Earth](https://github.com/nvkelso/natural-earth-vector) (`Public Domain / CC0`) | MultiPolygons (177 countries with `CONTINENT`, `SUBREGION`, `NAME`, `POP_EST`) | **Ellipsoidal area & compactness** (`Auto` on `EPSG:4326`), **Group by `CONTINENT`**, multipart **Representative points** (`Pole of inaccessibility` vs `Centroid`) |
| `natural_earth/ne_110m_rivers_lake_centerlines.geojson` | [Natural Earth](https://github.com/nvkelso/natural-earth-vector) (`Public Domain / CC0`) | LineStrings (rivers with `name`, `scalerank`) | **Ellipsoidal length**, **Sinuosity**, **First/Last vertex vs Midpoint**, **Distance to nearest river** |
| `qgis_training/srtm_41_19.tif` | [QGIS Training Data](https://github.com/qgis/QGIS-Training-Data) (`CC-BY-SA`) | GeoTIFF SRTM DEM (`EPSG:4326`) | Real-world DEM sampling with **Raster value at point** |

---

## 2. Quick Try-It Cookbook (QGIS plugin or SORT Desktop)

1. **Rotated Map Sheets (Serpentine):** Load `rotated_map_sheets` → Preset **01 Map sheets: serpentine from top-left** → set **Grid rotation** to `25°` → click **Preview on map**.
2. **Parcels & Block Templates:** Load `parcels` → Preset **02 Parcels within blocks** or **06 Alphabetical, language rules** → Group by `block` → ID template `{@block}-P{n:03d}` → observe `A2` before `A10` (natural order).
3. **Road Chainage & Signed Offset:** Load `road_corridor` and `survey_points_3d` → select `survey_points_3d` → Preset **03 Survey points by road chainage** → set Reference line layer to `road_corridor` → add **Sequence path layer** output.
4. **DEM Elevation & 3D Check:** Load `survey_points_3d` and `sort_demo_dem.tif` → Criterion **Raster → Raster value at point** → Band `1` → compare against Criterion **Coordinates → Z**.
5. **Global Ellipsoidal Measures:** Load `ne_110m_admin_0_countries.geojson` → Group by `CONTINENT` → Criterion **Geometry measure → Area** (`Auto` ellipsoidal) → Mode **Dense rank** → Template `{group}-{n:02d}`.
