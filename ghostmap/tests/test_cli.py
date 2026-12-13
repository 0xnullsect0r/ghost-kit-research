import json

from ghostmap import model, signatures
from ghostmap.cli import main


def test_bundled_signatures_load():
    sigs = signatures.load()
    ids = [s.id for s in sigs]
    assert len(ids) == len(set(ids)), "duplicate signature ids"
    for s in sigs:
        assert s.raw.get("source"), f"{s.id} has no source"
        assert 0 < s.raw.get("confidence", 0) <= 1


def test_cli_pipeline(tmp_path, capsys):
    cams = model.collection([model.feature(37.0002, -121.997, kind="alpr", source="osm", directions=[180])])
    cp = tmp_path / "c.geojson"
    cp.write_text(json.dumps(cams))
    rp = tmp_path / "r.csv"
    rp.write_text("lat,lon\n37.0,-122.0\n37.0,-121.99\n")
    assert main(["exposure", str(rp), "--cameras", str(cp), "--json", "-o", str(tmp_path / "e.json")]) == 0
    rep = json.loads((tmp_path / "e.json").read_text())
    assert rep["counts"] == {"alpr": 1}
    assert main(["export", "--cameras", str(cp), "--format", "gpx", "-o", str(tmp_path / "c.gpx")]) == 0
    assert "<wpt" in (tmp_path / "c.gpx").read_text()
    assert main(["watch", "--cameras", str(cp), "--replay", str(rp)]) == 0
    assert "AHEAD" in capsys.readouterr().out


def test_scan_replay_and_sightings(tmp_path):
    sig = tmp_path / "s.json"
    sig.write_text(json.dumps({"signatures": [
        {"id": "t", "radio": "ble", "vendor": "acme", "kind": "alpr", "confidence": 0.5, "source": "test",
         "match": {"name_regex": "^ACME"}}]}))
    obs = tmp_path / "o.jsonl"
    obs.write_text("\n".join(json.dumps(o) for o in [
        {"radio": "ble", "mac": "11:22:33:44:55:66", "name": "ACME-1", "ts": 1},
        {"radio": "ble", "mac": "11:22:33:44:55:66", "name": "ACME-1", "ts": 2},   # cooled down
        {"radio": "ble", "mac": "99:22:33:44:55:66", "name": "other", "ts": 3},
    ]) + "\n")
    log = tmp_path / "hits.jsonl"
    assert main(["scan", "--backend", "jsonl", "--input", str(obs), "--signatures", str(sig),
                 "--lat", "37", "--lon", "-122", "--log", str(log)]) == 0
    lines = log.read_text().splitlines()
    assert len(lines) == 1
    assert main(["sightings", str(log), "-o", str(tmp_path / "sg.geojson")]) == 0
    fc = json.loads((tmp_path / "sg.geojson").read_text())
    assert fc["features"][0]["properties"]["source"] == "scan"


def test_blindspot_export(tmp_path):
    fc = model.collection([
        model.feature(37.0, -122.0, id="osm:node/5", kind="alpr", vendor="flock", directions=[90], source="osm", confidence=0.9),
        model.feature(37.1, -122.0, kind="alpr", source="scan", confidence=0.5),
        model.feature(37.2, -122.0, kind="gunshot", source="osm"),
    ])
    cp = tmp_path / "c.geojson"
    cp.write_text(json.dumps(fc))
    assert main(["export", "--cameras", str(cp), "--format", "blindspot", "-o", str(tmp_path / "b.json")]) == 0
    out = json.loads((tmp_path / "b.json").read_text())["features"]
    assert len(out) == 2
    a, b = (f["properties"] for f in out)
    assert a == {"id": "osm:node/5", "directions": [90], "fov": 70.0, "brand": "flock", "operator": None,
                 "source": "osm", "confidence": 0.9, "last_seen": None, "verified": True}
    assert b["id"].startswith("gk:scan:") and b["source"] == "ghostkit" and b["verified"] is False
    assert b["directions"] is None


def test_serial_backend_with_pty(tmp_path):
    """Feed ghostsensor-style lines through a pseudo-terminal."""
    import os
    import pty
    import threading

    from ghostmap import scan, signatures

    master, slave = pty.openpty()
    name = os.ttyname(slave)
    lines = [
        b'{"ghostsensor":"ready","version":1}\n',
        b'garbage\n',
        b'{"radio":"wifi","frame":"probe","mac":"70:c9:4e:00:00:01","ssid":null,'
        b'"ie":"2,12,127,221:506f9a16030103,45,191,221:0050f208000000","rssi":-70,"chan":6}\n',
    ]
    threading.Thread(target=lambda: [os.write(master, l) for l in lines], daemon=True).start()
    obs = next(scan.serial_stream(name))
    assert obs["frame"] == "probe" and "ts" in obs
    assert [s.id for s in signatures.match(obs, signatures.load())] == ["flock-probe-ie-fingerprint"]
    os.close(master)
