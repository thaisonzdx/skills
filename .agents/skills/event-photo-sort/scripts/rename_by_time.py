#!/usr/bin/env python3
"""Rename photos to IMG_YYYYMMDDHHMMSS[_n].<EXT> from EXIF DateTimeOriginal.

Usage:
  python3 rename_by_time.py --date 2023:03:18 [options]   # dry run (DIR defaults to ./input)
  ... --apply                                              # rename for real
Options:
  --dir DIR
  --date accepts several days: --date 2024:07:06,2024:07:27
  --shift "MODEL=+01:30"   add/subtract time for one camera model (repeatable, +/-HH:MM[:SS], HH may exceed 24)
  --shift "MODEL@+08:00=-00:05"   only that model with that OffsetTimeOriginal tag (tells same-model bodies apart)
  --shift "MODEL@2024:09:24=+7162:28:42"   only that model with that (unshifted) DateTimeOriginal day
  --set "NAME=YYYY:MM:DD HH:MM:SS"   manual time for one file (repeatable, wins over everything)
  --invalid neighbor,modifydate   fallbacks (in order) for files without a capture time on --date:
        neighbor:   interpolate from same-series files by filename number (HNG_4640 between HNG_4639/4641)
        xmpcreate:  XMP CreateDate (Lightroom exports keep capture time here; Photoshop composites
                    have the template's creation time instead — don't use for those)
        modifydate: EXIF ModifyDate (e.g. Photoshop export time) if it is on --date
        anything still unresolved is moved to DIR/_xu_ly_sau (default: move only)
"""
import argparse
import csv
import json
import re
import subprocess
import sys
from collections import defaultdict
from datetime import datetime, timedelta
from pathlib import Path

EXTS = ["jpg", "jpeg", "heic", "png", "tif", "tiff"]

ap = argparse.ArgumentParser()
ap.add_argument("--dir", default="input")
ap.add_argument("--date", required=True, help="event day, YYYY:MM:DD")
ap.add_argument("--shift", action="append", default=[])
ap.add_argument("--set", action="append", default=[])
ap.add_argument("--invalid", default="move")
ap.add_argument("--apply", action="store_true")
a = ap.parse_args()

DIR = Path(a.dir).resolve()
INVALID_DIR = DIR / "_xu_ly_sau"
METHODS = [m for m in a.invalid.split(",") if m and m != "move"]
if set(METHODS) - {"neighbor", "xmpcreate", "modifydate"}:
    sys.exit(f"Bad --invalid: {a.invalid}")


def parse_shift(s):
    m = re.fullmatch(r"([+-])(\d+):(\d{2})(?::(\d{2}))?", s.strip())
    if not m:
        sys.exit(f"Bad shift: {s}")
    sign, h, mi, sec = m.groups()
    td = timedelta(hours=int(h), minutes=int(mi), seconds=int(sec or 0))
    return -td if sign == "-" else td


shifts = {}
for s in a.shift:
    model, _, off = s.rpartition("=")
    shifts[model.strip()] = parse_shift(off)

cmd = ["exiftool", "-j", "-q", "-fast"]
for e in EXTS:
    cmd += ["-ext", e]
# Explicit EXIF: group so a Composite DateTimeOriginal built from IPTC/XMP doesn't count as capture time.
cmd += ["-EXIF:DateTimeOriginal", "-EXIF:SubSecTimeOriginal", "-EXIF:ModifyDate",
        "-XMP-xmp:CreateDate", "-Model", "-EXIF:OffsetTimeOriginal", str(DIR)]
items = json.loads(subprocess.run(cmd, capture_output=True, text=True).stdout or "[]")


def to_dt(v):
    try:
        return datetime.strptime(str(v)[:19], "%Y:%m:%d %H:%M:%S")
    except ValueError:
        return None


manual = {}
for s in a.set:
    name, _, val = s.partition("=")
    manual[name.strip()] = to_dt(val.strip()) or sys.exit(f"Bad --set: {s}")


def series(name):
    m = re.fullmatch(r"(.*?)(\d+)", Path(name).stem)
    return (m.group(1), int(m.group(2))) if m else (None, None)


DATES = set(a.date.split(","))


