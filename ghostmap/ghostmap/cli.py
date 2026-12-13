"""ghostmap command line."""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import json
import sys
import time
from importlib import resources
from pathlib import Path

from . import avoid, export, merge as merge_mod, model, overpass, pbf, scan, signatures
from .exposure import score
from .geo import GridIndex, bbox_of, haversine
from .routes import load_route

US_STATES = set("AL AK AZ AR CA CO CT DE DC FL GA HI ID IL IN IA KS KY LA ME MD MA MI MN MS MO MT NE NV NH NJ NM NY "
                "NC ND OH OK OR PA RI SC SD TN TX UT VT VA WA WV WI WY PR".split())


def _log(*a):
    print(*a, file=sys.stderr)


def _read_fc(path) -> list[dict]:
    doc = json.loads(Path(path).read_text())
    return doc["features"]


def _write(path, text):
    if path in (None, "-"):
        sys.stdout.write(text)
    else:
        Path(path).write_text(text)
        _log(f"wrote {path}")


def _bbox(s: str):
    s_, w, n, e = (float(x) for x in s.split(","))
    if s_ >= n or w >= e:
        raise argparse.ArgumentTypeError("bbox is south,west,north,east")
    return s_, w, n, e


def cmd_fetch(a):
    if a.state:
        st = a.state.upper()
        if st not in US_STATES:
            _log(f"warning: {st} is not a US state code; passing through as ISO3166-2 suffix")
        area = st if "-" in st else f"US-{st}"
    else:
        area = None
    if a.pbf:
        els = pbf.read(a.pbf, all_cameras=a.all_cameras, log=_log)
    else:
        els = overpass.fetch(bbox=a.bbox, area_iso=area, all_cameras=a.all_cameras, tile_deg=a.tile, log=_log)
    feats = [f for f in (model.from_osm(e) for e in els) if f]
    fc = model.collection(feats, generated=dt.datetime.now(dt.UTC).isoformat(timespec="seconds"),
                          query={"bbox": a.bbox, "area": area, "pbf": a.pbf, "all_cameras": a.all_cameras},
                          attribution="(c) OpenStreetMap contributors, ODbL 1.0")
    kinds: dict[str, int] = {}
    for f in feats:
        kinds[f["properties"]["kind"]] = kinds.get(f["properties"]["kind"], 0) + 1
    _log(f"{len(feats)} features: {kinds}")
    _write(a.output, json.dumps(fc, indent=1))


GEOFABRIK = "https://download.geofabrik.de/{region}-latest.osm.pbf"


def cmd_build(a):
    """Download a Geofabrik extract (cached, re-used if fresh) and build the map from it."""
    import os
    import urllib.request

    cache = Path(a.cache).expanduser()
    cache.mkdir(parents=True, exist_ok=True)
    region = a.region.strip("/")
    dest = cache / (region.replace("/", "_") + ".osm.pbf")
    fresh = dest.exists() and (time.time() - dest.stat().st_mtime) < a.max_age_hours * 3600
    if not fresh:
        url = GEOFABRIK.format(region=region)
        _log(f"downloading {url}")
        tmp = dest.with_suffix(".part")
        req = urllib.request.Request(url, headers={"User-Agent": overpass.USER_AGENT})
        with urllib.request.urlopen(req, timeout=120) as r, open(tmp, "wb") as fh:
            total = int(r.headers.get("Content-Length") or 0)
            done = 0
            while chunk := r.read(1 << 20):
                fh.write(chunk)
                done += len(chunk)
                if total and done % (64 << 20) < (1 << 20):
                    _log(f"  {done >> 20}/{total >> 20} MB")
        with open(tmp, "rb") as fh:
            if fh.read(4) == b"<!DO" or tmp.stat().st_size < 1000:
                raise SystemExit(f"{url} did not return a PBF; check the region path at download.geofabrik.de")
        os.replace(tmp, dest)
    else:
        _log(f"using cached {dest}")
    a.pbf, a.bbox, a.state, a.tile = str(dest), None, None, None
    cmd_fetch(a)


def cmd_merge(a):
    layers = [_read_fc(p) for p in a.inputs]
    out = merge_mod.merge(layers, radius_m=a.radius)
    _log(f"{sum(map(len, layers))} in -> {len(out)} out")
    _write(a.output, json.dumps(model.collection(out, merged_from=a.inputs), indent=1))


