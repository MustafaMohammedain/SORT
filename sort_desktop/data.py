# -*- coding: utf-8 -*-
"""Reading vector and raster data for SORT Desktop (GDAL through pyogrio/rasterio)."""

import datetime
import math
import os
import warnings

import numpy as np
import pandas as pd

VECTOR_FILTER = ("Vector files (*.gpkg *.shp *.geojson *.json *.fgb *.gml *.kml *.sqlite "
                 "*.tab *.mif *.csv *.gpx);;GeoPackage (*.gpkg);;Shapefile (*.shp);;"
                 "GeoJSON (*.geojson *.json);;FlatGeobuf (*.fgb);;CSV (*.csv);;All files (*)")
RASTER_FILTER = "Rasters (*.tif *.tiff *.img *.vrt *.asc *.jp2);;All files (*)"


class DataError(Exception):
    pass


def list_layers(path):
    """[(name, geometry type text)] for a vector dataset."""
    import pyogrio
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        try:
            return [(str(n), str(t)) for n, t in pyogrio.list_layers(path)]
        except Exception as e:  # noqa: BLE001 - pyogrio raises several types
            raise DataError("Cannot open %s: %s" % (os.path.basename(path), e))


def make_ref(path, layer=None):
    """QGIS-style source string: path or path|layername=name."""
    return "%s|layername=%s" % (path, layer) if layer else path


def parse_ref(ref):
    """(path, layer or None) from 'path|layername=name'."""
    if not ref:
        return "", None
    if "|layername=" in ref:
        path, layer = ref.split("|layername=", 1)
        return path, (layer.split("|", 1)[0] or None)
    return ref, None


def geometry_kind(geom):
    if geom is None:
        return "unknown"
    t = geom.geom_type
    if "Point" in t:
        return "point"
    if "LineString" in t or t == "LinearRing":
        return "line"
    if "Polygon" in t:
        return "polygon"
    if t == "GeometryCollection":
        kinds = {geometry_kind(g) for g in geom.geoms}
        for k in ("polygon", "line", "point"):
            if k in kinds:
                return k
    return "unknown"


def _kind_from_type(text):
    t = (text or "").lower()
    if "point" in t:
        return "point"
    if "line" in t:
        return "line"
    if "polygon" in t:
        return "polygon"
    return "unknown"


def py_value(v):
    """Plain Python value (None for NULL) from a pandas/numpy cell."""
    if v is None:
        return None
    if isinstance(v, (np.generic,)):
        v = v.item()
    if isinstance(v, float) and math.isnan(v):
        return None
    if v is pd.NaT:
        return None
    if isinstance(v, pd.Timestamp):
        return None if pd.isna(v) else v.to_pydatetime()
    if isinstance(v, np.datetime64):
        return None if np.isnat(v) else pd.Timestamp(v).to_pydatetime()
    if isinstance(v, (bytes, bytearray)):
        return bytes(v).hex()
    if isinstance(v, (int, float, str, bool, datetime.date, datetime.time)):
        return v
    try:
        if pd.isna(v):
            return None
    except (TypeError, ValueError):
        pass
    return str(v)


class VectorSource:
    """One vector layer read into memory.

    attributes: pandas DataFrame indexed by feature id (fid)
    geometries: list of shapely geometries (or None), same order
    """

    def __init__(self, path, layer, attributes, geometries, crs, geom_type_text, name, notes):
        self.path = path
        self.layer = layer
        self.attributes = attributes
        self.geometries = geometries
        self.crs = crs
        self.geom_type_text = geom_type_text
        self.kind = _kind_from_type(geom_type_text)
        self.name = name
        self.notes = notes
        self.fids = [py_value(f) for f in attributes.index]
        self.fields = [str(c) for c in attributes.columns]

    @property
    def ref(self):
        return make_ref(self.path, self.layer)

    def __len__(self):
        return len(self.fids)

    @property
    def has_geometry(self):
        return any(g is not None for g in self.geometries)

    def field_kind(self, name):
        dt = self.attributes[name].dtype
        if pd.api.types.is_bool_dtype(dt):
            return "bool"
        if pd.api.types.is_integer_dtype(dt):
            return "int"
        if pd.api.types.is_float_dtype(dt):
            return "real"
        if pd.api.types.is_datetime64_any_dtype(dt):
            return "date"
        return "text"

    def crs_label(self):
        if self.crs is None:
            return "no CRS"
        auth = self.crs.to_authority()
        if auth:
            return "%s:%s" % auth
        return self.crs.name

    def bounds(self):
        import shapely
        geoms = [g for g in self.geometries if g is not None and not g.is_empty]
        if not geoms:
            return None
        return tuple(shapely.total_bounds(np.array(geoms, dtype=object)))


