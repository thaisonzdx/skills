#!/usr/bin/env python3
"""Summarize photo capture dates in a folder (read-only).

Usage: python3 analyze.py [DIR] [--tz +07:00] [--hours 06-22]   (DIR defaults to ./input)
"""
import json
import subprocess
import sys
from collections import Counter, defaultdict
from pathlib import Path

import argparse
from datetime import datetime
from statistics import median

ap = argparse.ArgumentParser()
ap.add_argument("dir", nargs="?", default="input")
ap.add_argument("--tz", default="+07:00", help="expected offset of the event's local time")
ap.add_argument("--hours", default="06-22", help="normal event hours, HH-HH")
a = ap.parse_args()
DIR = Path(a.dir).resolve()
if not DIR.is_dir():
    sys.exit(f"No such folder: {DIR}")
TARGET_TZ = a.tz
h1, h2 = a.hours.split("-")
EARLY, LATE = f"{int(h1):02d}:00:00", f"{int(h2):02d}:00:00"
EXTS = ["jpg", "jpeg", "heic", "png", "tif", "tiff", "arw", "cr2", "cr3", "nef", "dng"]

cmd = ["exiftool", "-j", "-q", "-fast"]
for e in EXTS:
    cmd += ["-ext", e]
cmd += ["-EXIF:DateTimeOriginal", "-EXIF:SubSecTimeOriginal", "-EXIF:OffsetTimeOriginal", "-Model",
        "-Software", "-EXIF:ModifyDate", "-XMP-xmp:CreateDate", str(DIR)]
res = subprocess.run(cmd, capture_output=True, text=True)
items = [it for it in json.loads(res.stdout or "[]") if Path(it["SourceFile"]).parent == DIR]

print(f"Folder: {DIR}\nFiles: {len(items)}")
print("Extensions:", dict(Counter(Path(it['SourceFile']).suffix for it in items)))

dates = Counter(str(it.get("DateTimeOriginal", "-"))[:10] for it in items)
print("\nDateTimeOriginal by day:")
for d, n in dates.most_common():
    print(f"  {n:5d}  {d}")

cams = defaultdict(list)
for it in items:
    dto = str(it.get("DateTimeOriginal", ""))
    if len(dto) >= 19:
        cams[(it.get("Model", "-"), it.get("OffsetTimeOriginal", "-"))].append(dto)
print("\nPer camera (model | offset tag | count | first | last):")
for (model, off), v in sorted(cams.items(), key=lambda kv: min(kv[1])):
    print(f"  {model} | {off} | {len(v)} | {min(v)} | {max(v)}")

prefixes = Counter()
for it in items:
    stem = Path(it["SourceFile"]).stem.rstrip("0123456789").rstrip("_ -") or "(digits)"
    prefixes[(stem, it.get("Model", "-"))] += 1
print("\nFilename prefix -> camera:")
for (p, m), n in prefixes.most_common():
    print(f"  {n:5d}  {p} -> {m}")

stamps = Counter(str(it["DateTimeOriginal"])[:19] for it in items if it.get("DateTimeOriginal"))
print(f"\nTimestamps shared by >1 file: {sum(n > 1 for n in stamps.values())}")

main_day = next((d for d, _ in dates.most_common() if d != "-"), "")
odd = [it for it in items if str(it.get("DateTimeOriginal", ""))[:10] != main_day]
print(f"\nNot on main day {main_day!r} ({len(odd)}): name | DateTimeOriginal | ModifyDate | XMP CreateDate | Software")
for it in sorted(odd, key=lambda x: x["SourceFile"]):
    print(f"  {Path(it['SourceFile']).name} | {it.get('DateTimeOriginal', '-')} | "
          f"{it.get('ModifyDate', '-')} | {it.get('CreateDate', '-')} | {it.get('Software', '-')}")

warn = []
if len([d for d in dates if d != "-"]) > 1:
    warn.append(f"capture dates span several days: {sorted(d for d in dates if d != '-')}")
for (model, off), v in cams.items():
    if off not in ("-", TARGET_TZ):
        warn.append(f"{model}: offset tag {off} != {TARGET_TZ} (check if its clock is really +7)")
    odd = [t for t in v if not EARLY <= t[11:19] <= LATE]
    if odd:
        warn.append(f"{model}: {len(odd)} shots outside {EARLY[:5]}-{LATE[:5]} (e.g. {odd[0]}) — clock/timezone wrong?")
# Cameras whose whole range sits early/late against the others: likely a wrong clock.
def secs(t):
    d = datetime.strptime(t[:19], "%Y:%m:%d %H:%M:%S")
    return d.timestamp()


if len(cams) >= 2:
    firsts = {k: secs(min(v)) for k, v in cams.items()}
    lasts = {k: secs(max(v)) for k, v in cams.items()}
    mf, ml = median(firsts.values()), median(lasts.values())
    for k in cams:
        df, dl = firsts[k] - mf, lasts[k] - ml
        if abs(df) > 600 and abs(dl) > 600 and (df > 0) == (dl > 0):
            est = (df + dl) / 2
            sign = "+" if est > 0 else "-"
            m = int(abs(est)) // 60
            warn.append(f"{k[0]}: whole range ~{sign}{m // 60}:{m % 60:02d} vs the other cameras "
                        f"(clock wrong? confirm with grid.py --by time, then offset.py)")
print("\nWARNINGS:" if warn else "\nNo warnings.")
for w in warn:
    print("  ! " + w)
