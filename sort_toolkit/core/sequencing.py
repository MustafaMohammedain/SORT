# -*- coding: utf-8 -*-
"""Set-based spatial orders (pure Python).

These keys depend on the whole set of points being sorted (one partition),
not on one feature alone: reading order / serpentine, nearest-neighbour
chain, angle around a centre, distance from an extent corner.

All functions take a list of (x, y) tuples (or None for features without a
usable point) and return a list of keys of the same length (None stays None).
"""

import math
import time

CORNERS = ("TL", "TR", "BL", "BR")


# ----------------------------------------------------------------------------
# helpers
# ----------------------------------------------------------------------------

def _valid(points):
    return [i for i, p in enumerate(points) if p is not None]


def _extent(points, idx):
    xs = [points[i][0] for i in idx]
    ys = [points[i][1] for i in idx]
    return min(xs), min(ys), max(xs), max(ys)


def _corner_xy(extent, corner):
    xmin, ymin, xmax, ymax = extent
    x = xmin if corner[1] == "L" else xmax
    y = ymax if corner[0] == "T" else ymin
    return x, y


def project_on_azimuth(x, y, azimuth_deg):
    """Signed position of (x, y) along a direction given as an azimuth
    (degrees clockwise from north). 90 = west->east, 0 = south->north."""
    a = math.radians(azimuth_deg)
    return x * math.sin(a) + y * math.cos(a)


def azimuth_deg(dx, dy):
    """Azimuth of a vector in degrees, clockwise from north, in [0, 360)."""
    return math.degrees(math.atan2(dx, dy)) % 360.0


# ----------------------------------------------------------------------------
# reading order / serpentine
# ----------------------------------------------------------------------------

def auto_band_tolerance(sorted_values):
    """Estimate the gap that separates rows (or columns).

    Within a row, consecutive values differ by small jitter; between rows
    they jump by about the row spacing. We look for the biggest ratio between
    consecutive sorted positive gaps and put the threshold at the geometric
    mean of the two gaps around that jump. Without a clear jump (ratio < 3)
    the data have no row structure, so each distinct value becomes its own
    band (pure sort by band axis, then cross axis).
    """
    v = sorted_values
    if len(v) < 2:
        return 0.0
    extent = v[-1] - v[0]
    eps = abs(extent) * 1e-9
    gaps = sorted(b - a for a, b in zip(v, v[1:]) if (b - a) > eps)
    if not gaps:
        return 0.0
    if len(gaps) == 1:
        return gaps[0] / 2.0
    best_ratio, best_i = 0.0, 0
    for i in range(len(gaps) - 1):
        ratio = gaps[i + 1] / gaps[i]
        if ratio > best_ratio:
            best_ratio, best_i = ratio, i
    if best_ratio >= 3.0:
        return math.sqrt(gaps[best_i] * gaps[best_i + 1])
    return gaps[0] / 2.0


