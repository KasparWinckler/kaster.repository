#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026-present Kaspar Winckler
# SPDX-License-Identifier: GPL-3.0-or-later

import os
import io
import json
import shutil
import hashlib
import zipfile
import urllib.request
import xml.etree.ElementTree as ET

MANIFEST_FILE = "addons.json"
ADDONS_DIR = "addons"


def fetch_github_tag_zip(repo, tag):
    url = f"https://github.com/{repo}/archive/refs/tags/{tag}.zip"
    print(f"Downloading {repo} @ {tag}...")

    req = urllib.request.urlopen(url)
    zip_bytes = req.read()

    with zipfile.ZipFile(io.BytesIO(zip_bytes), "r") as zf:
        addon_xml_path = None
        for name in zf.namelist():
            if name.endswith("/addon.xml") and name.count("/") == 1:
                addon_xml_path = name
                break

        if not addon_xml_path:
            raise FileNotFoundError(f"No root addon.xml found in {repo}@{tag}")

        root_prefix = addon_xml_path.split("/")[0] + "/"
        xml_bytes = zf.read(addon_xml_path)

        tree = ET.fromstring(xml_bytes)
        addon_id = tree.attrib["id"]
        version = tree.attrib["version"]

        dest_dir = os.path.join(ADDONS_DIR, addon_id)
        os.makedirs(dest_dir, exist_ok=True)

        out_zip_name = f"{addon_id}-{version}.zip"
        out_zip_path = os.path.join(dest_dir, out_zip_name)
        with open(out_zip_path, "wb") as f:
            f.write(zip_bytes)

        with open(os.path.join(dest_dir, "addon.xml"), "wb") as f:
            f.write(xml_bytes)

        for asset in ["icon.png", "fanart.jpg"]:
            asset_in_zip = root_prefix + asset
            if asset_in_zip in zf.namelist():
                with open(os.path.join(dest_dir, asset), "wb") as f:
                    f.write(zf.read(asset_in_zip))

        print(f"  -> Saved {out_zip_path}")
        return addon_id, out_zip_name


def generate_index():
    addons_xml = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
        "<!-- SPDX-FileCopyrightText: 2026-present Kaspar Winckler -->\n"
        "<!-- SPDX-License-Identifier: GPL-3.0-or-later -->\n"
        "<addons>\n"
    )

    for addon_id in sorted(os.listdir(ADDONS_DIR)):
        addon_path = os.path.join(ADDONS_DIR, addon_id)
        addon_xml_path = os.path.join(addon_path, "addon.xml")

        if os.path.isdir(addon_path) and os.path.exists(addon_xml_path):
            with open(addon_xml_path, "r", encoding="utf-8") as f:
                lines = f.read().splitlines()
                cleaned = "\n".join(
                    line
                    for line in lines
                    if not line.strip().startswith(("<?xml", "<!-- SPDX-"))
                )
                addons_xml += cleaned + "\n"

    addons_xml += "</addons>\n"

    with open("addons.xml", "w", encoding="utf-8") as f:
        f.write(addons_xml)

    md5_hash = hashlib.md5(addons_xml.encode("utf-8")).hexdigest()
    with open("addons.xml.md5", "w", encoding="utf-8") as f:
        f.write(md5_hash)


def generate_index_html():
    links = []
    for addon_id in sorted(os.listdir(ADDONS_DIR)):
        addon_path = os.path.join(ADDONS_DIR, addon_id)
        if os.path.isdir(addon_path):
            for filename in sorted(os.listdir(addon_path)):
                if filename.endswith(".zip"):
                    links.append(
                        f'    <a href="{ADDONS_DIR}/{addon_id}/{filename}">{filename}</a><br>'
                    )

    html = (
        "<!DOCTYPE html>\n<html>\n<body>\n" + "\n".join(links) + "\n</body>\n</html>\n"
    )
    with open("index.html", "w", encoding="utf-8") as f:
        f.write(html)


def main():
    if os.path.exists(ADDONS_DIR):
        shutil.rmtree(ADDONS_DIR)
    os.makedirs(ADDONS_DIR)

    with open(MANIFEST_FILE, "r", encoding="utf-8") as f:
        manifest = json.load(f)

    for entry in manifest["addons"]:
        repo = entry["repo"]
        for tag in entry["tags"]:
            fetch_github_tag_zip(repo, tag)

    generate_index()
    generate_index_html()
    print("Repository build complete.")


if __name__ == "__main__":
    main()
