#!/usr/bin/env python3
"""Move renamed photos (IMG_YYYYMMDDHHMMSS*) into one folder per event segment.

Usage:
  python3 organize.py --dir DIR --segment "01_don-khach=08:00" --segment "02_khai-mac=09:00" ... [--apply]
Each --segment is NAME=START (HH:MM[:SS], same day as the photos; add YYYY:MM:DD for multi-day batches:
"03_gala=2026:11:23 18:00"). A photo goes to the last segment whose start is <= its time; photos before
the first start go to the first segment. Dry run unless --apply. Logged to DIR/_logs/organize_log_<ts>.csv,
so it can be undone by moving files back.
"""
import argparse
import csv
import re
import sys
from datetime import datetime
from pathlib import Path

ap = argparse.ArgumentParser()
ap.add_argument("--dir", default="input")
ap.add_argument("--segment", action="append", required=True)
ap.add_argument("--apply", action="store_true")
a = ap.parse_args()
DIR = Path(a.dir).resolve()
NAME = re.compile(r"^IMG_(\d{14})(?:_\d+)?\.\w+$", re.I)

files = sorted(p for p in DIR.iterdir() if p.is_file() and NAME.match(p.name))
if not files:
    sys.exit("No IMG_YYYYMMDDHHMMSS files: rename first (rename_by_time.py).")
day = datetime.strptime(NAME.match(files[0].name).group(1)[:8], "%Y%m%d")

segs = []
for s in a.segment:
    name, _, start = s.partition("=")
    start = start.strip()
    try:
        if re.fullmatch(r"\d{4}:\d{2}:\d{2} \d{1,2}:\d{2}(:\d{2})?", start):
            t = datetime.strptime(start if start.count(":") == 4 else start + ":00", "%Y:%m:%d %H:%M:%S")
        else:
            hh = datetime.strptime(start if start.count(":") == 2 else start + ":00", "%H:%M:%S")
            t = day.replace(hour=hh.hour, minute=hh.minute, second=hh.second)
    except ValueError:
        sys.exit(f"Bad --segment: {s}")
    if not re.fullmatch(r"[\w.-]+", name.strip()):
        sys.exit(f"Segment name must be letters, digits, - _ . only: {name!r}")
    segs.append((t, name.strip()))
segs.sort()

plan, counts = [], {n: 0 for _, n in segs}
for p in files:
    t = datetime.strptime(NAME.match(p.name).group(1), "%Y%m%d%H%M%S")
    target = segs[0][1]
    for start, name in segs:
        if start <= t:
            target = name
    plan.append((p.name, f"{target}/{p.name}"))
    counts[target] += 1

for (start, name) in segs:
    print(f"{name:30} from {start:%Y-%m-%d %H:%M:%S}  {counts[name]:5d} photos")
empty = [n for n, c in counts.items() if c == 0]
if empty:
    print("! empty segments:", ", ".join(empty))
if not a.apply:
    print("Dry run. Re-run with --apply to move files.")
    sys.exit(0)

for _, name in segs:
    (DIR / name).mkdir(exist_ok=True)
for old, new in plan:
    if (DIR / new).exists():
        sys.exit(f"Refusing to overwrite {new}")
    (DIR / old).rename(DIR / new)
log = DIR / "_logs" / f"organize_log_{datetime.now():%Y%m%d-%H%M%S}.csv"
log.parent.mkdir(exist_ok=True)
with log.open("w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["old", "new"])
    w.writerows(plan)
print(f"Done. Log: {log}")
