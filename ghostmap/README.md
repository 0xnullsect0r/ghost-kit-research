# ghostmap

ghostmap is the mapping and detection half of Ghost Kit. It builds its own
ALPR and surveillance-camera map straight from OpenStreetMap, plus any
sightings you add, without depending on any one app. It can then:

* **score a route**: how many cameras see it, where, and how many ALPRs per 10 km
* **feed a router**: export avoid inputs for Valhalla, GraphHopper or BRouter
* **warn you on the road**: proximity alerts from gpsd
* **listen passively**: match Wi-Fi/BLE observations against published
  surveillance-device signatures (Flock cameras, Flock accessories, Raven
  gunshot sensors, body cameras)
* **export**: GPX waypoints for OsmAnd, Organic Maps or Gaia, CSV, and an HTML map viewer

The core needs only the Python 3.10+ standard library. BLE scanning needs
`bleak`; monitor-mode Wi-Fi scanning needs `scapy` and root.

```sh
pip install ./ghostmap            # or: pip install './ghostmap[ble]'
```

## Quick start

```sh
# 1. Build a map: every ALPR mapped in California.
#    Preferred: from a Geofabrik extract (no Overpass server involved, cached ~20 h)
ghostmap build north-america/us/california -o ca-alpr.geojson
ghostmap fetch --pbf my-extract.osm.pbf -o mine.geojson     # any local .osm.pbf
#    Or live from Overpass (fresher, but public servers rate-limit and ban)
ghostmap fetch --state CA -o ca-alpr.geojson
ghostmap fetch --bbox 37.70,-122.52,37.82,-122.35 --all-cameras -o sf-all.geojson

# 2. Add your own sightings (lat,lon,kind,vendor,direction,observed) and merge
ghostmap import-csv my-sightings.csv -o mine.geojson
ghostmap merge ca-alpr.geojson mine.geojson -o cameras.geojson

# 3. Score a route (GPX, GeoJSON LineString, or lat,lon CSV)
ghostmap exposure commute.gpx --cameras cameras.geojson

# 4. Make a router avoid them (only cameras near the route's bbox)
ghostmap avoid --cameras cameras.geojson --engine valhalla --route commute.gpx -o avoid.json
ghostmap avoid --cameras cameras.geojson --engine brouter                 # nogos string

# 5. Take it with you
ghostmap export --cameras cameras.geojson --format gpx -o cameras.gpx   # import into OsmAnd
ghostmap watch --cameras cameras.geojson                                # gpsd alerts, 300 m

# 6. Passive RF scan (receive-only)
ghostmap scan --backend nmcli --gpsd --log hits.jsonl
ghostmap scan --backend ble --gpsd --log hits.jsonl           # pip install bleak
sudo ghostmap scan --backend monitor --iface wlan1mon --log hits.jsonl
ghostmap sightings hits.jsonl -o scan.geojson                 # low-confidence layer

# 7. Look at it
xdg-open "$(ghostmap viewer)"     # then load the .geojson files
```

## Camera schema (v1)

Everything ghostmap writes is a GeoJSON `FeatureCollection` of Points with:

| property | meaning |
|---|---|
| `id` | `osm:node/123`, `manual:<hash>`, `scan:<hash>` |
| `kind` | `alpr`, `gunshot`, `camera`, `other` |
| `vendor` | `flock`, `motorola`, `genetec`, `axon`, `rekor`, `leonardo`, `neology`, `drn`, ... or null |
| `directions` | facing bearings in degrees; `[]` if unknown |
| `source` | `osm`, `manual`, `scan`, ... |
| `confidence` | 0–1 (osm 0.9, manual 0.8, scan ≤0.6) |
| `operator`, `observed`, `tags` | provenance |

The collection carries `"ghostkit": {"schema": 1, ...}`.

**Blindspot (route planner) feed:** `ghostmap export --format blindspot`
writes the exact `cameras.geojson` schema that Blindspot consumes: `id`,
`directions`, `fov`, `brand`, `operator`, `source` (`osm|ghostkit`),
`confidence`, `last_seen`, `verified`. Ids that don't come from OSM are
prefixed `gk:`. Only ALPRs are included. The published Ghost Kit feed is
`feeds/ghostkit-cameras.geojson` in this repo, which holds cameras that
Ghost Kit contributors verified and that aren't in OSM yet.

## How exposure is scored

A camera counts against a route if the route passes within its read range
(default 75 m for ALPR, 40 m for other cameras) **and** either its direction
is unknown or the nearest route point falls inside its field of view (±35°
by default, the same 75 m / 70° zone FlockHopper and Blindspot use). Unknown direction counts as a hit, which errs toward
over-counting. Tune with `--range` and `--fov`.

Limits:

* **The map is incomplete.** OSM coverage depends on volunteers. An area
  with zero mapped cameras is unmapped, not camera-free.
* **Mobile ALPR is invisible here.** Patrol cars, parking enforcement and
  repo trucks carry ALPRs and are not mapped.
* **Avoiding cameras costs time.** In dense areas every arterial may be
  covered. Use the exposure numbers to choose between routes rather than
  expecting zero.

## RF detection: what it can and can't do

The signatures live in `ghostmap/data/signatures.json`, and each one
cites the source that published it and gives a confidence. The strongest are
Flock's registered Wi-Fi OUI and a few Flock accessory BLE identifiers.
Most ALPR vendors (Motorola/Vigilant, Genetec, Axon fixed units, Rekor) have
**no published RF signature**; they talk over LTE like any other IoT device.

An RF hit usually means you are already within range of the camera, so the
scanner is for **awareness and mapping**, not evasion. A hit is the
*observer's* location, not the device's. Confirm visually before you add
anything to OpenStreetMap. Scanning is receive-only. Nothing in ghostmap
transmits, jams or connects to anything. Jamming is a federal crime
(47 U.S.C. 333).

## Data and licences

* Code: AGPL-3.0-or-later.
* Map data from OpenStreetMap is © OpenStreetMap contributors, under ODbL 1.0.
  Keep the attribution if you redistribute exports.
* Public Overpass servers rate-limit and ban heavy users, so `ghostmap build`
  is the default path. It reads Geofabrik `.osm.pbf` extracts with a
  built-in pure-Python decoder that skips any block whose string table has
  no surveillance tags, so most of the file is never decoded. A Rhode Island
  extract takes about 2 s. Extracts are about a day behind live OSM.
* Please contribute verified cameras back to OSM (`man_made=surveillance`,
  `surveillance:type=ALPR`, `manufacturer=*`, `camera:direction=*`). That
  is the shared map everyone, including DeFlock, builds on.
