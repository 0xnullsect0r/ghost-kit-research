"""Passive scanners that feed observations to the signature matcher.

Backends (all receive-only; nothing here transmits anything beyond what a
normal Wi-Fi/BLE scan does, and nothing jams or connects to devices):

  nmcli    Wi-Fi beacons via NetworkManager.  No root.  Sees only access
           points, not client probe requests.
  ble      BLE advertisements via `bleak` (pip install ghostmap[ble]).
  monitor  802.11 beacons + probe requests from a monitor-mode interface via
           scapy (root, and a spare adapter: monitor mode takes the card
           off your network).  Needed for devices that only probe.
  serial   Read observations from the ghostsensor ESP32 firmware
           (firmware/ghostsensor) over USB: promiscuous Wi-Fi (probe
           requests included) + passive BLE, no root, no second adapter.
  jsonl    Replay observations from a file (Kismet/Android exports, tests).
"""
from __future__ import annotations

import asyncio
import json
import shutil
import socket
import subprocess
import time
from typing import Iterator


def _split_nmcli(line: str) -> list[str]:
    out, cur, esc = [], [], False
    for ch in line:
        if esc:
            cur.append(ch)
            esc = False
        elif ch == "\\":
            esc = True
        elif ch == ":":
            out.append("".join(cur))
            cur = []
        else:
            cur.append(ch)
    out.append("".join(cur))
    return out


def nmcli_once() -> list[dict]:
    if not shutil.which("nmcli"):
        raise RuntimeError("nmcli not found")
    res = subprocess.run(
        ["nmcli", "-t", "-f", "BSSID,SSID,SIGNAL,CHAN", "dev", "wifi", "list", "--rescan", "yes"],
        capture_output=True, text=True, timeout=60,
    )
    obs = []
    now = time.time()
    for line in res.stdout.splitlines():
        parts = _split_nmcli(line)
        if len(parts) < 4:
            continue
        bssid, ssid, signal, chan = parts[:4]
        obs.append({"radio": "wifi", "frame": "beacon", "mac": bssid, "ssid": ssid or None,
                    "rssi": int(signal) if signal.isdigit() else None, "chan": chan, "ts": now})
    return obs


def ble_once(seconds: float = 8.0) -> list[dict]:
    try:
        from bleak import BleakScanner  # type: ignore
    except ImportError as exc:
        raise RuntimeError("BLE backend needs `pip install bleak`") from exc

    async def run():
        found = await BleakScanner.discover(timeout=seconds, return_adv=True)
        now = time.time()
        out = []
        for addr, (dev, adv) in found.items():
            mfg = adv.manufacturer_data or {}
            out.append({
                "radio": "ble", "frame": "adv", "mac": addr, "name": adv.local_name or dev.name,
                "service_uuids": list(adv.service_uuids or []) + list((adv.service_data or {}).keys()),
                "company_ids": list(mfg.keys()),
                "mfg_data": [bytes(v).hex() for v in mfg.values()],
                "service_data": [bytes(v).hex() for v in (adv.service_data or {}).values()],
                "rssi": adv.rssi, "ts": now,
            })
        return out

    return asyncio.run(run())


def ie_fingerprint(elements) -> str:
    """Wi-Fi information-element fingerprint in the flock-you / RF Sentinel
    format: element IDs in order, SSID (0) skipped, vendor elements (221)
    as "221:" + first <=8 payload bytes in hex.  `elements` is an iterable
    of (id, payload_bytes)."""
    parts = []
    for eid, info in elements:
        if eid == 0:
            continue
        parts.append(f"221:{bytes(info[:8]).hex()}" if eid == 221 else str(eid))
    return ",".join(parts)


def monitor_stream(iface: str) -> Iterator[dict]:
    try:
        from scapy.all import Dot11, Dot11Beacon, Dot11Elt, Dot11ProbeReq, sniff  # type: ignore
    except ImportError as exc:
        raise RuntimeError("monitor backend needs `pip install scapy` and root") from exc
    import queue
    import threading

    q: queue.Queue = queue.Queue()

    def handle(pkt):
        if not pkt.haslayer(Dot11):
            return
        if pkt.haslayer(Dot11Beacon):
            frame, mac = "beacon", pkt[Dot11].addr2
        elif pkt.haslayer(Dot11ProbeReq):
            frame, mac = "probe", pkt[Dot11].addr2
        else:
            return
        ssid = None
        elements = []
        el = pkt.getlayer(Dot11Elt)
        while el is not None:
            if el.ID == 0 and ssid is None:
                ssid = el.info.decode(errors="replace") or None
            elements.append((el.ID, bytes(el.info or b"")))
            el = el.payload.getlayer(Dot11Elt)
        rssi = getattr(pkt, "dBm_AntSignal", None)
        q.put({"radio": "wifi", "frame": frame, "mac": mac, "ssid": ssid, "ie": ie_fingerprint(elements),
               "rssi": rssi, "ts": time.time()})

    threading.Thread(target=lambda: sniff(iface=iface, prn=handle, store=False), daemon=True).start()
    while True:
        yield q.get()


def serial_stream(port: str, baud: int = 115200) -> Iterator[dict]:
    """Yield observations from a ghostsensor on `port` (stdlib only: termios)."""
    import os
    import termios
    import tty

    fd = os.open(port, os.O_RDONLY | os.O_NOCTTY)
    try:
        tty.setraw(fd)
        attrs = termios.tcgetattr(fd)
        speed = getattr(termios, f"B{baud}", termios.B115200)
        attrs[4] = attrs[5] = speed
        termios.tcsetattr(fd, termios.TCSANOW, attrs)
        buf = b""
        while True:
            chunk = os.read(fd, 4096)
            if not chunk:
                time.sleep(0.05)
                continue
            buf += chunk
            *lines, buf = buf.split(b"\n")
            for ln in lines:
                ln = ln.strip()
                if not ln.startswith(b"{"):
                    continue
                try:
                    obs = json.loads(ln)
                except json.JSONDecodeError:
                    continue  # partial line after reset
                if "radio" in obs:
                    obs.setdefault("ts", time.time())
                    yield obs
    finally:
        os.close(fd)


def jsonl_stream(path: str) -> Iterator[dict]:
    with open(path) as fh:
        for line in fh:
            line = line.strip()
            if line:
                yield json.loads(line)


class Gpsd:
    """Minimal gpsd client (stdlib).  Returns last (lat, lon) or None."""

    def __init__(self, host="127.0.0.1", port=2947):
        self.sock = socket.create_connection((host, port), timeout=2)
        self.sock.sendall(b'?WATCH={"enable":true,"json":true}\n')
        self.sock.setblocking(False)
        self.buf = b""
        self.fix = None

    def poll(self):
        try:
            while True:
                chunk = self.sock.recv(65536)
                if not chunk:
                    break
                self.buf += chunk
        except BlockingIOError:
            pass
        *lines, self.buf = self.buf.split(b"\n")
        for ln in lines:
            try:
                msg = json.loads(ln)
            except json.JSONDecodeError:
                continue
            if msg.get("class") == "TPV" and msg.get("mode", 0) >= 2 and "lat" in msg:
                self.fix = (msg["lat"], msg["lon"])
        return self.fix
