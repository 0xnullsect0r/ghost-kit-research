"""Export cameras as routing-engine avoid inputs.

Shared contract with route-planner: given the Ghost Kit camera GeoJSON,
produce whichever of these the engine needs.

* Valhalla:     costing request fragment with `exclude_locations` (snaps to
                the nearest edge and removes it) or `exclude_polygons`.
* GraphHopper:  custom_model with an `areas` FeatureCollection and a
                priority multiplier for edges inside them (0 = forbid,
                0.1 = strongly avoid).  Needs `ch.disable=true` / flex mode.
* BRouter:      nogos string "lon,lat,radius|..." for the `nogos` URL param.
* OSRM:         no native avoid-by-area; use exposure scoring on
                alternatives instead (see exposure.py).
"""
from __future__ import annotations

from .geo import square_around
from .model import latlon


def _sel(cameras, kinds):
    return [f for f in cameras if f["properties"]["kind"] in kinds]


def valhalla(cameras, *, kinds=("alpr",), radius_m=30.0, mode="polygons") -> dict:
    cams = _sel(cameras, kinds)
    if mode == "locations":
        return {"exclude_locations": [{"lat": latlon(f)[0], "lon": latlon(f)[1]} for f in cams]}
    polys = []
    for f in cams:
        ring = square_around(latlon(f), radius_m)
        polys.append([[lon, lat] for lat, lon in ring])
    return {"exclude_polygons": polys}


def graphhopper(cameras, *, kinds=("alpr",), radius_m=30.0, multiply_by=0.05) -> dict:
    feats = []
    for i, f in enumerate(_sel(cameras, kinds)):
        ring = square_around(latlon(f), radius_m)
        feats.append({
            "type": "Feature",
            "id": f"cam{i}",
            "properties": {"ghostkit_id": f["properties"]["id"]},
            "geometry": {"type": "Polygon", "coordinates": [[[lon, lat] for lat, lon in ring]]},
        })
    if not feats:
        return {"custom_model": {"priority": [], "areas": {"type": "FeatureCollection", "features": []}}}
    cond = " || ".join(f"in_{f['id']}" for f in feats)
    return {
        "custom_model": {
            "priority": [{"if": cond, "multiply_by": str(multiply_by)}],
            "areas": {"type": "FeatureCollection", "features": feats},
        }
    }


def brouter(cameras, *, kinds=("alpr",), radius_m=30.0) -> str:
    return "|".join(f"{latlon(f)[1]:.6f},{latlon(f)[0]:.6f},{int(radius_m)}" for f in _sel(cameras, kinds))
