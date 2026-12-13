"""Merge camera layers from several sources, de-duplicating nearby points."""
from __future__ import annotations

from .geo import GridIndex
from .model import latlon

SOURCE_RANK = {"osm": 3, "manual": 2, "atlas": 2, "scan": 1}


def merge(layers: list[list[dict]], radius_m: float = 20.0) -> list[dict]:
    """Higher-ranked sources win; a lower-ranked point within radius_m of a
    kept point of the same kind is folded in (its source noted as corroboration)."""
    allf = [f for layer in layers for f in layer]
    allf.sort(key=lambda f: (-SOURCE_RANK.get(f["properties"]["source"], 0), -f["properties"]["confidence"]))
    idx = GridIndex()
    kept: list[dict] = []
    for f in allf:
        p = latlon(f)
        dup = None
        for _, other in idx.near(p, radius_m):
            if other["properties"]["kind"] == f["properties"]["kind"] or "other" in (other["properties"]["kind"], f["properties"]["kind"]):
                dup = other
                break
        if dup is not None:
            corr = dup["properties"].setdefault("corroborated_by", [])
            if f["properties"]["id"] not in corr:
                corr.append(f["properties"]["id"])
            dup["properties"]["confidence"] = min(1.0, dup["properties"]["confidence"] + 0.05)
            if not dup["properties"].get("vendor") and f["properties"].get("vendor"):
                dup["properties"]["vendor"] = f["properties"]["vendor"]
            continue
        kept.append(f)
        idx.add(p, f)
    return kept
