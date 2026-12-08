# -*- coding: utf-8 -*-
"""Catalogue of SORT criteria (pure metadata, no QGIS imports).

Each criterion produces one sort key per feature. "Set-based" criteria are
computed from all points of a partition at once (curves, reading order,
nearest-neighbour chain, angle, corner distance).

Labels are English source strings; the GUI translates them with
QCoreApplication.translate("SORT", label).
"""

from collections import OrderedDict

POINT_MODES = [
    ("centroid", "Centroid (area/length weighted)"),
    ("vertex_mean", "Mean of vertices"),
    ("point_on_surface", "Point on surface"),
    ("pole", "Pole of inaccessibility"),
    ("bbox_center", "Bounding box centre"),
    ("first_vertex", "First vertex"),
    ("last_vertex", "Last vertex"),
    ("midpoint", "Line midpoint (half length)"),
]

CORNER_OPTIONS = [("TL", "Top-left"), ("TR", "Top-right"),
                  ("BL", "Bottom-left"), ("BR", "Bottom-right")]

GEODESIC_OPTIONS = [("auto", "Auto (ellipsoidal on geographic CRS)"),
                    ("always", "Always ellipsoidal"),
                    ("never", "Never (planar, CRS units)")]

MEASURES = [
    ("area", "Area"),
    ("perimeter", "Perimeter"),
    ("length", "Length"),
    ("vertex_count", "Vertex count"),
    ("part_count", "Part count"),
    ("ring_count", "Ring count"),
    ("hole_count", "Hole count"),
    ("bbox_width", "Bounding box width"),
    ("bbox_height", "Bounding box height"),
    ("bbox_area", "Bounding box area"),
    ("xmin", "Bounding box X min"),
    ("ymin", "Bounding box Y min"),
    ("xmax", "Bounding box X max"),
    ("ymax", "Bounding box Y max"),
    ("compactness", "Compactness (4πA/P²)"),
    ("orientation", "Orientation (azimuth, degrees)"),
    ("sinuosity", "Sinuosity (length / straight distance)"),
    ("zmin", "Z min"),
    ("zmax", "Z max"),
    ("zmean", "Z mean"),
]

FAMILIES = [
    ("attribute", "Attribute & expression"),
    ("row", "Row & identity"),
    ("coordinate", "Coordinates"),
    ("measure", "Geometry measures"),
    ("reference", "Relative to a reference"),
    ("spatial", "Spatial orders"),
    ("raster", "Raster"),
]


def _p(name, ptype, label, default=None, **extra):
    d = {"name": name, "type": ptype, "label": label, "default": default}
    d.update(extra)
    return d


_POINT = _p("point_mode", "enum", "Representative point", "centroid", options=POINT_MODES)

CRITERIA = OrderedDict()


def _add(key, family, label, params, needs_geometry=False, set_based=False,
         text_capable=False, help_text=""):
    CRITERIA[key] = {
        "key": key, "family": family, "label": label, "params": params,
        "needs_geometry": needs_geometry, "set_based": set_based,
        "text_capable": text_capable, "help": help_text,
    }


# --- attribute & expression -------------------------------------------------
_add("attribute", "attribute", "Field value",
     [_p("field", "field", "Field", "")], text_capable=True)
_add("expression", "attribute", "Expression",
     [_p("expression", "expression", "Expression", "")], text_capable=True,
     help_text="Any QGIS expression, as in the Field Calculator.")
_add("category", "attribute", "Custom category order",
     [_p("expression", "expression", "Field or expression", ""),
      _p("values", "text_list", "Values in order (one per line)", []),
      _p("unlisted", "enum", "Values not in the list", "last",
         options=[("last", "Put last"), ("first", "Put first")])],
     text_capable=True,
     help_text="Features follow the order of the listed values.")
_add("text_length", "attribute", "Text length",
     [_p("field", "field", "Field", "")])

# --- row & identity ---------------------------------------------------------
_add("provider_order", "row", "Original row order", [])
_add("fid", "row", "Feature ID", [])
_add("random", "row", "Random (seeded)", [_p("seed", "int", "Seed", 1, minimum=0, maximum=2147483647)])

# --- coordinates --------------------------------------------------------------
_add("coordinate", "coordinate", "Coordinate (X/E, Y/N, Z, M)",
     [_POINT,
      _p("axis", "enum", "Axis", "x",
         options=[("x", "X / Easting"), ("y", "Y / Northing"), ("z", "Z"), ("m", "M")]),
      _p("crs", "crs", "Coordinates in CRS (empty = layer CRS)", "")],
     needs_geometry=True,
     help_text="Z and M of non-vertex points are the mean of the vertex values.")
_add("azimuth_projection", "coordinate", "Position along a direction",
     [_POINT, _p("azimuth", "float", "Direction azimuth (° clockwise from north)", 90.0,
                 minimum=0.0, maximum=360.0)],
     needs_geometry=True,
     help_text="90° sorts west→east, 0° south→north, 45° south-west→north-east.")

# --- geometry measures --------------------------------------------------------
_add("measure", "measure", "Geometry measure",
     [_p("measure", "enum", "Measure", "area", options=MEASURES),
      _p("geodesic", "enum", "Measurement", "auto", options=GEODESIC_OPTIONS)],
     needs_geometry=True)

