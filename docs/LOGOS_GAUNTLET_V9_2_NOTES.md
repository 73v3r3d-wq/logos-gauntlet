# LOGOS Gauntlet — Learn to Earn Lifetime Edition (v9.2.0)

Free-to-distribute, offline-first O Zone adaptive learning arena and bonus arcade release.

## What's New in v9.2.0
- **12 Adaptive Domains (Tiers 1–5) & Cryptographic RNG:** Rotates automatically across Scripture, History, Coding, Physics, Math & Logic, Cryptography, Astronomy, Chemistry, Biology, Economics, Philosophy, and Engineering (**112 curated base questions** + parameterized procedural generators across all 12 domains) using `secrets.SystemRandom` with rolling anti-repeat windows (`recent_ids` capped at `24`, `recent_fingerprints` capped at `32`, no back-to-back same domain in Mixed mode).
- **Decluttered Minimalist Obsidian-Glass UI:** Hides subject tabs and mastery grids from the main screen so focus stays on the active Question card, `X / 144,000` progress bar, Bonus Passes pill, and 1-click collapsible **Play to Win a Free Pass** arcade. Secondary panels live cleanly in collapsed `<details>` drawers.
- **Glossy 3D Bubble Dylvelops Showcase:** Floating 3D glass bubble cards with radial specular highlights, interactive pointer-tilt perspective (`prefers-reduced-motion` respected), ambient CSS-only translucent bubbles, and distinct local system fonts (Palatino/Georgia serif, Trebuchet/Arial Black extruded display, phosphor monospace shimmer, Avenir Next CTA pill) — zero external fonts, zero CDNs.
- **3-Hints Limit (+1 Hint Earned Every 10 Questions):** Players start with `3/3` hints (no automatic free hints on wrong answers). Clicking **Use Hint** spends `1` hint without double-charging on the same question (`POST /api/gauntlet/hint`, CSRF/rate-limit-protected, HTTP `423` while locked). Completing every 10th question awards `+1` hint capped at `3`.
- **3-Pass Teaching Loop & 6-Hour App Lock:** Strict 3-attempt loop with `APP_LOCK_SECONDS = 21600` (HTTP `423` while locked) and instant unlock when spending a Bonus Pass.
- **144,000 Strict `OZGC1` Free Lifetime License Gate:** Deterministically signed (`SHA-256` + `HMAC-BLAKE2b`) local Lifetime License Certificate earned at `144,000` correct answers.
- **Embedded LOGOS Game Lab — Twin-Gun Cyber Defense (v2.5):** *"Play to Win a Free Pass"* — always playable even during a 6-hour lock. Includes 5 weapons (`1`–`5`), Mk I–III upgrades, Scout/Armored/Splitter archetypes, 2-minute / 30-second speed ramp, 5 bosses (*Iron Interceptor*, *Twin Seraph*, *Prism Carrier*, *Chrono Viper*, *Ouroboros Prime*), Web Audio SFX, and Top 10 local persistence.
- **Installable Offline PWA & O Zone Sovereignty:** Includes `manifest.json` and `sw.js` (mode `0600`), zero tracking, zero cookies, zero external CDNs, zero `"cloud"` wording, and 100% local custody.

## Release Contents (`dist/logos-gauntlet-v9.2.0.tar.gz`)
- `docs/LOGOS_GAUNTLET_GUMROAD_LISTING.md`
- `docs/LOGOS_GAUNTLET_V9_2_NOTES.md`
- `platform/ozone_gauntlet_academy.py`
- `platform/test_ozone_gauntlet_academy.py`
- `studio/builds/gauntlet/index.html`
- `studio/builds/gauntlet/manifest.json`
- `studio/builds/gauntlet/sw.js`

## SHA-256 Verification
```bash
sha256sum -c logos-gauntlet-v9.2.0.tar.gz.sha256
```

## Quick Start
```bash
tar -xzf logos-gauntlet-v9.2.0.tar.gz
python3 -W default platform/test_ozone_gauntlet_academy.py -v
python3 platform/ozone_gauntlet_academy.py
```
For the full local O Zone web app and offline PWA on `http://127.0.0.1:8790/builds/gauntlet`, launch `python3 platform/omni_api.py` from the repository root.

## Optional Packs & Commercial Disclosures
- Optional sandbox packs (`passes_100`: 100 Passes Pack, `$10` one-time; `boost_100`: +100 Answers Boost Pack, `$10` one-time) are local sandbox previews only—no real charge occurs and no PAN/CVV/card data is ever stored.
- Separate paid software from **Dylvelops** (clean static links, zero tracking parameters):
  - **Aether Suite v7.7.0:** https://dylvelops.gumroad.com/l/aoisst
  - **LOGOS AI Atlas Business Workbench v1.4.1:** https://dylvelops.gumroad.com/l/tzceha
  - **LOGOS AI Atlas v1.0.0:** https://dylvelops.gumroad.com/l/glkdhzz
  - **LOGOS v1 Personal Edition v1.0.13 (Lifetime):** https://dylvelops.gumroad.com/l/klhcfz
  - **LOGOS v1 Personal Edition v1.0.13 (Launch / Monthly):** https://dylvelops.gumroad.com/l/mqbnyf
  - **Storefront:** https://dylvelops.gumroad.com
- **Disclosures:** All subscriptions will automatically renew every month after six months unless unsubscribed. Promotional prices are subject to change. Software is provided AS-IS. All sales are final and non-refundable. Lifetime licenses apply to the purchased single version.
