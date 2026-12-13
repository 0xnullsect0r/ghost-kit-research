"""RF signature matching.

A signature is a JSON object:

  {
    "id": "flock-wifi-oui-example",
    "vendor": "flock", "kind": "alpr", "radio": "wifi" | "ble",
    "match": {                       # every key present must match (AND)
      "mac_prefix": ["AA:BB:CC"],    # OUI or longer prefix, any of
      "ssid_regex": "^Flock-",       # Wi-Fi SSID (beacon or probe)
      "name_regex": "^FS Ext",       # BLE local name
      "service_uuids": ["...."],     # BLE: any advertised UUID in list
      "company_ids": [2504],         # BLE manufacturer data company id, any of
      "frame": "probe",              # Wi-Fi frame type: beacon | probe
      "ssid_empty": true,            # wildcard probe (zero-length SSID)
      "ie_prefix": "2,12,127,221:506f9a16030103",   # IE fingerprint prefix
      "payload_regex": "BWCDEVICE",  # regex over ASCII-decoded service/mfg data
      "mfg_regex": "^TN\\d+"           # regex over ASCII of manufacturer data
    },
    "confidence": 0.6,               # how sure a single hit makes us
    "source": "https://...",         # where the value was published
    "notes": "caveats"
  }

Observations are dicts with keys: radio, mac, ssid, name, service_uuids,
company_ids, mfg_data / service_data (lists of hex strings), ie (Wi-Fi IE
fingerprint, see scan.ie_fingerprint), rssi, ts, frame ("beacon"/"probe"/"adv").
"""
from __future__ import annotations

import json
import re
from importlib import resources
from pathlib import Path


def _norm_mac(m: str | None) -> str:
    return (m or "").upper().replace("-", ":")


def _ascii(hexstr: str) -> str:
    try:
        return bytes.fromhex(hexstr).decode("latin-1")
    except ValueError:
        return ""


def _norm_uuid(u: str) -> str:
    u = u.lower()
    if re.fullmatch(r"[0-9a-f]{4}", u):  # 16-bit short form
        return f"0000{u}-0000-1000-8000-00805f9b34fb"
    return u


class Signature:
    def __init__(self, d: dict):
        self.raw = d
        self.id = d["id"]
        self.radio = d["radio"]
        m = d.get("match", {})
        if not m:
            raise ValueError(f"signature {self.id}: empty match")
        self.mac_prefix = [_norm_mac(x) for x in m.get("mac_prefix", [])]
        self.ssid_re = re.compile(m["ssid_regex"]) if m.get("ssid_regex") else None
        self.name_re = re.compile(m["name_regex"]) if m.get("name_regex") else None
        self.uuids = {_norm_uuid(u) for u in m.get("service_uuids", [])}
        self.company_ids = {int(x, 16) if isinstance(x, str) else x for x in m.get("company_ids", [])}
        self.frame = m.get("frame")
        self.ssid_empty = m.get("ssid_empty")
        self.ie_prefix = m.get("ie_prefix")
        self.payload_re = re.compile(m["payload_regex"]) if m.get("payload_regex") else None
        self.mfg_re = re.compile(m["mfg_regex"]) if m.get("mfg_regex") else None
        known = {"mac_prefix", "ssid_regex", "name_regex", "service_uuids", "company_ids", "frame",
                 "ssid_empty", "ie_prefix", "payload_regex", "mfg_regex"}
        if set(m) - known:
            raise ValueError(f"signature {self.id}: unknown match keys {set(m) - known}")

    def matches(self, obs: dict) -> bool:
        if obs.get("radio") != self.radio:
            return False
        if self.mac_prefix and not any(_norm_mac(obs.get("mac")).startswith(p) for p in self.mac_prefix):
            return False
        if self.ssid_re and not (obs.get("ssid") and self.ssid_re.search(obs["ssid"])):
            return False
        if self.name_re and not (obs.get("name") and self.name_re.search(obs["name"])):
            return False
        if self.uuids and not (self.uuids & {_norm_uuid(u) for u in obs.get("service_uuids") or []}):
            return False
        if self.company_ids and not (self.company_ids & set(obs.get("company_ids") or [])):
            return False
        if self.frame and obs.get("frame") != self.frame:
            return False
        if self.ssid_empty is not None and (not obs.get("ssid")) != self.ssid_empty:
            return False
        if self.ie_prefix and not (obs.get("ie") or "").startswith(self.ie_prefix):
            return False
        if self.mfg_re and not any(self.mfg_re.search(_ascii(h)) for h in obs.get("mfg_data") or []):
            return False
        if self.payload_re:
            blobs = [_ascii(h) for h in (obs.get("mfg_data") or []) + (obs.get("service_data") or [])]
            blobs += [b[::-1] for b in blobs]  # some firmwares emit it byte-reversed
            if not any(self.payload_re.search(b) for b in blobs):
                return False
        return True


def load(path: str | Path | None = None) -> list[Signature]:
    if path is None:
        text = resources.files("ghostmap.data").joinpath("signatures.json").read_text()
    else:
        text = Path(path).read_text()
    doc = json.loads(text)
    return [Signature(d) for d in doc["signatures"]]


def match(obs: dict, sigs: list[Signature]) -> list[Signature]:
    return [s for s in sigs if s.matches(obs)]