def read_vector(path, layer=None):
    """Read a layer (all attributes + geometry). Raises DataError."""
    import pyogrio
    from pyproj import CRS

    if not path or not os.path.exists(path):
        raise DataError("File not found: %s" % path)
    notes = []
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        try:
            info = pyogrio.read_info(path, layer=layer)
            df = pyogrio.read_dataframe(path, layer=layer, fid_as_index=True)
        except Exception as e:  # noqa: BLE001
            raise DataError("Cannot read %s: %s" % (os.path.basename(path), e))
    for w in caught:
        msg = str(w.message)
        if "Measured (M)" in msg:
            notes.append("M values are not read (GDAL/pyogrio drops M); Z is kept.")
    geom_type = info.get("geometry_type") or ""
    crs = None
    if info.get("crs"):
        try:
            crs = CRS.from_user_input(info["crs"])
        except Exception:  # noqa: BLE001
            notes.append("Unknown CRS: %s" % info["crs"])
    if "geometry" in getattr(df, "columns", []) and hasattr(df, "geometry"):
        geoms = list(df.geometry.values)
        attrs = pd.DataFrame(df.drop(columns=df.geometry.name))
    else:
        geoms = [None] * len(df)
        attrs = pd.DataFrame(df)
    if attrs.index.name is None:
        attrs.index.name = "fid"
    name = layer or info.get("layer_name") or os.path.splitext(os.path.basename(path))[0]
    if not geom_type and any(g is not None for g in geoms):
        geom_type = geoms[0].geom_type if geoms[0] is not None else ""
    return VectorSource(path, layer, attrs, geoms, crs, geom_type, str(name), list(dict.fromkeys(notes)))


_cache = {}


def read_reference(ref):
    """Read a reference layer (cached by path, layer and file time)."""
    path, layer = parse_ref(ref)
    try:
        stamp = os.path.getmtime(path)
    except OSError:
        raise DataError("Reference file not found: %s" % path)
    key = (os.path.abspath(path), layer, stamp)
    if key not in _cache:
        if layer is None:
            layers = list_layers(path)
            if len(layers) > 1:
                layer = layers[0][0]
        _cache.clear()
        _cache[key] = read_vector(path, layer)
    return _cache[key]


class RasterSource:
    def __init__(self, path):
        import rasterio
        from pyproj import CRS
        if not path or not os.path.exists(path):
            raise DataError("Raster not found: %s" % path)
        try:
            self.ds = rasterio.open(path)
        except Exception as e:  # noqa: BLE001
            raise DataError("Cannot open raster %s: %s" % (os.path.basename(path), e))
        self.path = path
        self.count = self.ds.count
        self.crs = CRS.from_user_input(self.ds.crs.to_wkt()) if self.ds.crs else None

    def sample(self, xy, band):
        """Values at [(x, y)] in raster CRS; None for NoData / outside."""
        ds = self.ds
        nodata = ds.nodatavals[band - 1]
        out = []
        w, h = ds.width, ds.height
        inv = ~ds.transform
        arr = ds.read(band, masked=False)
        for x, y in xy:
            if x is None or y is None or not (math.isfinite(x) and math.isfinite(y)):
                out.append(None)
                continue
            col, row = inv * (x, y)
            c, r = int(math.floor(col)), int(math.floor(row))
            if c < 0 or r < 0 or c >= w or r >= h:
                out.append(None)
                continue
            v = arr[r, c].item()
            if (nodata is not None and v == nodata) or (isinstance(v, float) and math.isnan(v)):
                out.append(None)
            else:
                out.append(v)
        return out

    def close(self):
        self.ds.close()
