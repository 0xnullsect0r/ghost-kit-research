"""Fetch surveillance nodes from OpenStreetMap via Overpass.

We query OSM directly (same underlying data DeFlock uses) so Ghost Kit does
not depend on any one app.  Data is ODbL: keep attribution
"(c) OpenStreetMap contributors" with anything you redistribute.
"""
from __future__ import annotations

import json
import time
import urllib.error
import urllib.parse
import urllib.request

# Public endpoints, tried in order.  Run your own Overpass (or use a planet
# extract, see README) for heavy use: public instances rate-limit and ban.
ENDPOINTS = [
    "https://overpass-api.de/api/interpreter",
    "https://maps.mail.ru/osm/tools/overpass/api/interpreter",
    "https://overpass.private.coffee/api/interpreter",
    "https://overpass.kumi.systems/api/interpreter",
    # DeFlock's own instance: last resort, we don't want to depend on it.
    "https://overpass.deflock.org/api/interpreter",
]

USER_AGENT = "ghostmap/0.1 (+https://github.com/ghost-kit; open-source privacy research)"


def alpr_selector(all_cameras: bool) -> list[str]:
    """Overpass tag filters.  ALPR-only by default."""
    if all_cameras:
        return ['nwr["man_made"="surveillance"]', 'nwr["surveillance:type"]']
    return [
        'nwr["surveillance:type"="ALPR"]',
        'nwr["surveillance:type"="alpr"]',
        # Gunshot detectors (Flock Raven, ShotSpotter) are mapped by some
        # contributors; cheap to include and useful for the detector work.
        'nwr["surveillance:type"="gunshot_detector"]',
    ]


def build_query(*, bbox=None, area_iso=None, all_cameras=False, timeout=180) -> str:
    sels = alpr_selector(all_cameras)
    if bbox is not None:
        s, w, n, e = bbox
        scope = f"({s},{w},{n},{e})"
        body = "".join(f"{sel}{scope};" for sel in sels)
        head = ""
    elif area_iso:
        head = f'area["ISO3166-2"="{area_iso}"]["admin_level"="4"]->.a;'
        body = "".join(f"{sel}(area.a);" for sel in sels)
    else:
        raise ValueError("need bbox or area_iso")
    return f"[out:json][timeout:{timeout}];{head}({body});out center tags;"


def run_query(query: str, endpoints=None, retries: int = 2, timeout: int = 240) -> dict:
    last = None
    for ep in endpoints or ENDPOINTS:
        for attempt in range(retries):
            try:
                data = urllib.parse.urlencode({"data": query}).encode()
                req = urllib.request.Request(ep, data=data, headers={"User-Agent": USER_AGENT})
                with urllib.request.urlopen(req, timeout=timeout) as r:
                    body = r.read()
                doc = json.loads(body)
                if "elements" not in doc:
                    raise ValueError(f"unexpected response: {str(doc)[:200]}")
                if doc.get("remark", "").lower().startswith("runtime error"):
                    raise ValueError(doc["remark"])
                return doc
            except (urllib.error.URLError, ValueError, json.JSONDecodeError, TimeoutError) as exc:
                last = f"{ep}: {exc}"
                time.sleep(2 * (attempt + 1))
    raise RuntimeError(f"all Overpass endpoints failed; last error: {last}")


def tiles(bbox, step_deg: float = 1.0):
    """Split a large bbox into step_deg tiles to keep queries under limits."""
    s, w, n, e = bbox
    lat = s
    while lat < n:
        lon = w
        while lon < e:
            yield (lat, lon, min(lat + step_deg, n), min(lon + step_deg, e))
            lon += step_deg
        lat += step_deg


def fetch(*, bbox=None, area_iso=None, all_cameras=False, tile_deg=None, endpoints=None, log=print) -> list[dict]:
    """Return raw OSM elements (deduplicated by type/id)."""
    seen: dict[str, dict] = {}
    if bbox is not None and tile_deg:
        parts = list(tiles(bbox, tile_deg))
        for i, t in enumerate(parts, 1):
            log(f"  tile {i}/{len(parts)} {t}")
            doc = run_query(build_query(bbox=t, all_cameras=all_cameras), endpoints)
            for el in doc["elements"]:
                seen[f'{el["type"]}/{el["id"]}'] = el
    else:
        doc = run_query(build_query(bbox=bbox, area_iso=area_iso, all_cameras=all_cameras), endpoints)
        for el in doc["elements"]:
            seen[f'{el["type"]}/{el["id"]}'] = el
    return list(seen.values())