def cmd_import_csv(a):
    feats = []
    with open(a.csv) as fh:
        for row in csv.DictReader(fh):
            dirs = [float(x) for x in (row.get("direction") or row.get("directions") or "").replace(",", ";").split(";") if x.strip()]
            feats.append(model.feature(float(row["lat"]), float(row["lon"]), kind=row.get("kind") or "alpr",
                                       vendor=row.get("vendor") or None, directions=dirs, source=a.source,
                                       confidence=float(row.get("confidence") or 0.8),
                                       observed=row.get("observed") or None,
                                       tags={k: v for k, v in row.items() if k not in ("lat", "lon") and v}))
    _write(a.output, json.dumps(model.collection(feats, source=a.source), indent=1))


def cmd_exposure(a):
    route = load_route(a.route)
    cams = _read_fc(a.cameras)
    ranges = {"alpr": a.range, "camera": a.range} if a.range else None
    kinds = tuple(a.kinds.split(","))
    rep = score(route, cams, ranges=ranges, fov=a.fov, kinds=kinds)
    if a.json:
        _write(a.output, json.dumps(rep.to_dict(), indent=1))
        return
    d = rep.to_dict()
    print(f"route {d['length_km']} km  hits {d['counts'] or 'none'}  ALPR/10km {d['alpr_per_10km']}")
    for h in d["hits"]:
        print(f"  {h['along_km']:8.3f} km  {h['kind']:6} {h['vendor'] or '?':10} {h['distance_m']:5.1f} m  "
              f"{'dir' if h['direction_known'] else 'nodir'}  {h['id']}")


def cmd_avoid(a):
    cams = _read_fc(a.cameras)
    if a.route:
        s, w, n, e = bbox_of(load_route(a.route), pad_m=a.pad)
        cams = [f for f in cams if s <= model.latlon(f)[0] <= n and w <= model.latlon(f)[1] <= e]
    kinds = tuple(a.kinds.split(","))
    if a.engine == "valhalla":
        out = json.dumps(avoid.valhalla(cams, kinds=kinds, radius_m=a.radius, mode=a.valhalla_mode), indent=1)
    elif a.engine == "graphhopper":
        out = json.dumps(avoid.graphhopper(cams, kinds=kinds, radius_m=a.radius, multiply_by=a.multiply_by), indent=1)
    else:
        out = avoid.brouter(cams, kinds=kinds, radius_m=a.radius) + "\n"
    _write(a.output, out)


def cmd_export(a):
    cams = _read_fc(a.cameras)
    if a.format == "gpx":
        out = export.gpx(cams)
    elif a.format == "blindspot":
        out = json.dumps(export.blindspot(cams))
    else:
        out = export.csv_text(cams)
    _write(a.output, out)


def _observations(a):
    if a.backend == "jsonl":
        yield from scan.jsonl_stream(a.input)
        return
    if a.backend == "monitor":
        yield from scan.monitor_stream(a.iface)
        return
    if a.backend == "serial":
        yield from scan.serial_stream(a.port)
        return
    while True:
        batch = scan.nmcli_once() if a.backend == "nmcli" else scan.ble_once(a.seconds)
        yield from batch
        if a.once:
            return
        time.sleep(a.interval)


def cmd_scan(a):
    sigs = signatures.load(a.signatures)
    _log(f"{len(sigs)} signatures loaded; backend={a.backend}")
    gps = None
    if a.gpsd:
        try:
            gps = scan.Gpsd()
        except OSError as exc:
            _log(f"gpsd unavailable ({exc}); continuing without location")
    fixed = (a.lat, a.lon) if a.lat is not None and a.lon is not None else None
    log = open(a.log, "a") if a.log else None
    seen: dict[tuple, float] = {}
    for obs in _observations(a):
        hits = signatures.match(obs, sigs)
        if not hits:
            continue
        key = (obs.get("mac"), hits[0].id)
        now = obs.get("ts") or time.time()
        last = seen.get(key)
        if last is not None and now - last < a.cooldown:
            continue
        seen[key] = now
        loc = (gps.poll() if gps else None) or fixed
        rec = {"ts": now, "loc": loc, "obs": obs,
               "signatures": [{"id": s.id, "vendor": s.raw.get("vendor"), "kind": s.raw.get("kind"),
                               "confidence": s.raw.get("confidence", 0.5)} for s in hits]}
        print(f"[{time.strftime('%H:%M:%S', time.localtime(now))}] {obs.get('radio')} {obs.get('mac')} "
              f"{obs.get('ssid') or obs.get('name') or ''} rssi={obs.get('rssi')} -> "
              + ", ".join(s.id for s in hits) + (f" @ {loc[0]:.5f},{loc[1]:.5f}" if loc else ""), flush=True)
        if a.bell:
            print("\a", end="", flush=True)
        if log:
            log.write(json.dumps(rec) + "\n")
            log.flush()


