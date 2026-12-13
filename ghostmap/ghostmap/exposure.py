"""Score how exposed a route is to mapped cameras.

A camera "sees" the route if
  * the route passes within `read_range_m` of it, and
  * either its facing direction is unknown, or the closest route point lies
    inside its field of view (±fov/2 around any mapped direction).

ALPR read range: vendors and agencies quote roughly 10-30 m for a reliable
plate read per lane (Flock markets up to ~100 ft / 30 m); we default to 75 m / 70 deg, the
same zone FlockHopper and the Blindspot route planner use, to absorb mapping
error in OSM node placement and keep scores comparable.  Tune with --range.
"""
from __future__ import annotations

from dataclasses import dataclass, field

from .geo import GridIndex, angle_diff, bbox_of, bearing, point_segment, polyline_length
from .model import latlon

DEFAULT_RANGE = {"alpr": 75.0, "camera": 40.0, "gunshot": 0.0, "other": 30.0}
DEFAULT_FOV = 70.0  # FlockHopper / Blindspot default cone; DeFlock draws 50


@dataclass
class Hit:
    camera: dict
    distance_m: float
    along_m: float
    closest: tuple[float, float]
    direction_known: bool


@dataclass
class Report:
    length_m: float
    hits: list[Hit] = field(default_factory=list)

    def counts(self) -> dict[str, int]:
        c: dict[str, int] = {}
        for h in self.hits:
            k = h.camera["properties"]["kind"]
            c[k] = c.get(k, 0) + 1
        return c

    def per_10km(self) -> float:
        alpr = sum(1 for h in self.hits if h.camera["properties"]["kind"] == "alpr")
        return alpr / max(self.length_m / 10_000, 1e-9)

    def to_dict(self) -> dict:
        return {
            "length_km": round(self.length_m / 1000, 3),
            "counts": self.counts(),
            "alpr_per_10km": round(self.per_10km(), 2),
            "hits": [
                {
                    "id": h.camera["properties"]["id"],
                    "kind": h.camera["properties"]["kind"],
                    "vendor": h.camera["properties"].get("vendor"),
                    "distance_m": round(h.distance_m, 1),
                    "along_km": round(h.along_m / 1000, 3),
                    "lat": h.closest[0],
                    "lon": h.closest[1],
                    "direction_known": h.direction_known,
                }
                for h in self.hits
            ],
        }


def score(route, cameras: list[dict], *, ranges=None, fov=DEFAULT_FOV, kinds=("alpr", "camera")) -> Report:
    ranges = {**DEFAULT_RANGE, **(ranges or {})}
    maxr = max(ranges.get(k, 0) for k in kinds) if kinds else 0
    s, w, n, e = bbox_of(route, pad_m=maxr + 10)
    idx = GridIndex()
    for f in cameras:
        p = latlon(f)
        if f["properties"]["kind"] in kinds and s <= p[0] <= n and w <= p[1] <= e:
            idx.add(p, f)

    # cumulative distance at each vertex
    cum = [0.0]
    for i in range(len(route) - 1):
        cum.append(cum[-1] + polyline_length(route[i:i + 2]))

    best: dict[str, Hit] = {}
    for i in range(len(route) - 1):
        a, b = route[i], route[i + 1]
        seglen = cum[i + 1] - cum[i]
        mid = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
        for p, cam in idx.near(mid, maxr + seglen / 2 + 5):
            props = cam["properties"]
            rng = ranges.get(props["kind"], 0)
            d, c, t = point_segment(p, a, b)
            if d > rng:
                continue
            dirs = props.get("directions") or []
            if dirs and d > 3:  # right under the camera always counts
                look = bearing(p, c)
                if min(angle_diff(look, x) for x in dirs) > fov / 2:
                    continue
            cid = props["id"]
            if cid not in best or d < best[cid].distance_m:
                best[cid] = Hit(cam, d, cum[i] + t * seglen, c, bool(dirs))
    hits = sorted(best.values(), key=lambda h: h.along_m)
    return Report(length_m=cum[-1], hits=hits)
