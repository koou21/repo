#!/usr/bin/env python3
"""Build a multi-tweak APT repository (Sileo / Zebra / Cydia) from all debs/*.deb."""

import argparse
import bz2
import email.utils
import gzip
import hashlib
import json
import lzma
import shutil
import subprocess
from pathlib import Path

BASE_URL = "https://koou21.github.io/repo"


def hash_file(path: Path):
    data = path.read_bytes()
    return {
        "size": len(data),
        "md5": hashlib.md5(data).hexdigest(),
        "sha1": hashlib.sha1(data).hexdigest(),
        "sha256": hashlib.sha256(data).hexdigest(),
        "sha512": hashlib.sha512(data).hexdigest(),
    }


def extract_control(deb_path: Path) -> str:
    res = subprocess.run(
        ["dpkg-deb", "-f", str(deb_path)],
        check=True,
        capture_output=True,
        text=True,
    )
    return res.stdout.strip()


def parse_control_fields(control_text: str) -> dict:
    fields = {}
    current_key = None
    for line in control_text.splitlines():
        if line.startswith((" ", "\t")) and current_key:
            fields[current_key] += "\n" + line.strip()
        elif ":" in line:
            k, v = line.split(":", 1)
            current_key = k.strip()
            fields[current_key] = v.strip()
    return fields


def build_repo(root_dir: Path, out_dir: Path):
    if out_dir.exists():
        shutil.rmtree(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    # Copy static files (index.html, CydiaIcon.png, icons/, depictions/)
    for name in ("index.html", "CydiaIcon.png", "icons", "depictions"):
        src = root_dir / name
        if not src.exists():
            continue
        dest = out_dir / name
        if src.is_dir():
            shutil.copytree(src, dest)
        else:
            shutil.copy2(src, dest)

    (out_dir / ".nojekyll").write_text("", encoding="utf-8")

    debs_src = root_dir / "debs"
    debs_out = out_dir / "debs"
    debs_out.mkdir(parents=True, exist_ok=True)

    stanzas = []
    catalog = []
    deb_files = sorted(debs_src.glob("*.deb"))
    if not deb_files:
        raise SystemExit("No .deb files found in debs/")

    for deb in deb_files:
        dest_deb = debs_out / deb.name
        shutil.copy2(deb, dest_deb)

        control_text = extract_control(dest_deb)
        fields = parse_control_fields(control_text)
        pkg_id = fields.get("Package", deb.stem)

        extra_lines = []
        # Attach custom icon automatically ONLY if icons/<Package>.png exists and control omitted Icon
        custom_icon = root_dir / "icons" / f"{pkg_id}.png"
        if "Icon" not in fields and custom_icon.exists():
            icon_url = f"{BASE_URL}/icons/{pkg_id}.png"
            extra_lines.append(f"Icon: {icon_url}")
            fields["Icon"] = icon_url

        # Attach depictions automatically if depictions/<Package>/ exists and control omitted them
        if "Depiction" not in fields and (root_dir / "depictions" / pkg_id / "info.html").exists():
            dep_url = f"{BASE_URL}/depictions/{pkg_id}/info.html"
            extra_lines.append(f"Depiction: {dep_url}")
            fields["Depiction"] = dep_url
        if "SileoDepiction" not in fields and (root_dir / "depictions" / pkg_id / "sileo.json").exists():
            sileo_url = f"{BASE_URL}/depictions/{pkg_id}/sileo.json"
            extra_lines.append(f"SileoDepiction: {sileo_url}")
            fields["SileoDepiction"] = sileo_url

        hashes = hash_file(dest_deb)
        stanza_lines = [control_text] + extra_lines + [
            f"Filename: debs/{dest_deb.name}",
            f"Size: {hashes['size']}",
            f"MD5sum: {hashes['md5']}",
            f"SHA1: {hashes['sha1']}",
            f"SHA256: {hashes['sha256']}",
            f"SHA512: {hashes['sha512']}",
        ]
        stanzas.append("\n".join(stanza_lines))

        catalog.append({
            "package": pkg_id,
            "name": fields.get("Name", pkg_id),
            "version": fields.get("Version", ""),
            "description": fields.get("Description", "").splitlines()[0],
            "section": fields.get("Section", "Tweaks"),
            "architecture": fields.get("Architecture", "iphoneos-arm"),
            "icon": fields.get("Icon", ""),
            "depiction": fields.get("Depiction", ""),
            "homepage": fields.get("Homepage", ""),
            "deb": f"debs/{dest_deb.name}",
        })

    packages_content = ("\n\n".join(stanzas) + "\n\n").encode("utf-8")
    (out_dir / "Packages").write_bytes(packages_content)
    (out_dir / "Packages.gz").write_bytes(gzip.compress(packages_content, compresslevel=9))
    (out_dir / "Packages.bz2").write_bytes(bz2.compress(packages_content, compresslevel=9))
    (out_dir / "Packages.xz").write_bytes(lzma.compress(packages_content, preset=9))

    (out_dir / "packages.json").write_text(
        json.dumps(catalog, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )

    index_files = ["Packages", "Packages.gz", "Packages.bz2", "Packages.xz"]
    md5_lines = []
    sha256_lines = []
    for fname in index_files:
        h = hash_file(out_dir / fname)
        md5_lines.append(f" {h['md5']} {h['size']:>10} {fname}")
        sha256_lines.append(f" {h['sha256']} {h['size']:>10} {fname}")

    now_rfc2822 = email.utils.formatdate(usegmt=True).replace("GMT", "+0000")
    release_lines = [
        "Origin: koou21's Repo",
        "Label: koou21's Repo",
        "Suite: stable",
        "Version: 1.0",
        "Codename: ios",
        f"Date: {now_rfc2822}",
        "Architectures: iphoneos-arm",
        "Components: main",
        "Description: Jailbreak tweaks by koou21.",
        "MD5Sum:",
        *md5_lines,
        "SHA256:",
        *sha256_lines,
        "",
    ]
    (out_dir / "Release").write_text("\n".join(release_lines), encoding="utf-8")
    print(f"Built APT repo in {out_dir} with {len(stanzas)} package(s).")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", default=".", help="Repository source root")
    parser.add_argument("--out", default="site", help="Output directory for GitHub Pages")
    args = parser.parse_args()
    build_repo(Path(args.root), Path(args.out))


if __name__ == "__main__":
    main()