def cmd_sightings(a):
    """Cluster scan hits that have a location into low-confidence features."""
    feats = []
    idx = GridIndex()
    for line in Path(a.log).read_text().splitlines():
        rec = json.loads(line)
        if not rec.get("loc"):
            continue
        sig = max(rec["signatures"], key=lambda s: s["confidence"])
        p = tuple(rec["loc"])
        near = next((f for _, f in idx.near(p, a.radius) if f["properties"]["kind"] == (sig["kind"] or "other")), None)
        if near:
            near["properties"]["tags"]["hits"] = near["properties"]["tags"].get("hits", 1) + 1
            continue
        f = model.feature(p[0], p[1], kind=sig["kind"] or "other", vendor=sig["vendor"], source="scan",
                          confidence=min(0.6, sig["confidence"]),
                          observed=dt.datetime.fromtimestamp(rec["ts"], dt.UTC).date().isoformat(),
                          tags={"signature": sig["id"], "mac": rec["obs"].get("mac"), "hits": 1})
        feats.append(f)
        idx.add(p, f)
    _write(a.output, json.dumps(model.collection(feats, source="scan",
                                                 note="RF detections are locations of the *observer*, not the device; verify visually before submitting to OSM."), indent=1))


def cmd_watch(a):
    """Proximity alerts while moving (gpsd or a replayed route)."""
    cams = [f for f in _read_fc(a.cameras) if f["properties"]["kind"] in a.kinds.split(",")]
    idx = GridIndex()
    for f in cams:
        idx.add(model.latlon(f), f)
    alerted: set[str] = set()

    def check(p):
        for q, f in idx.near(p, a.distance):
            cid = f["properties"]["id"]
            if cid in alerted:
                continue
            alerted.add(cid)
            print(f"\aAHEAD: {f['properties']['kind']} {f['properties'].get('vendor') or ''} "
                  f"{haversine(p, q):.0f} m  ({cid})", flush=True)

    if a.replay:
        for p in load_route(a.replay):
            check(p)
        return
    gps = scan.Gpsd()
    while True:
        p = gps.poll()
        if p:
            check(p)
        time.sleep(1)


def cmd_viewer(a):
    path = resources.files("ghostmap.viewer").joinpath("map.html")
    print(path)


