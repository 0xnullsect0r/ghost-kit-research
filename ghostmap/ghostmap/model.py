"""Ghost Kit camera schema (v1) and normalisation from OSM tags.

Every record is a GeoJSON Point Feature with these properties:

  id          stable id: "osm:node/123", "scan:<hash>", "manual:<hash>"
  kind        "alpr" | "gunshot" | "camera" | "other"
  vendor      normalised vendor slug ("flock", "motorola", "genetec", ...) or null
  directions  list of bearings in degrees the camera faces ([] = unknown)
  source      "osm" | "scan" | "manual" | other importer name
  confidence  0..1 (osm 0.9, manual 0.8, scan 0.3-0.6 depending on signature)
  operator    operator string if known
  observed    ISO date of last confirmation if known
  tags        raw source tags (kept for transparency)

route-planner and any other consumer should read only this schema.
"""
from __future__ import annotations

import hashlib
import re

SCHEMA_VERSION = 1

VENDOR_PATTERNS = [
    ("flock", r"flock"),
    ("motorola", r"motorola|vigilant"),
    ("genetec", r"genetec|autovu"),
    ("axon", r"axon"),
    ("rekor", r"rekor|openalpr"),
    ("leonardo", r"leonardo|elsag|selex"),
    ("neology", r"neology|pips"),
    ("drn", r"digital recognition|\bdrn\b"),
    ("shotspotter", r"shotspotter|soundthinking"),
    ("verkada", r"verkada"),
    ("ubiquiti", r"ubiquiti|unifi"),
]

VENDOR_WIKIDATA: dict[str, str] = {
    # Wikidata QIDs -> slug, as used on OSM ALPR nodes (research/notes/mapping-detection.md)
    "Q108485435": "flock",  # Flock Safety
}


def vendor_of(tags: dict) -> str | None:
    wd = tags.get("manufacturer:wikidata") or tags.get("brand:wikidata")
    if wd in VENDOR_WIKIDATA:
        return VENDOR_WIKIDATA[wd]
    text = " ".join(tags.get(k, "") for k in ("manufacturer", "brand", "model", "operator", "name")).lower()
    for slug, pat in VENDOR_PATTERNS:
        if re.search(pat, text):
            return slug
    return None


def kind_of(tags: dict) -> str:
    st = (tags.get("surveillance:type") or "").lower()
    if st == "alpr":
        return "alpr"
    if "gunshot" in st or "acoustic" in st:
        return "gunshot"
    if st == "camera" or tags.get("man_made") == "surveillance":
        return "camera"
    return "other"


_CARDINAL = {
    "N": 0, "NNE": 22.5, "NE": 45, "ENE": 67.5, "E": 90, "ESE": 112.5, "SE": 135, "SSE": 157.5,
    "S": 180, "SSW": 202.5, "SW": 225, "WSW": 247.5, "W": 270, "WNW": 292.5, "NW": 315, "NNW": 337.5,
}


def parse_directions(tags: dict) -> list[float]:
    raw = tags.get("camera:direction") or tags.get("direction") or tags.get("surveillance:direction") or ""
    out: list[float] = []
    for part in re.split(r"[;,]", raw):
        part = part.strip().upper()
        if not part:
            continue
        if part in _CARDINAL:
            out.append(float(_CARDINAL[part]))
            continue
        # ranges like "90-180": take midpoint
        m = re.fullmatch(r"(-?\d+(?:\.\d+)?)\s*-\s*(-?\d+(?:\.\d+)?)", part)
        try:
            if m:
                a, b = float(m.group(1)), float(m.group(2))
                if b < a:
                    b += 360
                out.append(((a + b) / 2) % 360)
            else:
                out.append(float(part) % 360)
        except ValueError:
            continue
    return out


def feature(lat: float, lon: float, **props) -> dict:
    p = {
        "id": None, "kind": "other", "vendor": None, "directions": [], "source": "manual",
        "confidence": 0.8, "operator": None, "observed": None, "tags": {},
    }
    p.update(props)
    if not p["id"]:
        h = hashlib.sha1(f"{p['source']}:{lat:.6f}:{lon:.6f}:{p['kind']}".encode()).hexdigest()[:12]
        p["id"] = f"{p['source']}:{h}"
    return {"type": "Feature", "geometry": {"type": "Point", "coordinates": [round(lon, 7), round(lat, 7)]}, "properties": p}


def from_osm(el: dict) -> dict | None:
    if "lat" in el:
        lat, lon = el["lat"], el["lon"]
    elif "center" in el:
        lat, lon = el["center"]["lat"], el["center"]["lon"]
    else:
        return None
    tags = el.get("tags", {})
    return feature(
        lat, lon,
        id=f'osm:{el["type"]}/{el["id"]}',
        kind=kind_of(tags),
        vendor=vendor_of(tags),
        directions=parse_directions(tags),
        source="osm",
        confidence=0.9,
        operator=tags.get("operator"),
        observed=tags.get("check_date") or tags.get("survey:date"),
        tags=tags,
    )


def collection(features: list[dict], **meta) -> dict:
    return {
        "type": "FeatureCollection",
        "ghostkit": {"schema": SCHEMA_VERSION, **meta},
        "features": features,
    }


def latlon(f: dict) -> tuple[float, float]:
    lon, lat = f["geometry"]["coordinates"][:2]
    return lat, lon
