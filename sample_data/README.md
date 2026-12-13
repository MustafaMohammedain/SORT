# SORT Sample Data

Small, clean datasets to try SORT in under a minute. Every layer is shuffled on purpose, so you can see SORT put it back in order.

<p align="center">
  <img src="../docs/assets/img/sample-atlas.png" alt="SORT sample data atlas" width="100%" />
</p>

---

## Start here

| File | What's inside | Try this |
|---|---|---|
| `points_simple.gpkg` | 20 well-spaced points in 4 rows | **East / North** → West → East. Then try **Grid** → Top-L, Zig-zag. |

That's all you need for everyday sorting.

---

## More examples — `sort_demo_pack.gpkg`

Six layers, each in its own area so nothing overlaps when you open them all in QGIS (EPSG:32640).

| Layer | What's inside | Try this |
|---|---|---|
| `parcels` | 24 parcels in 3 blocks (`BLK1`–`BLK3`) | **Grid** + **Group by** `block` + Numbering template `{@block}-P{n:02d}` |
| `rotated_map_sheets` | 48 map sheets on a tilted (25°) grid | **Grid** → Zig-zag, Angle `25°` |
| `flight_strips` | 30 drone photo frames in 5 strips | **Grid** → Cols, Start Bot-L, Zig-zag |
| `road_corridor` | One 1.8 km road line | Used as the reference line for chainage |
| `survey_points_3d` | 36 stations either side of the road | **Advanced** → *Chainage along a line* (pick `road_corridor`) |
| `landmarks_radial` | 16 points in a circle | **Advanced** → *Angle around a centre* (clockwise) |

`sort_demo_dem.tif` is an elevation raster covering all layers — use it with **Advanced** → *Raster value at point*.

<p align="center">
  <img src="../docs/assets/img/compare-orders.png" alt="Example sort results on the sample data" width="100%" />
</p>

---

## Real-world data (open licence)

| File | What's inside | Try this |
|---|---|---|
| `natural_earth/ne_110m_populated_places.geojson` | 243 world cities | **Field** → `POP_MAX`, Z → A |
| `natural_earth/ne_110m_admin_0_countries.geojson` | 177 countries | **Size** → Area, Largest first |
| `natural_earth/ne_110m_rivers_lake_centerlines.geojson` | World rivers | **Size** → Length, Largest first |
| `qgis_training/srtm_41_19.tif` | Real elevation raster | **Advanced** → *Raster value at point* |

Natural Earth is public domain. The SRTM file is from the QGIS Training Data (CC-BY-SA).

---

## One-click recipes — `recipes/`

Load from **Settings → Open JSON…** (desktop) or paste into QGIS **Processing ▸ SORT ▸ Sort features**.

| Recipe | Layer |
|---|---|
| `01_simple_points_east_north.json` | `points_simple` |
| `02_map_sheets_grid_zigzag.json` | `rotated_map_sheets` |
| `03_parcels_by_block.json` | `parcels` |
| `04_survey_points_visit_tour.json` | `survey_points_3d` |

---

## Rebuild

```bash
.venv-desktop/Scripts/python.exe scripts/build_sample_data.py      # data + recipes
.venv-desktop/Scripts/python.exe scripts/render_sample_visuals.py  # images in docs/assets/img
```