def reading_order_keys(points, axis="rows", start_corner="TL", rotation=0.0,
                       serpentine=False, tolerance=None):
    """Rank points in reading order.

    axis        'rows' (bands stacked vertically, read across) or 'columns'
    start_corner TL, TR, BL or BR: where the first feature is
    rotation    grid rotation in degrees, counter-clockwise from the map axes;
                points are un-rotated about their centre before banding
    serpentine  alternate the reading direction in every other band
                (boustrophedon)
    tolerance   max gap between consecutive band coordinates inside one band;
                None or <= 0 = automatic (see auto_band_tolerance)

    Returns (keys, bands): keys = rank per point, bands = band index per point.
    """
    if axis not in ("rows", "columns"):
        raise ValueError("axis must be 'rows' or 'columns'")
    if start_corner not in CORNERS:
        raise ValueError("start_corner must be one of %s" % (CORNERS,))
    idx = _valid(points)
    keys = [None] * len(points)
    bands_out = [None] * len(points)
    if not idx:
        return keys, bands_out

    # un-rotate about the centre of the points
    cx = sum(points[i][0] for i in idx) / len(idx)
    cy = sum(points[i][1] for i in idx) / len(idx)
    a = math.radians(-(rotation or 0.0))
    ca, sa = math.cos(a), math.sin(a)
    local = {}
    for i in idx:
        dx, dy = points[i][0] - cx, points[i][1] - cy
        local[i] = (dx * ca - dy * sa, dx * sa + dy * ca)

    top = start_corner[0] == "T"
    left = start_corner[1] == "L"
    if axis == "rows":
        band_sign = -1.0 if top else 1.0      # top first -> y descending
        cross_sign = 1.0 if left else -1.0    # left first -> x ascending
        band_of = lambda p: band_sign * p[1]  # noqa: E731
        cross_of = lambda p: cross_sign * p[0]  # noqa: E731
    else:
        band_sign = 1.0 if left else -1.0
        cross_sign = -1.0 if top else 1.0
        band_of = lambda p: band_sign * p[0]  # noqa: E731
        cross_of = lambda p: cross_sign * p[1]  # noqa: E731

    by_band = sorted(idx, key=lambda i: (band_of(local[i]), cross_of(local[i]), i))
    band_values = [band_of(local[i]) for i in by_band]
    tol = tolerance if (tolerance is not None and tolerance > 0) else auto_band_tolerance(band_values)

    bands = []
    current = [by_band[0]]
    for prev_val, i, val in zip(band_values, by_band[1:], band_values[1:]):
        if val - prev_val > tol:
            bands.append(current)
            current = [i]
        else:
            current.append(i)
    bands.append(current)

    rank = 0
    for b, members in enumerate(bands):
        rev = serpentine and (b % 2 == 1)
        members.sort(key=lambda i: (cross_of(local[i]), i), reverse=rev)
        for i in members:
            keys[i] = rank
            bands_out[i] = b
            rank += 1
    return keys, bands_out


# ----------------------------------------------------------------------------
# nearest-neighbour chain (+ 2-opt)
# ----------------------------------------------------------------------------

def _dist(p, q):
    return math.hypot(p[0] - q[0], p[1] - q[1])


class _Grid:
    """Uniform grid of point indices for nearest-neighbour search."""

    def __init__(self, points, members):
        xs = [points[i][0] for i in members]
        ys = [points[i][1] for i in members]
        self.xmin, self.ymin = min(xs), min(ys)
        span = max(max(xs) - self.xmin, max(ys) - self.ymin)
        n = len(members)
        self.cell = (span / max(1.0, math.sqrt(n))) or 1.0
        self.nx = int((max(xs) - self.xmin) / self.cell) + 1
        self.ny = int((max(ys) - self.ymin) / self.cell) + 1
        self.cells = {}
        self.points = points
        self.count = 0
        for i in members:
            self.cells.setdefault(self._cell_of(points[i]), set()).add(i)
            self.count += 1
        self.built_with = n

    def _cell_of(self, p):
        return (int((p[0] - self.xmin) / self.cell), int((p[1] - self.ymin) / self.cell))

    def remove(self, i):
        c = self._cell_of(self.points[i])
        bucket = self.cells.get(c)
        if bucket is not None:
            bucket.discard(i)
            if not bucket:
                del self.cells[c]
        self.count -= 1

    def nearest(self, p):
        cx, cy = self._cell_of(p)
        best, best_d = None, float("inf")
        # the query point may lie outside the grid (after a rebuild)
        max_ring = (max(abs(cx), abs(cy), abs(cx - self.nx), abs(cy - self.ny))
                    + max(self.nx, self.ny) + 1)
        ring = 0
        while ring <= max_ring:
            # every unscanned point is at least (ring - 1) * cell away
            if best is not None and best_d <= (ring - 1) * self.cell:
                break
            for gx in range(cx - ring, cx + ring + 1):
                for gy in (range(cy - ring, cy + ring + 1)
                           if gx in (cx - ring, cx + ring) else (cy - ring, cy + ring)):
                    bucket = self.cells.get((gx, gy))
                    if not bucket:
                        continue
                    for j in bucket:
                        d = _dist(p, self.points[j])
                        if d < best_d or (d == best_d and best is not None and j < best):
                            best, best_d = j, d
            ring += 1
        return best


