# koou21's Jailbreak Repository

[![Build & Deploy APT Repo](https://github.com/koou21/repo/actions/workflows/deploy.yml/badge.svg)](https://github.com/koou21/repo/actions/workflows/deploy.yml)

Official personal APT repository hosting iOS jailbreak tweaks by **koou21** (compatible with **Sileo**, **Zebra**, and **Cydia**).

## Add Repository

Add this URL to **Sileo**, **Zebra**, or **Cydia**:

```text
https://koou21.github.io/repo/
```

Or open [**koou21.github.io/repo**](https://koou21.github.io/repo/) on your iOS device for one-tap add buttons.

---

## Adding Future Tweaks

This repository automatically rebuilds `Packages`, `Packages.gz`, `Packages.bz2`, `Packages.xz`, `Release`, and `packages.json` via GitHub Actions on every push to `main`:

1. Place your compiled `.deb` inside `debs/`.
2. *(Optional)* Add a custom icon at `icons/<bundle-id>.png` — if omitted, Sileo/Zebra/Cydia uses its default tweak icon automatically.
3. *(Optional)* Add HTML / Sileo depictions under `depictions/<bundle-id>/info.html` and `depictions/<bundle-id>/sileo.json`.
4. Commit and push to `main` — GitHub Actions updates **`https://koou21.github.io/repo/`** automatically.
