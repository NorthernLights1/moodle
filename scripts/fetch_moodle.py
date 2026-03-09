#!/usr/bin/env python3

import os
import re
import sys
import shutil
import tarfile
import urllib.request
from pathlib import Path

LATEST_PAGE = "https://download.moodle.org/releases/latest/"

def fetch_page(url):
    req = urllib.request.Request(
        url,
        headers={"User-Agent": "Mozilla/5.0"}
    )
    with urllib.request.urlopen(req) as r:
        return r.read().decode("utf-8", errors="ignore")

html = fetch_page(LATEST_PAGE)

match = re.search(
    r"Moodle\s+(\d+\.\d+\.\d+)\s*.*?latest official update of Moodle\s+(\d+\.\d+)",
    html,
    re.S,
)

if not match:
    print("Could not determine Moodle version")
    sys.exit(1)

version = match.group(1)
series = match.group(2)

major, minor = series.split(".")
stable_path = f"stable{major}{minor.zfill(2)}"

filename = f"moodle-{version}.tgz"
download_url = f"https://download.moodle.org/download.php/direct/{stable_path}/{filename}"

print("Resolved Moodle version:", version)
print("Download URL:", download_url)

workspace = Path(os.environ.get("GITHUB_WORKSPACE", ".")).resolve()
archive_path = workspace / filename
extract_dir = workspace / "_extract"
moodle_dir = workspace / "moodle"

if moodle_dir.exists():
    shutil.rmtree(moodle_dir)

req = urllib.request.Request(download_url, headers={"User-Agent": "Mozilla/5.0"})
with urllib.request.urlopen(req) as r, open(archive_path, "wb") as f:
    f.write(r.read())

# ------------------------
# SANITY CHECK 1: gzip magic
# ------------------------

with open(archive_path, "rb") as f:
    if f.read(2) != b"\x1f\x8b":
        print("Downloaded file is not a gzip archive")
        sys.exit(1)

# ------------------------
# Extract
# ------------------------

if extract_dir.exists():
    shutil.rmtree(extract_dir)

extract_dir.mkdir()

with tarfile.open(archive_path, "r:gz") as tar:
    tar.extractall(extract_dir)

src = extract_dir / "moodle"

# ------------------------
# SANITY CHECK 2: moodle dir exists
# ------------------------

if not src.exists():
    print("Archive did not contain moodle directory")
    sys.exit(1)

shutil.move(src, moodle_dir)

shutil.rmtree(extract_dir)
archive_path.unlink()

print("Moodle source prepared")

# ------------------------
# Export version to GitHub
# ------------------------

github_output = os.environ.get("GITHUB_OUTPUT")
if github_output:
    with open(github_output, "a") as f:
        f.write(f"moodle_version={version}\n")