def _start_index(points, idx, start, start_point):
    if start == "point" and start_point is not None:
        target = start_point
    else:
        corner = start if start in CORNERS else "TL"
        target = _corner_xy(_extent(points, idx), corner)
    return min(idx, key=lambda i: (_dist(points[i], target), i))


def path_length(points, path):
    return sum(_dist(points[a], points[b]) for a, b in zip(path, path[1:]))


def two_opt_open(points, path, time_budget=2.0):
    """Improve an open path with fixed start by 2-opt moves.

    Stops when no move improves the path or the time budget (seconds) is
    used up. The returned path is never longer than the input.
    """
    n = len(path)
    if n < 4 or time_budget <= 0:
        return path
    path = list(path)
    deadline = time.monotonic() + time_budget
    improved = True
    while improved:
        improved = False
        for i in range(n - 2):
            if time.monotonic() > deadline:
                return path
            a = points[path[i]]
            b = points[path[i + 1]]
            d_ab = _dist(a, b)
            for j in range(i + 2, n):
                c = points[path[j]]
                if j == n - 1:
                    delta = _dist(a, c) - d_ab
                else:
                    e = points[path[j + 1]]
                    delta = _dist(a, c) + _dist(b, e) - d_ab - _dist(c, e)
                if delta < -1e-9:
                    path[i + 1:j + 1] = path[i + 1:j + 1][::-1]
                    b = points[path[i + 1]]
                    d_ab = _dist(a, b)
                    improved = True
    return path


def nn_chain_keys(points, start="TL", start_point=None, two_opt=True, time_budget=2.0):
    """Order points as a greedy nearest-neighbour path, optionally improved by
    2-opt. Euclidean distance in the units of the coordinates.

    start: 'TL', 'TR', 'BL', 'BR' (point nearest that extent corner) or
           'point' (point nearest start_point)
    Returns (keys, path_length).
    """
    idx = _valid(points)
    keys = [None] * len(points)
    if not idx:
        return keys, 0.0
    first = _start_index(points, idx, start, start_point)
    grid = _Grid(points, idx)
    grid.remove(first)
    path = [first]
    current = first
    remaining = len(idx) - 1
    while remaining:
        # rebuild a coarser grid when most points are gone, so searches stay short
        if grid.count < grid.built_with / 4 and grid.count > 16:
            members = [j for bucket in grid.cells.values() for j in bucket]
            grid = _Grid(points, members)
        nxt = grid.nearest(points[current])
        grid.remove(nxt)
        path.append(nxt)
        current = nxt
        remaining -= 1
    if two_opt:
        path = two_opt_open(points, path, time_budget)
    for rank, i in enumerate(path):
        keys[i] = rank
    return keys, path_length(points, path)


# ----------------------------------------------------------------------------
# angle and corner distance
# ----------------------------------------------------------------------------

def angle_keys(points, center=None, start_azimuth=0.0, clockwise=True):
    """Angle of each point around a centre, measured from start_azimuth
    (degrees clockwise from north), clockwise or counter-clockwise.
    center None = mean of the points."""
    idx = _valid(points)
    keys = [None] * len(points)
    if not idx:
        return keys
    if center is None:
        center = (sum(points[i][0] for i in idx) / len(idx),
                  sum(points[i][1] for i in idx) / len(idx))
    for i in idx:
        az = azimuth_deg(points[i][0] - center[0], points[i][1] - center[1])
        rel = (az - start_azimuth) % 360.0
        keys[i] = rel if clockwise else (360.0 - rel) % 360.0
    return keys


def corner_distance_keys(points, corner="TL"):
    idx = _valid(points)
    keys = [None] * len(points)
    if not idx:
        return keys
    target = _corner_xy(_extent(points, idx), corner)
    for i in idx:
        keys[i] = _dist(points[i], target)
    return keys
