"""Small, dependency-free geodesy helpers.

Distances use a local equirectangular projection, which is accurate to well
under a metre at the scales we care about (a camera within ~1 km of a route).
"""
from __future__ import annotations

import math
from typing import Iterable, Sequence

EARTH_R = 6_371_008.8  # mean Earth radius, metres

LatLon = tuple[float, float]


def haversine(a: LatLon, b: LatLon) -> float:
    lat1, lon1 = map(math.radians, a)
    lat2, lon2 = map(math.radians, b)
    dlat, dlon = lat2 - lat1, lon2 - lon1
    h = math.sin(dlat / 2) ** 2 + math.cos(lat1) * math.cos(lat2) * math.sin(dlon / 2) ** 2
    return 2 * EARTH_R * math.asin(math.sqrt(h))


def bearing(a: LatLon, b: LatLon) -> float:
    """Initial bearing from a to b, degrees clockwise from north, 0..360."""
    lat1, lon1 = map(math.radians, a)
    lat2, lon2 = map(math.radians, b)
    dlon = lon2 - lon1
    x = math.sin(dlon) * math.cos(lat2)
    y = math.cos(lat1) * math.sin(lat2) - math.sin(lat1) * math.cos(lat2) * math.cos(dlon)
    return (math.degrees(math.atan2(x, y)) + 360) % 360


def angle_diff(a: float, b: float) -> float:
    """Smallest absolute difference between two bearings, 0..180."""
    d = abs(a - b) % 360
    return 360 - d if d > 180 else d


def _project(origin: LatLon, p: LatLon) -> tuple[float, float]:
    """Project p to metres (x east, y north) around origin."""
    lat0 = math.radians(origin[0])
    x = math.radians(p[1] - origin[1]) * EARTH_R * math.cos(lat0)
    y = math.radians(p[0] - origin[0]) * EARTH_R
    return x, y


def _unproject(origin: LatLon, x: float, y: float) -> LatLon:
    lat0 = math.radians(origin[0])
    lat = origin[0] + math.degrees(y / EARTH_R)
    lon = origin[1] + math.degrees(x / (EARTH_R * math.cos(lat0)))
    return lat, lon


def point_segment(p: LatLon, a: LatLon, b: LatLon) -> tuple[float, LatLon, float]:
    """Distance (m) from p to segment ab, the closest point, and t in [0,1]."""
    ax, ay = _project(p, a)
    bx, by = _project(p, b)
    dx, dy = bx - ax, by - ay
    seg2 = dx * dx + dy * dy
    t = 0.0 if seg2 == 0 else max(0.0, min(1.0, -(ax * dx + ay * dy) / seg2))
    cx, cy = ax + t * dx, ay + t * dy
    return math.hypot(cx, cy), _unproject(p, cx, cy), t


def bbox_of(points: Iterable[LatLon], pad_m: float = 0.0) -> tuple[float, float, float, float]:
    """(south, west, north, east) of points, padded by pad_m metres."""
    pts = list(points)
    if not pts:
        raise ValueError("no points")
    s = min(p[0] for p in pts)
    n = max(p[0] for p in pts)
    w = min(p[1] for p in pts)
    e = max(p[1] for p in pts)
    dlat = math.degrees(pad_m / EARTH_R)
    mid = math.radians((s + n) / 2)
    dlon = math.degrees(pad_m / (EARTH_R * max(math.cos(mid), 1e-6)))
    return s - dlat, w - dlon, n + dlat, e + dlon


def square_around(p: LatLon, half_m: float) -> list[LatLon]:
    """Closed square polygon (lat, lon) centred on p, half-width half_m metres."""
    corners = [(-half_m, -half_m), (half_m, -half_m), (half_m, half_m), (-half_m, half_m), (-half_m, -half_m)]
    return [_unproject(p, x, y) for x, y in corners]


def polyline_length(line: Sequence[LatLon]) -> float:
    return sum(haversine(line[i], line[i + 1]) for i in range(len(line) - 1))


class GridIndex:
    """Coarse lat/lon grid for fast 'what is near this point' lookups."""

    def __init__(self, cell_deg: float = 0.01):
        self.cell = cell_deg
        self.cells: dict[tuple[int, int], list] = {}

    def _key(self, p: LatLon) -> tuple[int, int]:
        return int(math.floor(p[0] / self.cell)), int(math.floor(p[1] / self.cell))

    def add(self, p: LatLon, item) -> None:
        self.cells.setdefault(self._key(p), []).append((p, item))

    def near(self, p: LatLon, radius_m: float):
        # cell size in metres (lon cells shrink with latitude; be generous)
        cell_m = self.cell * 111_000 * max(math.cos(math.radians(p[0])), 0.2)
        r = int(math.ceil(radius_m / cell_m)) + 1
        ki, kj = self._key(p)
        for i in range(ki - r, ki + r + 1):
            for j in range(kj - r, kj + r + 1):
                for q, item in self.cells.get((i, j), ()):
                    if haversine(p, q) <= radius_m:
                        yield q, item