# --- relative to a reference --------------------------------------------------
_add("distance_point", "reference", "Distance to a point",
     [_POINT, _p("point", "point", "Reference point", None),
      _p("point_crs", "crs", "Reference point CRS (empty = layer CRS)", ""),
      _p("geodesic", "enum", "Measurement", "auto", options=GEODESIC_OPTIONS)],
     needs_geometry=True)
_add("distance_layer", "reference", "Distance to nearest feature of a layer",
     [_p("layer", "vector_layer", "Reference layer", ""),
      _p("geodesic", "enum", "Measurement", "auto", options=GEODESIC_OPTIONS)],
     needs_geometry=True)
_add("chainage", "reference", "Chainage along a line",
     [_POINT, _p("layer", "line_layer", "Reference line layer", "")],
     needs_geometry=True,
     help_text="Position of the closest point on the (merged) reference line, in CRS units.")
_add("offset", "reference", "Offset from a line (signed)",
     [_POINT, _p("layer", "line_layer", "Reference line layer", ""),
      _p("absolute", "bool", "Ignore side (absolute distance)", False)],
     needs_geometry=True,
     help_text="Left of the line is negative, right is positive (line direction).")
_add("angle", "reference", "Angle around a centre",
     [_POINT, _p("center", "point", "Centre (empty = centre of the features)", None),
      _p("start_azimuth", "float", "Start azimuth (°)", 0.0, minimum=0.0, maximum=360.0),
      _p("direction", "enum", "Direction", "clockwise",
         options=[("clockwise", "Clockwise"), ("counterclockwise", "Counter-clockwise")])],
     needs_geometry=True, set_based=True)
_add("corner_distance", "reference", "Distance from an extent corner",
     [_POINT, _p("corner", "enum", "Corner", "TL", options=CORNER_OPTIONS)],
     needs_geometry=True, set_based=True)

# --- spatial orders ---------------------------------------------------------
_add("reading_order", "spatial", "Reading order / serpentine",
     [_POINT,
      _p("axis", "enum", "Bands", "rows", options=[("rows", "Rows"), ("columns", "Columns")]),
      _p("start_corner", "enum", "Start corner", "TL", options=CORNER_OPTIONS),
      _p("serpentine", "bool", "Serpentine (alternate direction)", False),
      _p("rotation", "float", "Grid rotation (° counter-clockwise)", 0.0,
         minimum=-180.0, maximum=180.0),
      _p("tolerance", "float", "Band tolerance (0 = automatic)", 0.0, minimum=0.0)],
     needs_geometry=True, set_based=True,
     help_text="Groups features into rows (or columns) and reads them like text.")
_add("hilbert", "spatial", "Hilbert curve",
     [_POINT, _p("order", "int", "Curve order (grid 2^n)", 16, minimum=1, maximum=31)],
     needs_geometry=True, set_based=True)
_add("morton", "spatial", "Z-order (Morton) curve",
     [_POINT, _p("order", "int", "Curve order (grid 2^n)", 16, minimum=1, maximum=31)],
     needs_geometry=True, set_based=True)
_add("nn_chain", "spatial", "Nearest-neighbour path",
     [_POINT,
      _p("start", "enum", "Start", "TL",
         options=CORNER_OPTIONS + [("point", "Nearest to a point")]),
      _p("start_point", "point", "Start point", None),
      _p("two_opt", "bool", "Improve with 2-opt", True),
      _p("time_budget", "float", "2-opt time limit (s)", 3.0, minimum=0.0, maximum=600.0)],
     needs_geometry=True, set_based=True,
     help_text="Greedy Euclidean path, not a road route.")

# --- raster --------------------------------------------------------------------
_add("raster", "raster", "Raster value at point",
     [_POINT, _p("layer", "raster_layer", "Raster layer", ""),
      _p("band", "int", "Band", 1, minimum=1, maximum=10000)],
     needs_geometry=True)

TEXT_MODE_OPTIONS = [("natural", "Natural (a2 before a10)"),
                     ("locale", "Language rules (locale)"),
                     ("nocase", "Ignore case and accents"),
                     ("binary", "Exact (code point)")]

RANK_MODES = [("row", "Row number (1,2,3,4)"),
              ("competition", "Rank (1,2,2,4)"),
              ("dense", "Dense rank (1,2,2,3)")]

PARTITION_ORDERS = [("key_asc", "Group value ascending"),
                    ("key_desc", "Group value descending"),
                    ("size_desc", "Largest group first"),
                    ("size_asc", "Smallest group first"),
                    ("first_seen", "Order of first appearance")]


def criterion(key):
    try:
        return CRITERIA[key]
    except KeyError:
        raise ValueError("Unknown criterion: %s" % key)


def default_params(key):
    return {p["name"]: _copy(p["default"]) for p in criterion(key)["params"]}


def _copy(v):
    if isinstance(v, list):
        return list(v)
    if isinstance(v, dict):
        return dict(v)
    return v


def option_values(param):
    return [o[0] for o in param.get("options", [])]
