import json

from ghostmap import avoid, model
from ghostmap.exposure import score
from ghostmap.geo import angle_diff, bearing, haversine, point_segment
from ghostmap.merge import merge
from ghostmap.signatures import Signature, match


def cam(lat, lon, dirs=(), kind="alpr", source="osm", vendor="flock"):
    return model.feature(lat, lon, kind=kind, vendor=vendor, directions=list(dirs), source=source, confidence=0.9)


# straight east-west road at lat 37.0 from lon -122.00 to -121.99 (~890 m)
ROUTE = [(37.0, -122.00), (37.0, -121.995), (37.0, -121.99)]


def test_geo_basics():
    assert abs(haversine((0, 0), (0, 1)) - 111_195) < 50
    assert abs(bearing((0, 0), (1, 0)) - 0) < 1e-6
    assert abs(bearing((0, 0), (0, 1)) - 90) < 1e-6
    assert angle_diff(350, 10) == 20
    d, c, t = point_segment((37.0003, -121.997), (37.0, -122.0), (37.0, -121.99))
    assert 30 < d < 36 and 0 < t < 1


def test_direction_parsing():
    assert model.parse_directions({"camera:direction": "90"}) == [90.0]
    assert model.parse_directions({"direction": "NE;270"}) == [45.0, 270.0]
    assert model.parse_directions({"direction": "350-10"}) == [0.0]
    assert model.parse_directions({"direction": "junk"}) == []


def test_from_osm_vendor_kind():
    el = {"type": "node", "id": 1, "lat": 1, "lon": 2,
          "tags": {"man_made": "surveillance", "surveillance:type": "ALPR", "manufacturer": "Flock Safety", "direction": "180"}}
    f = model.from_osm(el)
    assert f["properties"]["kind"] == "alpr"
    assert f["properties"]["vendor"] == "flock"
    assert f["properties"]["id"] == "osm:node/1"
    assert f["geometry"]["coordinates"] == [2, 1]


def test_exposure_hits_and_fov():
    near_facing = cam(37.0002, -121.997, dirs=[180])   # ~22 m north, facing the road
    near_away = cam(37.0002, -121.996, dirs=[0])       # ~22 m north, facing away
    near_nodir = cam(36.9998, -121.993)                # ~22 m south, unknown direction
    far = cam(37.01, -121.995)                         # ~1.1 km away
    rep = score(ROUTE, [near_facing, near_away, near_nodir, far])
    ids = {h.camera["properties"]["id"] for h in rep.hits}
    assert near_facing["properties"]["id"] in ids
    assert near_nodir["properties"]["id"] in ids
    assert near_away["properties"]["id"] not in ids
    assert far["properties"]["id"] not in ids
    # hits ordered along the route
    assert [h.along_m for h in rep.hits] == sorted(h.along_m for h in rep.hits)
    d = rep.to_dict()
    assert d["counts"] == {"alpr": 2}
    json.dumps(d)


def test_merge_dedup_prefers_osm():
    a = cam(37.0, -122.0, source="osm")
    b = cam(37.00005, -122.0, source="scan", vendor=None)  # ~5 m away
    c = cam(37.01, -122.0, source="scan")
    out = merge([[b, c], [a]])
    assert len(out) == 2
    kept = next(f for f in out if f["properties"]["source"] == "osm")
    assert b["properties"]["id"] in kept["properties"]["corroborated_by"]


def test_avoid_exports():
    cams = [cam(37.0, -122.0), cam(37.0, -121.99, kind="camera")]
    v = avoid.valhalla(cams)
    assert len(v["exclude_polygons"]) == 1 and len(v["exclude_polygons"][0]) == 5
    assert avoid.valhalla(cams, mode="locations")["exclude_locations"] == [{"lat": 37.0, "lon": -122.0}]
    g = avoid.graphhopper(cams)["custom_model"]
    assert g["priority"][0]["if"] == "in_cam0"
    assert len(g["areas"]["features"]) == 1
    assert avoid.brouter(cams) == "-122.000000,37.000000,30"


def test_signature_matching():
    s = Signature({"id": "x", "radio": "wifi", "match": {"mac_prefix": ["aa:bb:cc"], "ssid_regex": "^Cam"}})
    assert match({"radio": "wifi", "mac": "AA:BB:CC:01:02:03", "ssid": "Cam-1"}, [s])
    assert not match({"radio": "wifi", "mac": "AA:BB:CD:01:02:03", "ssid": "Cam-1"}, [s])
    assert not match({"radio": "wifi", "mac": "AA:BB:CC:01:02:03", "ssid": None}, [s])
    assert not match({"radio": "ble", "mac": "AA:BB:CC:01:02:03", "ssid": "Cam-1"}, [s])
    u = Signature({"id": "u", "radio": "ble", "match": {"service_uuids": ["180a"]}})
    assert match({"radio": "ble", "service_uuids": ["0000180A-0000-1000-8000-00805F9B34FB"]}, [u])


def test_bundled_signatures_hit_published_examples():
    from ghostmap import signatures
    from ghostmap.scan import ie_fingerprint

    sigs = signatures.load()

    def ids(obs):
        return {s.id for s in signatures.match(obs, sigs)}

    fp = ie_fingerprint([(0, b""), (2, b""), (12, b""), (127, b""), (221, bytes.fromhex("506f9a16030103")),
                         (45, b""), (191, b""), (221, bytes.fromhex("0050f208000000"))])
    assert fp == "2,12,127,221:506f9a16030103,45,191,221:0050f208000000"
    assert "flock-probe-ie-fingerprint" in ids({"radio": "wifi", "frame": "probe", "ssid": None, "mac": "70:C9:4E:00:00:01", "ie": fp})
    # same IEs but a directed probe (non-empty SSID) must not match
    assert "flock-probe-ie-fingerprint" not in ids({"radio": "wifi", "frame": "probe", "ssid": "home", "ie": fp})
    assert "flock-wifi-oui" in ids({"radio": "wifi", "mac": "b4:1e:52:aa:bb:cc"})
    assert "flock-softap-ssid" in ids({"radio": "wifi", "mac": "x", "ssid": "Flock-A1B2C3"})
    assert "flock-softap-ssid" not in ids({"radio": "wifi", "mac": "x", "ssid": "Flocking-Birds"})
    assert "flock-battery-name" in ids({"radio": "ble", "mac": "x", "name": "Penguin-1234567890"})
    assert "flock-battery-name" not in ids({"radio": "ble", "mac": "x", "name": "1234567890"})
    assert "axon-bwcdevice" in ids({"radio": "ble", "mac": "x", "service_data": [b"ECIVEDCWB".hex()]})  # reversed
    assert "flock-battery-mfg-serial" not in ids({"radio": "ble", "mac": "x", "company_ids": [0x09C8], "mfg_data": ["00"]})
    assert ids({"radio": "ble", "mac": "x", "service_uuids": ["0000180a-0000-1000-8000-00805f9b34fb"]}) == set()
