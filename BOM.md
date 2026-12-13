# Ghost Kit bill of materials

Prices are rough US street prices as of December 2026. Nothing here is
endorsed or sponsored. The rating column links each item to the measure it
serves in [RATINGS.md](RATINGS.md). **Most of the protection in Ghost Kit
is free** (settings, opt-outs, habits). Hardware is listed last within each
layer for that reason.

Legend: ★ = core (buy first) · ○ = optional · ✗ = skip (doesn't work or isn't legal)

## Tier 0: free, do first (≈ $0)

| | Item / action | Layer | Rating | Notes |
|---|---|---|---|---|
| ★ | CA Delete Act **DROP** request (CA residents) | Money/ID | 4/5 | One request covers every registered data broker. Brokers have had to process them since 2026-08-01 |
| ★ | Credit freezes: Equifax, Experian, TransUnion, Innovis, ChexSystems, NCTUE, LexisNexis | Money/ID | 4/5 (fraud) | Free by law |
| ★ | Global Privacy Control in your browser | Online | 2–3/5 | Legally binding in California |
| ★ | Phone: ad ID off, location only "while using", remove ad-supported apps | Phone | 3–4/5 | |
| ★ | Smart TV never connected to the internet | Home | 5/5 | Use an external streamer you control |
| ★ | Signal for messaging; set a username and hide your number | Online | 4–5/5 content | Doesn't hide location |
| ★ | Opt out of connected-car data sharing (automaker app or portal) | Vehicle | 3/5 | |
| ★ | Venmo / Cash App set to private | Money/ID | 3/5 | |
| ★ | ghostmap camera map exported to OsmAnd / Organic Maps | Vehicle | 2/5 | `ghostmap fetch` + `export` |
| ★ | Leave the phone home for sensitive trips | Phone | 5/5 | The strongest single measure, and free |

## Tier 1: personal kit (≈ $100–$600)

| | Item | Approx. cost | Layer | Rating | Notes |
|---|---|---|---|---|---|
| ★ | Google Pixel (8a / 9a or newer, still receiving updates) + **GrapheneOS** | $300–$550 | Phone | 4/5 | Per-connection MAC randomization, LTE-only mode, sensor toggles, no Google by default |
| ★ | Faraday bag, **tested yourself** (e.g. Mission Darkness, ~$30–$80) | $30–$80 | Phone | 5/5 tested / 1/5 untested | Test it: call the phone and check Wi-Fi/BLE scans with the phone inside. Cheap bags often leak |
| ★ | Email alias service (SimpleLogin, addy.io, Apple Hide My Email) | $0–$36/yr | Money/ID | 4/5 | One alias per merchant |
| ★ | Plain, common-colored outer layers you can swap (two jackets/overshirts, a cap) | $40–$100 | Face/body | 3/5 vs re-ID | Changing outer layers out of camera view is one of the few *measured* wins |
| ○ | N95/KN95 masks + brimmed cap + sunglasses | $30 | Face/body | 3/5 vs face ID | Check local mask laws (LEGAL.md) |
| ○ | Mullvad VPN (pay with cash or Monero; no email needed) | €5/mo | Online | 3/5 | Hides traffic from your ISP, not from the sites you use |
| ○ | Private mailbox / CMRA (USPS Form 1583; real ID required) | $10–$30/mo | Money/ID | 3/5 | Keeps your home address off accounts |
| ○ | Second number (JMP.chat or a prepaid line) for merchants and 2FA | $0–$15/mo | Phone | 3/5 | |
| ○ | Toll-transponder shield bag (usually free from the toll agency) | $0–$10 | Vehicle | 2/5 | |
| ○ | Bicycle / transit card | varies | Vehicle | 4/5 | Taking the car out of a trip removes it from ALPR |
| ○ | IR-reflective glasses (e.g. Reflectacles) | ~$150 (unverified) | Face/body | 2/5 | **Night / IR cameras only.** Independent testing found them ineffective against daytime face recognition |
| ✗ | CV Dazzle makeup, "adversarial" clothing | $20–$300 | Face/body | 1/5 | Works only against specific old models, and makes you more memorable |
| ✗ | License plate covers, sprays, tints, flippers, "anti-ALPR" films | — | Vehicle | — | **Illegal in CA** (Veh. Code 5201, 5201.1 as amended by AB 1085, eff. 2026-01-01) and many states. Defeated by IR illumination and vehicle fingerprinting anyway |
| ✗ | Cell, GPS or Wi-Fi jammers | — | Phone | — | **Federal crime** (47 U.S.C. 302a, 333). Also endangers 911 calls |
| ✗ | Cheap untested "RFID/Faraday" pouches | $5–$15 | Phone | 1/5 | Usually leak |

