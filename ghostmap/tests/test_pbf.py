"""Round-trip test: hand-encode a tiny PBF and read it back."""
import struct
import zlib

from ghostmap import pbf


def vint(n):
    out = bytearray()
    while True:
        b = n & 0x7F
        n >>= 7
        if n:
            out.append(b | 0x80)
        else:
            out.append(b)
            return bytes(out)


def zz(n):
    return (n << 1) ^ (n >> 63)


def fld(fn, payload):  # length-delimited
    return vint(fn << 3 | 2) + vint(len(payload)) + payload


def fvar(fn, n):
    return vint(fn << 3) + vint(n)


def packed(vals):
    return b"".join(vint(v) for v in vals)


def deltas(vals):
    prev, out = 0, []
    for v in vals:
        out.append(v - prev)
        prev = v
    return out


def blob(btype, data):
    b = fld(3, zlib.compress(data)) + fvar(2, len(data))
    h = fld(1, btype.encode()) + fvar(3, len(b))
    return struct.pack(">I", len(h)) + h + b


def make_pbf(path):
    strings = [b"", b"surveillance:type", b"ALPR", b"man_made", b"surveillance", b"highway", b"stop", b"direction", b"90"]
    st = b"".join(fld(1, s) for s in strings)
    # dense nodes: id 10 (ALPR, direction 90), 11 (highway=stop), 12 (no tags), 13..14 way nodes
    ids = [10, 11, 12, 13, 14]
    lats = [370000000, 370001000, 370002000, 370010000, 370012000]   # granularity 100 -> 1e-7 deg units
    lons = [-1220000000, -1220001000, -1220002000, -1220010000, -1220012000]
    kv = [1, 2, 3, 4, 7, 8, 0, 5, 6, 0, 0, 0, 0]
    dense = (fld(1, packed(zz(d) for d in deltas(ids))) + fld(8, packed(zz(d) for d in deltas(lats)))
             + fld(9, packed(zz(d) for d in deltas(lons))) + fld(10, packed(kv)))
    way = fvar(1, 99) + fld(2, packed([1])) + fld(3, packed([2])) + fld(8, packed(zz(d) for d in deltas([13, 14])))
    group1 = fld(2, dense)
    group2 = fld(3, way)
    block = fld(1, st) + fld(2, group1) + fld(2, group2)
    # a second block with no relevant strings, to exercise the skip path
    other = fld(1, fld(1, b"") + fld(1, b"name")) + fld(2, fld(2, fld(1, packed([zz(1)])) + fld(8, packed([0])) + fld(9, packed([0]))))
    header = fld(4, b"OsmSchema-V0.6")
    with open(path, "wb") as fh:
        fh.write(blob("OSMHeader", header) + blob("OSMData", block) + blob("OSMData", other))


def test_pbf_reader(tmp_path):
    p = tmp_path / "t.osm.pbf"
    make_pbf(p)
    logs = []
    els = pbf.read(p, log=logs.append)
    assert "1 skipped" in logs[0]
    by = {(e["type"], e["id"]): e for e in els}
    assert set(by) == {("node", 10), ("way", 99)}
    n = by[("node", 10)]
    assert abs(n["lat"] - 37.0) < 1e-9 and abs(n["lon"] + 122.0) < 1e-9
    assert n["tags"] == {"surveillance:type": "ALPR", "man_made": "surveillance", "direction": "90"}
    w = by[("way", 99)]
    assert abs(w["center"]["lat"] - 37.0011) < 1e-9
    assert abs(w["center"]["lon"] + 122.0011) < 1e-9
    # all-cameras mode also catches nothing extra here (node 11 is a stop sign)
    assert {e["id"] for e in pbf.read(p, all_cameras=True)} == {10, 99}