def on_day(dt):
    return dt is not None and dt.strftime("%Y:%m:%d") in DATES


def shift_for(it):
    model = it.get("Model", "")
    body = f"{model}@{it.get('OffsetTimeOriginal', '')}"
    day = f"{model}@{str(it.get('DateTimeOriginal', ''))[:10]}"
    return shifts.get(body, shifts.get(day, shifts.get(model, timedelta())))


valid, invalid, fallback, pending = [], [], {}, []
for it in items:
    src = Path(it["SourceFile"])
    if src.parent != DIR:
        continue
    if src.name in manual:
        valid.append((manual[src.name], "999", src.name))
        fallback[src.name] = "manual"
        continue
    dt = to_dt(it.get("DateTimeOriginal", ""))
    if dt:
        dt += shift_for(it)
    if on_day(dt):
        valid.append((dt, str(it.get("SubSecTimeOriginal", "")).zfill(3), src.name))
    else:
        pending.append(it)

# Capture-time index per filename series, for interpolating files that lost EXIF.
seq = defaultdict(list)
for dt, _, name in valid:
    if fallback.get(name) is None:
        p, n = series(name)
        if p is not None:
            seq[p].append((n, dt))


def neighbor(name):
    p, n = series(name)
    if p is None or not seq[p]:
        return None
    lo = max((x for x in seq[p] if x[0] < n), default=None)
    hi = min((x for x in seq[p] if x[0] > n), default=None)
    if lo and hi and hi[0] - lo[0] <= 50 and hi[1] >= lo[1]:
        return lo[1] + (hi[1] - lo[1]) * (n - lo[0]) / (hi[0] - lo[0])
    near = [x for x in (lo, hi) if x and abs(x[0] - n) <= 3]
    return near[0][1] if near else None


for it in pending:
    name = Path(it["SourceFile"]).name
    for method in METHODS:
        if method == "neighbor":
            dt = neighbor(name)
        else:
            dt = to_dt(it.get("CreateDate" if method == "xmpcreate" else "ModifyDate", ""))
        if on_day(dt):
            valid.append((dt.replace(microsecond=0), "999", name))
            fallback[name] = method
            break
    else:
        invalid.append(name)

groups = defaultdict(list)
for dt, subsec, name in valid:
    groups[dt].append((subsec, name))

plan = []
for dt in sorted(groups):
    stamp = dt.strftime("%Y%m%d%H%M%S")
    for i, (_, name) in enumerate(sorted(groups[dt])):
        ext = Path(name).suffix.upper()
        plan.append((name, f"IMG_{stamp}{ext}" if i == 0 else f"IMG_{stamp}_{i}{ext}"))

for name, new in plan:
    tag = f" [{fallback[name]}]" if name in fallback else ""
    print(f"{name}  ->  {new}{tag}")
for name in sorted(invalid):
    print(f"[INVALID] {name}  ->  {INVALID_DIR.name}/{name}")
print(f"\n{len(plan)} rename ({len(fallback)} via fallback/manual), {len(invalid)} invalid, "
      f"{sum(len(g) > 1 for g in groups.values())} timestamps with duplicates")
if shifts:
    print("Shifts:", a.shift)

if not a.apply:
    print("Dry run. Re-run with --apply to rename.")
    sys.exit(0)

# Two-phase rename so new names never collide with names still in use.
tmp = [(name, f".tmp_rename_{i}{Path(name).suffix}", new) for i, (name, new) in enumerate(plan)]
for name, t, _ in tmp:
    (DIR / name).rename(DIR / t)
for _, t, new in tmp:
    (DIR / t).rename(DIR / new)

if invalid:
    INVALID_DIR.mkdir(exist_ok=True)
    for name in invalid:
        target = INVALID_DIR / name
        if target.exists():
            sys.exit(f"Refusing to overwrite {target}")
        (DIR / name).rename(target)

log = DIR / "_logs" / f"rename_log_{datetime.now():%Y%m%d-%H%M%S}.csv"
log.parent.mkdir(exist_ok=True)
with log.open("w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["old", "new"])
    w.writerows(plan)
    w.writerows((n, f"{INVALID_DIR.name}/{n}") for n in invalid)
print(f"Done. Log: {log}")
