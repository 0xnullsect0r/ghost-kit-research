# Ghost Kit research synthesis

*Current as of December 2026. Every claim below is sourced in the per-layer
notes under [research/notes/](research/notes/). This file is the
argument; the notes are the evidence.*

## 1. The honest headline

No combination of legal consumer measures makes a person *invisible* to
US mass surveillance. What they can do is:

1. **Remove you from the cheapest, broadest dragnets.** These are ad-tech
   location data, broker dossiers, connected-car telemetry and smart-TV
   viewing logs. They are also the data agencies *buy* without a warrant.
2. **Break the links between dragnets.** A camera image is weak until it is
   joined to a phone ping, a plate read or a card swipe. Ghost Kit attacks
   the joins.
3. **Make a sensitive trip leave a thin, uncorrelated trail** if you plan it.

Measures that fail, ranked by how often people rely on them: plate covers
and sprays (illegal in California since 2026 and defeated by IR anyway),
"anti-AI" clothing and makeup, airplane mode as a privacy tool, cheap
Faraday pouches, free VPNs, hidden SSIDs, and "burner" phones used
alongside your real one.

## 2. The five layers

### 2.1 Phone and radios ([notes](research/notes/phone-radios.md))

A switched-on phone with a SIM is a location beacon *by design*. The
carrier knows which cell you're on whatever the settings say, and that data
is available to law enforcement, with a warrant after *Carpenter* (2018). The bigger
mass-surveillance problem is **app and ad-tech location data** sold through
brokers. ICE bought Penlink's Webloc for 2025–26. FTC orders against brokers
exempt law enforcement.

What works:
* **Leave the phone home (5/5)** or use a **tested** Faraday bag (5/5) for
  trips that matter. Nothing else comes close.
* **GrapheneOS on a Pixel (4/5)**, few apps, no location-permissioned ad
  apps, ad ID off. This removes the phone from the broker supply chain.
* **BLE/Wi-Fi hygiene (3/5).** Earbuds, watches and cars broadcast stable
  identifiers. Turn off "Wi-Fi/Bluetooth scanning" and forget old networks.
* **Signal** for content (4–5/5). It does nothing for location.
* **Rayhunter** (EFF) is for *awareness* of IMSI catchers, not protection.

Legal line: **jamming is a federal crime** (47 U.S.C. 302a, 333).
Receive-only scanning is fine.

Recent law: *Chatrie v. United States* (U.S. Supreme Court, June 2026) held
that obtaining Google Location History by geofence warrant is a Fourth
Amendment search. FISA 702 lapsed on 2026-06-12, but collection continues
under existing certifications into 2027, and reauthorization was stalled as of
mid-December 2026. California bills banning the sale of location data died
(AB 1355) or were vetoed (AB 1542).

### 2.2 Vehicle and plates ([notes](research/notes/vehicle-alpr.md))

