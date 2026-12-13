"""Export the camera map for phones / other tools."""
from __future__ import annotations

import csv
import io
from xml.sax.saxutils import escape

from .model import latlon


def _label(p: dict) -> str:
    v = p.get("vendor") or "unknown"
    return f"{p['kind'].upper()} ({v})"


def gpx(cameras) -> str:
    """GPX waypoints: import into OsmAnd, Organic Maps, Gaia, etc.  OsmAnd can
    alert on approaching 'favorites' via its own speed-camera-like warnings
    only for built-in POIs, so this is a visual layer; ghostmap itself does
    proximity alerts if you need audio."""
    out = io.StringIO()
    out.write('<?xml version="1.0" encoding="UTF-8"?>\n<gpx version="1.1" creator="ghostmap" xmlns="http://www.topografix.com/GPX/1/1">\n')
    out.write("<metadata><copyright author=\"OpenStreetMap contributors\"><license>https://opendatacommons.org/licenses/odbl/</license></copyright></metadata>\n")
    for f in cameras:
        lat, lon = latlon(f)
        p = f["properties"]
        dirs = ",".join(str(int(d)) for d in p.get("directions") or []) or "?"
        out.write(f'<wpt lat="{lat:.7f}" lon="{lon:.7f}"><name>{escape(_label(p))}</name>'
                  f'<desc>{escape(p["id"])} dir={dirs} src={escape(p["source"])}</desc>'
                  f'<type>{escape(p["kind"])}</type></wpt>\n')
    out.write("</gpx>\n")
    return out.getvalue()


def csv_text(cameras) -> str:
    out = io.StringIO()
    w = csv.writer(out)
    w.writerow(["lat", "lon", "kind", "vendor", "directions", "source", "confidence", "id"])
    for f in cameras:
        lat, lon = latlon(f)
        p = f["properties"]
        w.writerow([lat, lon, p["kind"], p.get("vendor") or "", ";".join(str(d) for d in p.get("directions") or []),
                    p["source"], p["confidence"], p["id"]])
    return out.getvalue()


def blindspot(cameras, *, kinds=("alpr",), default_fov=70.0) -> dict:
    """Camera feed in the Blindspot route-planner schema
    (route-planner PLAN.md section 5, docs/spec/camera-feed.md there):
    id, directions (list|None), fov, brand, operator, source
    (osm|ghostkit|user), confidence, last_seen, verified."""
    feats = []
    for f in cameras:
        p = f["properties"]
        if p["kind"] not in kinds:
            continue
        src = p["source"]
        if src == "osm":
            fid, out_src = p["id"], "osm"
        else:
            fid, out_src = "gk:" + p["id"], "ghostkit"
        feats.append({
            "type": "Feature",
            "geometry": f["geometry"],
            "properties": {
                "id": fid,
                "directions": list(p.get("directions") or []) or None,
                "fov": p.get("fov", default_fov),
                "brand": p.get("vendor"),
                "operator": p.get("operator"),
                "source": out_src,
                "confidence": p["confidence"],
                "last_seen": p.get("observed"),
                "verified": bool(p.get("verified", src in ("osm", "manual"))),
            },
        })
    return {"type": "FeatureCollection", "features": feats}
