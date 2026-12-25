# Contributing to Ghost Kit

Thanks for helping. This project's value is that its ratings are honest, so
the bar for changes is evidence, not enthusiasm.

## What we accept
- Corrections with a source (statute text, court opinion, vendor docs, regulator page, a paper, solid reporting).
- New measures **with an effectiveness rating (0–5), cost and legality**, added to the layer note and to `RATINGS.md`.
- Field data for `ghostmap` and `ghostsensor`: signature hit/false-positive rates, with how you measured them.
- Code fixes and tests for `ghostmap/` (`pytest` in `ghostmap/`).
- Camera sightings you verified in person. Submit them to OpenStreetMap first (`man_made=surveillance`, `surveillance:type=ALPR`).

## What we don't accept
- **Anything illegal:** jamming, plate obstruction, fake IDs, structuring, tampering with others' equipment, or accessing devices you don't own. Describing why something is illegal is fine.
- Tools or services you haven't tested. "Looks good" is not evidence.
- Marketing: star requests, referral links, or paid services recommended without independent evidence.
- Personal data of any real person, including your own home address. Don't put your location in a PR.

## Evidence convention
- Every factual claim carries a URL. Tag what you fetched yourself with `[V]`.
- Say what you couldn't verify and mark it `unconfirmed:`. Don't guess.
- Ratings use the scale in `RATINGS.md`. Say what the rating is against (broker dossiers, ALPR, live CCTV, and so on).

## Conflicts of interest
If you maintain or are paid by a project you want to add, say so in the PR (as you would for any disclosure). Listed tools need review by someone who isn't their author, and the entry will say if it's new or unreviewed.

## Secrets and history
Run `gitleaks dir .` before you push. Don't commit audio, transcripts, APKs, decompiled code or scraped paywalled material.

## Licences
Code is AGPL-3.0-or-later. Docs and research notes are CC BY-SA 4.0. By contributing you agree your work is released under them.
