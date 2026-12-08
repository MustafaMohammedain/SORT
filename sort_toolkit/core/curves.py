# -*- coding: utf-8 -*-
"""Space-filling curve indices (pure Python).

Points are normalised onto a 2^order x 2^order grid over their own extent
(the extent of the partition being sorted), then mapped to a 1-D index.
Nearby points get nearby indices, so the order follows space.
"""


def _normalise(points, order):
    """Map (x, y) points to integer grid cells; None points stay None."""
    valid = [p for p in points if p is not None]
    if not valid:
        return [None] * len(points)
    xs = [p[0] for p in valid]
    ys = [p[1] for p in valid]
    xmin, xmax, ymin, ymax = min(xs), max(xs), min(ys), max(ys)
    # square extent keeps the curve isotropic
    span = max(xmax - xmin, ymax - ymin) or 1.0
    cells = (1 << order) - 1
    out = []
    for p in points:
        if p is None:
            out.append(None)
            continue
        gx = int(round((p[0] - xmin) / span * cells))
        gy = int(round((p[1] - ymin) / span * cells))
        out.append((min(max(gx, 0), cells), min(max(gy, 0), cells)))
    return out


def hilbert_d(order, x, y):
    """Distance along a Hilbert curve of the given order for grid cell (x, y)."""
    n = 1 << order
    d = 0
    s = n >> 1
    while s > 0:
        rx = 1 if (x & s) > 0 else 0
        ry = 1 if (y & s) > 0 else 0
        d += s * s * ((3 * rx) ^ ry)
        # rotate the quadrant (same as the reference xy2d algorithm)
        if ry == 0:
            if rx == 1:
                x = n - 1 - x
                y = n - 1 - y
            x, y = y, x
        s >>= 1
    return d


def morton_d(order, x, y):
    """Z-order (Morton) index: interleave the bits of x and y."""
    d = 0
    for bit in range(order):
        d |= ((x >> bit) & 1) << (2 * bit)
        d |= ((y >> bit) & 1) << (2 * bit + 1)
    return d


def hilbert_keys(points, order=16):
    cells = _normalise(points, order)
    return [None if c is None else hilbert_d(order, c[0], c[1]) for c in cells]


def morton_keys(points, order=16):
    cells = _normalise(points, order)
    return [None if c is None else morton_d(order, c[0], c[1]) for c in cells]
