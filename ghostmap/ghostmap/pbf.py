"""Read surveillance nodes/ways straight from an OSM .osm.pbf extract.

Pure standard library (zlib + a minimal protobuf decoder), so ghostmap can
build its map from a Geofabrik extract with no Overpass server and no
osmium.  Speed trick: every PrimitiveBlock carries its own string table;
if the table doesn't contain the tag key we filter on, nothing in that
block can match and we skip it without decoding a single node.  In practice
>99% of blocks are skipped, so a state extract takes seconds to minutes.

Format reference: https://wiki.openstreetmap.org/wiki/PBF_Format
"""
from __future__ import annotations

import struct
import zlib
from typing import Callable, Iterator

# ---------------------------------------------------------------- protobuf


def _varint(buf: bytes, pos: int) -> tuple[int, int]:
    result = shift = 0
    while True:
        b = buf[pos]
        pos += 1
        result |= (b & 0x7F) << shift
        if b < 0x80:
            return result, pos
        shift += 7


def _zigzag(n: int) -> int:
    return (n >> 1) ^ -(n & 1)


def _fields(buf: bytes) -> Iterator[tuple[int, int, object]]:
    """Yield (field_number, wire_type, value).  Length-delimited values are
    memoryview slices; varints are ints."""
    pos, end = 0, len(buf)
    mv = memoryview(buf)
    while pos < end:
        key, pos = _varint(buf, pos)
        fn, wt = key >> 3, key & 7
        if wt == 0:
            val, pos = _varint(buf, pos)
        elif wt == 2:
            ln, pos = _varint(buf, pos)
            val = mv[pos:pos + ln]
            pos += ln
        elif wt == 1:
            val = buf[pos:pos + 8]
            pos += 8
        elif wt == 5:
            val = buf[pos:pos + 4]
            pos += 4
        else:
            raise ValueError(f"unsupported wire type {wt}")
        yield fn, wt, val


def _packed(buf) -> list[int]:
    buf = bytes(buf)
    out, pos, end = [], 0, len(buf)
    while pos < end:
        v, pos = _varint(buf, pos)
        out.append(v)
    return out


def _packed_sint(buf) -> list[int]:
    return [_zigzag(v) for v in _packed(buf)]


def _delta(vals: list[int]) -> list[int]:
    acc, out = 0, []
    for v in vals:
        acc += v
        out.append(acc)
    return out


# ---------------------------------------------------------------- blobs


def _blobs(path) -> Iterator[tuple[str, bytes]]:
    with open(path, "rb") as fh:
        while True:
            head = fh.read(4)
            if len(head) < 4:
                return
            (hlen,) = struct.unpack(">I", head)
            hdr = fh.read(hlen)
            btype, dsize = "", 0
            for fn, _, v in _fields(hdr):
                if fn == 1:
                    btype = bytes(v).decode()
                elif fn == 3:
                    dsize = v
            blob = fh.read(dsize)
            raw = None
            for fn, _, v in _fields(blob):
                if fn == 1:
                    raw = bytes(v)
                elif fn == 3:
                    raw = zlib.decompress(bytes(v))
                elif fn in (4, 6, 7):
                    raise RuntimeError("lzma/lz4/zstd PBF blobs not supported; use a zlib extract (Geofabrik is zlib)")
            yield btype, raw or b""


# ---------------------------------------------------------------- blocks


class _Block:
    def __init__(self, data: bytes):
        self.strings: list[str] = []
        self.groups = []
        self.gran, self.lat_off, self.lon_off = 100, 0, 0
        for fn, _, v in _fields(data):
            if fn == 1:
                self.strings = [bytes(s).decode("utf-8", "replace") for f2, _, s in _fields(bytes(v)) if f2 == 1]
            elif fn == 2:
                self.groups.append(v)
            elif fn == 17:
                self.gran = v
            elif fn == 19:
                self.lat_off = v
            elif fn == 20:
                self.lon_off = v

    def coord(self, lat: int, lon: int) -> tuple[float, float]:
        return (1e-9 * (self.lat_off + self.gran * lat), 1e-9 * (self.lon_off + self.gran * lon))

    def tags(self, keys, vals) -> dict:
        s = self.strings
        return {s[k]: s[v] for k, v in zip(keys, vals)}


def _string_table_only(data: bytes) -> list[str]:
    for fn, _, v in _fields(data):
        if fn == 1:
            return [bytes(s).decode("utf-8", "replace") for f2, _, s in _fields(bytes(v)) if f2 == 1]
    return []


def default_predicate(all_cameras: bool = False) -> tuple[set[str], Callable[[dict], bool]]:
    """Return (required string-table keys, tag predicate), mirroring overpass.py."""
    if all_cameras:
        return {"man_made", "surveillance:type"}, lambda t: t.get("man_made") == "surveillance" or "surveillance:type" in t
    wanted = {"ALPR", "alpr", "gunshot_detector"}
    return {"surveillance:type"}, lambda t: t.get("surveillance:type") in wanted