## Tier 2: detection and mapping kit (≈ $60–$250)

This is the hardware for ghostmap and for contributing to the shared camera map.

| | Item | Approx. cost | Purpose | Notes |
|---|---|---|---|---|
| ★ | **Seeed XIAO ESP32-S3** (or the OUI-Spy board) running flock-you / SignalSweep | $8–$40 | Flock probe-request detection | Since late 2025 the reliable Flock signal is a Wi-Fi probe that phones can't see; an ESP32 in promiscuous mode can |
| ★ | USB GPS receiver (u-blox 7/8 class) + gpsd | $15–$30 | Geotag hits, `ghostmap watch` alerts | |
| ○ | Monitor-mode USB Wi-Fi adapter (MT7612U / MT7921AU chipset, e.g. Alfa AWUS036ACM) | $35–$60 | `ghostmap scan --backend monitor` on a laptop or Pi | Use a *second* adapter so your normal Wi-Fi stays connected |
| ○ | Raspberry Pi 5 (or an old laptop) | $60–$120 | Always-on in-car scanner and logger | |
| ○ | Rayhunter (EFF) on a supported mobile hotspot (e.g. Orbic RC400L) | $20–$40 | IMSI-catcher (cell-site simulator) *awareness* | 1/5 protection, 3/5 awareness. EFF says it may miss some US police techniques |
| ○ | Android phone with RF Sentinel (open source) or SØPHIA (closed source) | (existing) | BLE alerts for Axon body cams and Raven sensors | Stock phones can't see Flock probes |

## Tier 3: home (≈ $150–$1,000)

| | Item | Approx. cost | Rating | Notes |
|---|---|---|---|---|
| ★ | Router you control (OpenWrt-capable, or OPNsense/pfSense box) with an IoT VLAN that has no internet access | $0–$150 | 4/5 | |
| ★ | DNS blocking (Pi-hole / AdGuard Home on a Pi, or NextDNS) | $0–$40/yr | 3/5 | |
| ○ | Local-only cameras + **Frigate** NVR (mini PC) instead of Ring/Nest | $150–$1,000 | 5/5 | Keep cameras on the no-internet VLAN. Mind Penal Code 632 for audio |
| ○ | Remove smart speakers (Echo voice is cloud-only since 2025-03-28) | $0 | 5/5 | |
| ○ | Tails USB stick (8 GB+) | $10 | 4/5 | For sessions that must leave nothing behind |
| ○ | Append `_nomap` to your Wi-Fi SSID | $0 | 2/5 | Opts your access point out of Apple and Google Wi-Fi geolocation |

## Suggested bundles

| Bundle | Contents | Approx. total |
|---|---|---|
| **Baseline** | All of Tier 0 | $0 |
| **Daily carry** | Pixel + GrapheneOS, tested Faraday bag, alias service, swap layers | $400–$700 |
| **Sensitive trip** | Phone left home (or bagged), transit or bike, cash, swap layer, ghostmap-planned route | $0 beyond daily carry |
| **Mapper** | XIAO ESP32-S3 (flock-you) + USB GPS + laptop or Pi running ghostmap | $60–$200 |