def build_parser():
    ap = argparse.ArgumentParser(prog="ghostmap", description=__doc__)
    sub = ap.add_subparsers(dest="cmd", required=True)

    p = sub.add_parser("fetch", help="download ALPR/camera nodes from OpenStreetMap")
    g = p.add_mutually_exclusive_group(required=True)
    g.add_argument("--bbox", type=_bbox, help="south,west,north,east")
    g.add_argument("--state", help="US state code (CA) or ISO3166-2 code")
    g.add_argument("--pbf", help="read a local .osm.pbf extract (e.g. Geofabrik) instead of Overpass")
    p.add_argument("--all-cameras", action="store_true", help="include every man_made=surveillance, not just ALPR")
    p.add_argument("--tile", type=float, help="split bbox into N-degree tiles")
    p.add_argument("-o", "--output", default="-")
    p.set_defaults(fn=cmd_fetch)

    p = sub.add_parser("build", help="download a Geofabrik extract and build the camera map from it (no Overpass)")
    p.add_argument("region", help="Geofabrik path, e.g. north-america/us/oregon or europe/germany")
    p.add_argument("--cache", default="~/.cache/ghostmap")
    p.add_argument("--max-age-hours", type=float, default=20.0, help="re-download if the cached extract is older")
    p.add_argument("--all-cameras", action="store_true")
    p.add_argument("-o", "--output", default="-")
    p.set_defaults(fn=cmd_build)

    p = sub.add_parser("merge", help="merge camera layers, de-duplicating")
    p.add_argument("inputs", nargs="+")
    p.add_argument("--radius", type=float, default=20.0)
    p.add_argument("-o", "--output", default="-")
    p.set_defaults(fn=cmd_merge)

    p = sub.add_parser("import-csv", help="CSV (lat,lon,kind,vendor,direction,...) -> camera GeoJSON")
    p.add_argument("csv")
    p.add_argument("--source", default="manual")
    p.add_argument("-o", "--output", default="-")
    p.set_defaults(fn=cmd_import_csv)

    p = sub.add_parser("exposure", help="score a route's camera exposure")
    p.add_argument("route", help="GPX, GeoJSON LineString or lat,lon CSV")
    p.add_argument("--cameras", required=True)
    p.add_argument("--range", type=float, help="override read range in metres")
    p.add_argument("--fov", type=float, default=70.0)
    p.add_argument("--kinds", default="alpr,camera")
    p.add_argument("--json", action="store_true")
    p.add_argument("-o", "--output", default="-")
    p.set_defaults(fn=cmd_exposure)

    p = sub.add_parser("avoid", help="emit routing-engine avoid inputs")
    p.add_argument("--cameras", required=True)
    p.add_argument("--engine", choices=["valhalla", "graphhopper", "brouter"], default="valhalla")
    p.add_argument("--valhalla-mode", choices=["polygons", "locations"], default="polygons")
    p.add_argument("--radius", type=float, default=30.0)
    p.add_argument("--multiply-by", type=float, default=0.05)
    p.add_argument("--kinds", default="alpr")
    p.add_argument("--route", help="only cameras near this route's bbox")
    p.add_argument("--pad", type=float, default=3000.0, help="bbox padding (m) with --route")
    p.add_argument("-o", "--output", default="-")
    p.set_defaults(fn=cmd_avoid)

    p = sub.add_parser("export", help="export cameras as GPX waypoints or CSV")
    p.add_argument("--cameras", required=True)
    p.add_argument("--format", choices=["gpx", "csv", "blindspot"], default="gpx")
    p.add_argument("-o", "--output", default="-")
    p.set_defaults(fn=cmd_export)

    p = sub.add_parser("scan", help="passive Wi-Fi/BLE scan against surveillance-device signatures")
    p.add_argument("--backend", choices=["nmcli", "ble", "monitor", "serial", "jsonl"], default="nmcli")
    p.add_argument("--iface", help="monitor-mode interface (monitor backend)")
    p.add_argument("--input", help="observations file (jsonl backend)")
    p.add_argument("--port", default="/dev/ttyACM0", help="ghostsensor serial port (serial backend)")
    p.add_argument("--signatures", help="custom signatures.json")
    p.add_argument("--seconds", type=float, default=8.0, help="BLE scan window")
    p.add_argument("--interval", type=float, default=15.0, help="pause between scans")
    p.add_argument("--once", action="store_true")
    p.add_argument("--cooldown", type=float, default=300.0, help="suppress repeat alerts per device (s)")
    p.add_argument("--gpsd", action="store_true")
    p.add_argument("--lat", type=float)
    p.add_argument("--lon", type=float)
    p.add_argument("--log", help="append hits as JSON lines")
    p.add_argument("--bell", action="store_true")
    p.set_defaults(fn=cmd_scan)

    p = sub.add_parser("sightings", help="turn a scan log into low-confidence camera features")
    p.add_argument("log")
    p.add_argument("--radius", type=float, default=150.0)
    p.add_argument("-o", "--output", default="-")
    p.set_defaults(fn=cmd_sightings)

    p = sub.add_parser("watch", help="proximity alerts from gpsd (or --replay a route)")
    p.add_argument("--cameras", required=True)
    p.add_argument("--distance", type=float, default=300.0)
    p.add_argument("--kinds", default="alpr")
    p.add_argument("--replay")
    p.set_defaults(fn=cmd_watch)

    p = sub.add_parser("viewer", help="print the path of the offline-capable HTML map viewer")
    p.set_defaults(fn=cmd_viewer)
    return ap


def main(argv=None):
    a = build_parser().parse_args(argv)
    if a.cmd == "scan" and a.backend == "monitor" and not a.iface:
        _log("--iface is required for the monitor backend")
        return 2
    if a.cmd == "scan" and a.backend == "jsonl" and not a.input:
        _log("--input is required for the jsonl backend")
        return 2
    a.fn(a)
    return 0


if __name__ == "__main__":
    sys.exit(main())