ALPR networks (Flock, which dominates; Motorola/Vigilant; Genetec; Axon;
Rekor; plus DRN's repo-truck network) log every passing car. Flock's
**Vehicle Fingerprint** also searches by make, color, stickers and racks,
so an unreadable plate doesn't make you anonymous. Investigations in
2025–26 showed lookups across state lines feeding immigration enforcement.
Flock responded by pulling CA, IL and VA from its national lookup and
shortening default retention for new customers.

What works:
* **Not being in your car (4/5).** Transit, bike and walking avoid the
  plate entirely. This is the only way to leave the ALPR layer completely.
* **Shut off or opt out of telematics (3–4/5).** The car itself reports
  location to the manufacturer and, historically, to insurers through data
  brokers (the FTC's GM order). Ask the dealer to disable the cellular
  module, or drive an older car without a modem.
* **Route around mapped cameras (2/5).** `ghostmap exposure` / `avoid`
  and Blindspot do this. It helps on some trips, fails in dense coverage, and
  can't see mobile ALPR.
* **Plain car, no stickers (2/5)** against Vehicle Fingerprint.

What fails, and is illegal in California: covers, sprays, tints, flippers,
adversarial plate stickers (**Veh. Code 5201, 5201.1 as amended by
AB 1085, effective 2026-01-01**). Legally, an ALPR network has not been
held a Fourth Amendment search by any federal appeals court. *Schmidt v.
Norfolk* lost at trial in January 2026, and the appeal is set for argument
in January 2027.

### 2.3 Face and body ([notes](research/notes/face-body.md))

Face recognition is accurate on cooperative, frontal images and still good on
masked faces with modern algorithms (NIST reported best-in-class masked
error falling to about 2–5% by late 2020). The underrated threat is
**person re-identification by clothing**: about 99% accurate across cameras
in the same outfit and about 61–65% after a change. Flock's FreeForm search
lets police query video by clothing description.

What works:
* **Don't feed face search (4/5).** Don't post or tag face photos. Opt out of
  CBP and TSA face capture where US citizens are allowed to.
* **Change outer layers out of camera view (3/5).** This is the most
  evidence-backed physical countermeasure.
* **Mask + brim + sunglasses (3/5)** against face ID, but only 1/5 against
  re-ID, and it's conspicuous.
* IR-reflective glasses help only against IR/night cameras (2/5).

What fails: CV Dazzle and adversarial clothing (1/5). They were tuned to
specific old models and make you memorable.

Legal line: **mask laws.** California Penal Code 185 applies only during a
crime. New York's 2025 offense covers masking while committing a crime or
fleeing one. Nassau County has a mask ban. Virginia makes masking to conceal
identity a Class 6 felony (Va. Code 18.2-422; the medical exception needs a
physician's advice). Check [LEGAL.md](LEGAL.md) before you
travel.

### 2.4 Money and identity ([notes](research/notes/money-identity.md))

Card data, bank reporting under the Bank Secrecy Act (20.5M CTRs and 4.7M SARs
in FY2024), credit headers and people-search brokers. ICE uses LexisNexis
Accurint. Airlines' ARC sold travel records to CBP and ICE.

What works:
* **California DROP (4/5 for CA residents).** One request covers every
  registered broker, enforced since 2026-08-01.
* **Freeze all seven files (4/5 against fraud).**
* **Email aliases per merchant (4/5).**
* **Cash for sensitive purchases (3/5).** Never split transactions to avoid
  reporting thresholds: that is structuring (31 U.S.C. 5324), a crime even
  with clean money.
* **Safe at Home (5/5, if eligible).**
* LLCs and trusts give only partial anonymity in California (2/5).

### 2.5 Home and online ([notes](research/notes/home-online.md))

The home leaks through smart TVs (ACR captures what's on screen, including
HDMI inputs), cloud voice assistants (Echo is cloud-only since March 2025),
neighbors' Ring cameras (police requests through Axon), ISP metadata,
Wi-Fi geolocation databases, and USPS mail imaging.

What works: TV never online (5/5); no smart speakers (5/5); local-only
cameras such as Frigate (5/5); IoT VLAN with no internet (4/5); Tor/Tails
(4/5); hardened browser + uBlock Origin (4/5); Apple ADP (4/5, but
mail/contacts/calendar aren't covered); a paid no-account VPN (3/5);
`_nomap` (2/5).

Theater: free VPNs, anti-fingerprint add-ons on Chrome, hidden SSIDs.

## 3. Mapping and detection: why Ghost Kit builds its own ([notes](research/notes/mapping-detection.md))

The shared map of ALPRs lives in **OpenStreetMap**
(`man_made=surveillance` + `surveillance:type=ALPR`). That is the data
DeFlock shows, about 150k US cameras. Depending on one app (OsmAnd-DeFlock) means
depending on its release cycle and its geometry choices. **ghostmap** reads
OSM directly, merges your own sightings, and gives you the outputs that
matter: route exposure scores, router avoid-zones, GPX for any map app, gpsd
alerts, and a feed in the Blindspot route planner's schema.

RF detection has changed. Flock turned off its management hotspot
(~December 2025), and its battery packs stopped advertising over BLE
(~spring 2026). The signal that still works is a **wildcard Wi-Fi probe
with a distinctive IE fingerprint**. Phones can't see it, but an ESP32 or a
monitor-mode adapter can. BLE still works for **Axon body cams**
(`BWCDEVICE`, OUI 00:25:DF) and **Flock Raven** sensors. Most other ALPR
vendors have no published RF signature. RF detection is an *awareness* and
*mapping* tool: by the time you detect a camera, it has usually read your
plate.

OpenStreetMap had about 22k mapped ALPRs and about 490 gunshot
sensors mapped in California as of 2026-12-12 (`ghostmap fetch --state CA`). That is a floor: unmapped cameras are not counted.

## 4. The plan: a system of living

### Baseline (everyone, about a weekend, about $0)
1. DROP request (CA) or manual broker opt-outs; freeze seven files; prescreen opt-out.
2. Phone: remove ad-supported and location-hungry apps, ad ID off, Wi-Fi/BT
   scanning off, location "while using" only. GrapheneOS if you're buying a phone.
3. Browser with GPC on and uBlock Origin; email aliases for every merchant.
4. TV offline, smart speakers gone, IoT on an isolated VLAN, `_nomap`.
5. Car: opt out of manufacturer data sharing, no insurance telematics, check
   the toll tag.
6. Venmo/Cash App private; no loyalty programs, or ones with minimal data.

### Sensitive-trip protocol
1. Phone stays home, or goes in a *tested* Faraday bag before leaving home.
   Don't bag it at the destination: that creates a gap right where you are.
2. No car, or a route chosen with `ghostmap exposure` against current maps.
3. Cash; no loyalty cards; no account logins.
4. A plain outer layer you change out of camera view.
5. Nothing posted about it, before or after.

### Stalker / abuser protocol
Tracker sweep (AirGuard plus OS alerts, `ghostmap scan --backend ble`),
Safe at Home, revoke shared accounts, Find My and family sharing, people-search
removals, credit freezes.

## 5. Where the kit stops, and policy has to take over

Carrier location data, bank reporting, ALPR reads of a car you must drive,
and government purchases of commercial data have no legal consumer fix. The
levers are political: the Fourth Amendment Is Not For Sale Act, FISA 702
reform with a warrant requirement, state ALPR retention limits (California
SB 274 was vetoed), and the location-data sale bans that failed in
California this year. Records requests and city-council pressure have
removed Flock contracts in several cities. That rates 3/5, better than
most gadgets.

## 6. Open research and testing
* An independent, published-method **Faraday bag test** (none exists).
* Drive-testing ghostmap's Flock probe signature with an ESP32 and a
  monitor adapter, to publish our own detection and false-positive rates.
* Measuring how reliable ALPR reads are at different distances, to tune the
  default exposure zone.
* Re-ID experiments: how much does changing one layer cost a modern re-ID model?
