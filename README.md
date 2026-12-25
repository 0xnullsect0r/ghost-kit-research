# Ghost Kit

**An honest, legal, open-source guide to making yourself as hard to track as
possible under US mass surveillance, plus the tools to map and detect the
cameras yourself.**

ALPR networks (Flock, Motorola/Vigilant and others), face recognition,
phone-location data brokers and agencies buying that data without a warrant
add up to a near-continuous record of where people go. Ghost Kit treats
privacy as a *system of living*, in five layers, and rates every measure by
how well it actually works, including the popular ones that don't.

| Layer | Start here |
|---|---|
| Phone and radios | [research/notes/phone-radios.md](research/notes/phone-radios.md) |
| Vehicle and plates | [research/notes/vehicle-alpr.md](research/notes/vehicle-alpr.md) |
| Face and body | [research/notes/face-body.md](research/notes/face-body.md) |
| Money and identity | [research/notes/money-identity.md](research/notes/money-identity.md) |
| Home and online | [research/notes/home-online.md](research/notes/home-online.md) |
| Camera mapping and RF detection | [research/notes/mapping-detection.md](research/notes/mapping-detection.md) |

## What's here

* **[RESEARCH.md](RESEARCH.md)**: the synthesis. How the layers fit
  together, what matters most, and a step-by-step plan.
* **[LIVING.md](LIVING.md)**: the system of living. One-time setup, daily
  habits, a sensitive-trip protocol, an anti-stalker checklist and maintenance.
* **[RATINGS.md](RATINGS.md)**: every measure with an effectiveness score
  (0–5), cost and legality, in one table.
* **[THREAT_MODEL.md](THREAT_MODEL.md)**: who is collecting, what they can
  do, and what's out of scope.
* **[BOM.md](BOM.md)**: the bill of materials, in tiers from free to the
  detection kit.
* **[LEGAL.md](LEGAL.md)**: US and California legal notes, including what
  *not* to do.
* **[ghostmap/](ghostmap/)**: the tooling. It builds an ALPR/camera map from
  OpenStreetMap plus your own sightings, scores routes for camera exposure,
  exports avoid-zones for Valhalla, GraphHopper and BRouter, gives
  proximity alerts, and runs a passive Wi-Fi/BLE scanner with a sourced
  signature database (Flock, Raven, Axon).

```sh
pip install ./ghostmap
ghostmap build north-america/us/california -o ca.geojson   # from a Geofabrik extract
ghostmap fetch --state CA -o ca.geojson                    # or live from Overpass
ghostmap exposure my-commute.gpx --cameras ca.geojson
```

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md): changes need sources, ratings stay honest, and nothing illegal.

## Ground rules

1. **Honest ratings.** If something is security theater, we say so.
2. **Legal only.** No plate obstruction, jamming, fake IDs, structuring or
   tampering with anyone else's equipment. Those are crimes, and they draw
   attention. [LEGAL.md](LEGAL.md) explains the lines.
3. **Passive only.** The scanner receives and never transmits.
4. **Mass surveillance, not targeted.** See [THREAT_MODEL.md](THREAT_MODEL.md).
5. **Not legal advice.** Laws change; the notes are current as of December 2026.

## Licences

* Code (`ghostmap/`): **AGPL-3.0-or-later** ([LICENSE](LICENSE))
* Docs and research notes: **CC BY-SA 4.0**
* Map data from OpenStreetMap is © OpenStreetMap contributors, **ODbL 1.0**

## Related projects

DeFlock (the shared OSM ALPR map), flock-you / OUI-Spy, RF Sentinel,
SignalSweep, EFF Rayhunter, EFF Atlas of Surveillance, AirGuard, Chasing
Your Tail NG. Ghost Kit builds its own map and detector, but it reads and
writes the same OpenStreetMap tags as DeFlock, so contributions flow back to
everyone.
