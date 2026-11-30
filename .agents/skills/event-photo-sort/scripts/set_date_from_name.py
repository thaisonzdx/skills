#!/usr/bin/env python3
"""Set EXIF/XMP/IPTC and Finder dates from IMG_YYYYMMDDHHMMSS[_n].<EXT> names.

Usage:
  python3 set_date_from_name.py [--dir DIR] [--tz +07:00]           # dry run (DIR defaults to ./input)
  python3 set_date_from_name.py [--dir DIR] [--tz +07:00] --apply   # overwrites originals
"""
import argparse
import re
import subprocess
import sys
import tempfile
from pathlib import Path

ap = argparse.ArgumentParser()
ap.add_argument("--dir", default="input")
ap.add_argument("--tz", default="+07:00")
ap.add_argument("--apply", action="store_true")
a = ap.parse_args()

DIR = Path(a.dir).resolve()
TZ = a.tz
NAME_RE = re.compile(r"^IMG_(\d{4})(\d{2})(\d{2})(\d{2})(\d{2})(\d{2})(?:_\d+)?\.(jpe?g|heic|png|tiff?)$", re.I)

files = []
for p in sorted(DIR.iterdir()):
    m = NAME_RE.match(p.name)
    if m:
        y, mo, d, h, mi, s, _ = m.groups()
        files.append((p, f"{y}:{mo}:{d}", f"{h}:{mi}:{s}"))
    elif p.is_file() and not p.name.startswith(".") and p.suffix.lower() not in (".py", ".csv"):
        print(f"[SKIP] {p.name}")

args = []
for p, date, time in files:
    dt = f"{date} {time}"
    # Pass 1: only update XMP/IPTC dates that already exist (don't add new blocks).
    args += [
        "-overwrite_original", "-wm", "w",
        f"-XMP-xmp:CreateDate={dt}{TZ}",
        f"-XMP-xmp:ModifyDate={dt}{TZ}",
        f"-XMP-xmp:MetadataDate={dt}{TZ}",
        f"-XMP-photoshop:DateCreated={dt}{TZ}",
        f"-XMP-exif:DateTimeOriginal={dt}{TZ}",
        f"-IPTC:DateCreated={date}",
        f"-IPTC:TimeCreated={time}{TZ}",
        f"-IPTC:DigitalCreationDate={date}",
        f"-IPTC:DigitalCreationTime={time}{TZ}",
        str(p), "-execute",
    ]
    # Pass 2: EXIF dates + offsets (created if missing), then Finder created/modified.
    # Explicit EXIF: group — plain -AllDates would also clobber XMP dates without TZ.
    args += [
        "-overwrite_original",
        f"-EXIF:DateTimeOriginal={dt}",
        f"-EXIF:CreateDate={dt}",
        f"-EXIF:ModifyDate={dt}",
        f"-OffsetTime={TZ}",
        f"-OffsetTimeOriginal={TZ}",
        f"-OffsetTimeDigitized={TZ}",
        f"-FileCreateDate={dt}{TZ}",
        f"-FileModifyDate={dt}{TZ}",
        str(p), "-execute",
    ]

for p, date, time in files[:5]:
    print(f"{p.name}  ->  {date} {time}{TZ}")
print(f"... {len(files)} files")

if not a.apply:
    print("Dry run. Re-run with --apply to write metadata.")
    sys.exit(0)

with tempfile.NamedTemporaryFile("w", suffix=".args", delete=False) as f:
    f.write("\n".join(args) + "\n")
    argfile = f.name
r = subprocess.run(["exiftool", "-q", "-q", "-@", argfile])
Path(argfile).unlink()
print("Done." if r.returncode == 0 else f"exiftool exit code {r.returncode}")