def read(path, *, all_cameras: bool = False, log=lambda *a: None) -> list[dict]:
    """Return Overpass-shaped elements: nodes with lat/lon, ways with center."""
    need, pred = default_predicate(all_cameras)
    nodes: list[dict] = []
    ways: list[dict] = []          # matched ways, refs kept for pass 2
    blocks = skipped = 0
    for btype, data in _blobs(path):
        if btype != "OSMData":
            continue
        blocks += 1
        if not need & set(_string_table_only(data)):
            skipped += 1
            continue
        blk = _Block(data)
        for g in blk.groups:
            for fn, _, v in _fields(bytes(g)):
                if fn == 1:      # plain Node
                    nid = lat = lon = 0
                    keys = vals = []
                    for f2, _, x in _fields(bytes(v)):
                        if f2 == 1:
                            nid = _zigzag(x)
                        elif f2 == 2:
                            keys = _packed(x)
                        elif f2 == 3:
                            vals = _packed(x)
                        elif f2 == 8:
                            lat = _zigzag(x)
                        elif f2 == 9:
                            lon = _zigzag(x)
                    t = blk.tags(keys, vals)
                    if pred(t):
                        la, lo = blk.coord(lat, lon)
                        nodes.append({"type": "node", "id": nid, "lat": la, "lon": lo, "tags": t})
                elif fn == 2:    # DenseNodes
                    ids = lats = lons = kv = []
                    for f2, _, x in _fields(bytes(v)):
                        if f2 == 1:
                            ids = _delta(_packed_sint(x))
                        elif f2 == 8:
                            lats = _delta(_packed_sint(x))
                        elif f2 == 9:
                            lons = _delta(_packed_sint(x))
                        elif f2 == 10:
                            kv = _packed(x)
                    i = j = 0
                    while i < len(ids) and j <= len(kv):
                        keys, vals = [], []
                        while j < len(kv) and kv[j] != 0:
                            keys.append(kv[j])
                            vals.append(kv[j + 1])
                            j += 2
                        j += 1
                        if keys:
                            t = blk.tags(keys, vals)
                            if pred(t):
                                la, lo = blk.coord(lats[i], lons[i])
                                nodes.append({"type": "node", "id": ids[i], "lat": la, "lon": lo, "tags": t})
                        i += 1
                elif fn == 3:    # Way
                    wid, keys, vals, refs = 0, [], [], []
                    for f2, _, x in _fields(bytes(v)):
                        if f2 == 1:
                            wid = x
                        elif f2 == 2:
                            keys = _packed(x)
                        elif f2 == 3:
                            vals = _packed(x)
                        elif f2 == 8:
                            refs = _delta(_packed_sint(x))
                    t = blk.tags(keys, vals)
                    if pred(t):
                        ways.append({"type": "way", "id": wid, "tags": t, "_refs": refs})
    log(f"  {blocks} blocks, {skipped} skipped by string table, {len(nodes)} nodes + {len(ways)} ways matched")
    if ways:
        _resolve_way_centers(path, ways, log)
    return nodes + [w for w in ways if "center" in w]


def _resolve_way_centers(path, ways: list[dict], log) -> None:
    """Second pass: fetch coordinates of the (few) nodes our ways reference."""
    want = {r for w in ways for r in w["_refs"]}
    coords: dict[int, tuple[float, float]] = {}
    for btype, data in _blobs(path):
        if btype != "OSMData":
            continue
        blk = _Block(data)
        for g in blk.groups:
            for fn, _, v in _fields(bytes(g)):
                if fn == 2:
                    ids = lats = lons = []
                    for f2, _, x in _fields(bytes(v)):
                        if f2 == 1:
                            ids = _delta(_packed_sint(x))
                        elif f2 == 8:
                            lats = _delta(_packed_sint(x))
                        elif f2 == 9:
                            lons = _delta(_packed_sint(x))
                    if ids and (ids[0] > max(want) or ids[-1] < min(want)):
                        continue
                    for k, nid in enumerate(ids):
                        if nid in want:
                            coords[nid] = blk.coord(lats[k], lons[k])
                elif fn == 1:
                    nid = lat = lon = 0
                    for f2, _, x in _fields(bytes(v)):
                        if f2 == 1:
                            nid = _zigzag(x)
                        elif f2 == 8:
                            lat = _zigzag(x)
                        elif f2 == 9:
                            lon = _zigzag(x)
                    if nid in want:
                        coords[nid] = blk.coord(lat, lon)
        if len(coords) == len(want):
            break
    for w in ways:
        pts = [coords[r] for r in w.pop("_refs") if r in coords]
        if pts:
            w["center"] = {"lat": sum(p[0] for p in pts) / len(pts), "lon": sum(p[1] for p in pts) / len(pts)}
    log(f"  resolved {sum(1 for w in ways if 'center' in w)}/{len(ways)} way centers")
