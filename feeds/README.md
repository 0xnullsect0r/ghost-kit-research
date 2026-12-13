# Ghost Kit camera feed

`ghostkit-cameras.geojson` lists ALPR cameras that Ghost Kit contributors
have **verified in person** but that aren't in OpenStreetMap yet. It uses the
Blindspot `cameras.geojson` schema (`id`, `directions`, `fov`, `brand`,
`operator`, `source`, `confidence`, `last_seen`, `verified`), so route planners
can merge it straight in.

It deliberately leaves out what OSM already has: get that from OSM
(`ghostmap fetch`), so there is one source of truth. Entries move from here
into OSM once they've been submitted with the standard tags, and are then
removed from the feed.

To regenerate the feed from local layers:

```sh
ghostmap merge mine.geojson scan-verified.geojson -o local.geojson
ghostmap export --cameras local.geojson --format blindspot -o feeds/ghostkit-cameras.geojson
```

Raw RF-scan hits (`ghostmap sightings`) are **not** published here, because
they mark where the observer was, not where the camera is. Someone has to
confirm each one by eye first.

Data licence: ODbL 1.0, compatible with OSM.
