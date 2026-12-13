"""Read routes (GPX, GeoJSON, CSV) into a list of (lat, lon)."""
from __future__ import annotations

import csv
import json
import xml.etree.ElementTree as ET
from pathlib import Path


def _gpx(path: Path) -> list[tuple[float, float]]:
    root = ET.parse(path).getroot()
    pts = []
    for tag in ("trkpt", "rtept"):
        for el in root.iter():
            if el.tag.endswith(tag):
                pts.append((float(el.get("lat")), float(el.get("lon"))))
        if pts:
            break
    return pts


def _geojson(path: Path) -> list[tuple[float, float]]:
    doc = json.loads(path.read_text())
    geoms = []
    if doc.get("type") == "FeatureCollection":
        geoms = [f["geometry"] for f in doc["features"]]
    elif doc.get("type") == "Feature":
        geoms = [doc["geometry"]]
    else:
        geoms = [doc]
    pts = []
    for g in geoms:
        if g["type"] == "LineString":
            pts += [(c[1], c[0]) for c in g["coordinates"]]
        elif g["type"] == "MultiLineString":
            for line in g["coordinates"]:
                pts += [(c[1], c[0]) for c in line]
    return pts


def _csv(path: Path) -> list[tuple[float, float]]:
    pts = []
    with path.open() as fh:
        for row in csv.reader(fh):
            try:
                pts.append((float(row[0]), float(row[1])))
            except (ValueError, IndexError):
                continue  # header or junk
    return pts


def load_route(path: str | Path) -> list[tuple[float, float]]:
    path = Path(path)
    ext = path.suffix.lower()
    if ext == ".gpx":
        pts = _gpx(path)
    elif ext in (".geojson", ".json"):
        pts = _geojson(path)
    else:
        pts = _csv(path)
    if len(pts) < 2:
        raise ValueError(f"{path}: need at least 2 route points, got {len(pts)}")
    return pts
