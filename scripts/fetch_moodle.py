#!/usr/bin/env python3
import os
import re
import sys
import json
import shutil
import tarfile
import urllib.request
from pathlib import Path

LATEST_PAGE = "https://download.moodle.org/releases/latest/"

req = urllib.request.Request(
    LATEST_PAGE,
    headers={
        "User-Agent": "Mozilla/5.0",
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    },
)
html = urllib.request.urlopen(req).read().decode("utf-8", errors="ignore")

# Find the first official fixed release block:
# Example on the page:
# Moodle 5.1.3
# ...
# This is the latest official update of Moodle 5.1.
match = re.search(
    r"Moodle\s+(\d+\.\d+\.\d+)\s*.*?This is the latest official update of Moodle\s+(\d+\.\d+)\.",
    html,
    re.S,
)

if not match:
    print("Could not resolve latest official Moodle release from official downloads page.", file=sys.stderr)
    sys.exit(1)

version = match.group(1)
series = match.group(2)  # e.g. 5.1

major, minor = series.split(".")
stable_path = f"stable{major}{minor}"
filename = f"moodle-{version}.tgz"
download_url = f"https://download.moodle.org/download.php/direct/{stable_path}/{filename}"

print(f"Resolved Moodle version: {version}")
print(f"Resolved Moodle download URL: {download_url}")

workspace = Path(os.environ.get("GITHUB_WORKSPACE", ".")).resolve()
archive_path = workspace / filename
extract_root = workspace / "moodle"

if extract_root.exists():
    shutil.rmtree(extract_root)

download_req = urllib.request.Request(
    download_url,
    headers={"User-Agent": "Mozilla/5.0"},
)
with urllib.request.urlopen(download_req) as response, open(archive_path, "wb") as f:
    f.write(response.read())

tmp_dir = workspace / "_moodle_extract"
if tmp_dir.exists():
    shutil.rmtree(tmp_dir)
tmp_dir.mkdir(parents=True, exist_ok=True)

with tarfile.open(archive_path, "r:gz") as tar:
    tar.extractall(tmp_dir)

# Moodle archive usually extracts to ./moodle
source_dir = tmp_dir / "moodle"
if not source_dir.exists():
    print("Downloaded archive did not contain expected 'moodle' directory.", file=sys.stderr)
    sys.exit(1)

shutil.move(str(source_dir), str(extract_root))
archive_path.unlink(missing_ok=True)
shutil.rmtree(tmp_dir, ignore_errors=True)

github_output = os.environ.get("GITHUB_OUTPUT")
if github_output:
    with open(github_output, "a", encoding="utf-8") as f:
        f.write(f"moodle_version={version}\n")
        f.write(f"moodle_series={series}\n")
        f.write(f"moodle_url={download_url}\n")

print(json.dumps({
    "moodle_version": version,
    "moodle_series": series,
    "moodle_url": download_url
}, indent=2))
