# LOGOS Gauntlet + Rabbit Hole (v9.2.1)

[![LOGOS Gauntlet — Learn to Earn · Zero Tracking · Offline-First](assets/logos_gauntlet_banner.jpg)](https://github.com/73v3r3d-wq/logos-gauntlet/releases/download/v9.2.1/logos-gauntlet-rabbit-hole-v9.2.1.tar.gz)

Free (**$0+**) offline-first **O Zone** adaptive learning arena and **Rabbit Hole** discovery & puzzle engine with embedded **Twin-Gun Cyber Defense (v2.5)**. Runs 100% locally in your browser or on local O Zone loopback with **zero tracking, zero telemetry, zero cookies, zero external fonts, and zero CDNs**.

## Direct Download

- **Bundle (`v9.2.1`):** [logos-gauntlet-rabbit-hole-v9.2.1.tar.gz](https://github.com/73v3r3d-wq/logos-gauntlet/releases/download/v9.2.1/logos-gauntlet-rabbit-hole-v9.2.1.tar.gz) (285,583 bytes, 12 files)
- **Checksum (`.sha256`):** [logos-gauntlet-rabbit-hole-v9.2.1.tar.gz.sha256](https://github.com/73v3r3d-wq/logos-gauntlet/releases/download/v9.2.1/logos-gauntlet-rabbit-hole-v9.2.1.tar.gz.sha256)
- **SHA-256:** `be3a6f9417fd55eddac4a0e02d71b6b795d418e1c4930c00fc16d38e2e8a92d2`
- **Gumroad (`$0+` Pay What You Want):** [dylvelops.gumroad.com/l/cqwkl](https://dylvelops.gumroad.com/l/cqwkl)

## What's Inside

- **LOGOS Gauntlet** (`platform/ozone_gauntlet_academy.py`, `studio/builds/gauntlet/`) — 12 adaptive domains (Tiers 1–5), cryptographic anti-repeat engine (`secrets.SystemRandom`), strict 3-pass loop + 6-hour cooldown, 3 hints (+1 every 10 questions), installable offline PWA, and 144,000 Free Lifetime License (`OZGC1`).
- **Embedded Game Lab — Twin-Gun Cyber Defense (v2.5)** — Always playable even during a 6-hour lock. **Play to Win a Free Pass.**
- **LOGOS Rabbit Hole** (`platform/ozone_rabbit_hole.py`, `commander/rabbit_hole_client.js`) — Non-repeating draws, cross-page constellation locks, multi-stage chain puzzles, and secret sequence rewards.
- **Launch Banner & Docs** — `assets/logos_gauntlet_banner.jpg` (1344×756 JPEG), release notes, listing copy, and launch posts.

## Quick Start & Verification

```bash
sha256sum -c logos-gauntlet-rabbit-hole-v9.2.1.tar.gz.sha256
tar -xzf logos-gauntlet-rabbit-hole-v9.2.1.tar.gz

# Run unit tests (Python 3 stdlib only)
python3 -W default platform/test_ozone_rabbit_hole.py -v
python3 -W default platform/test_ozone_gauntlet_academy.py -v
```

Open `studio/builds/gauntlet/index.html` directly in your browser (or serve locally on loopback for full offline PWA install).

## More from Dylvelops

- Storefront: [dylvelops.gumroad.com](https://dylvelops.gumroad.com)
- Free Bundle Page: [dylvelops.gumroad.com/l/cqwkl](https://dylvelops.gumroad.com/l/cqwkl)

Software is provided **AS-IS**. No warranty, no external tracking.
