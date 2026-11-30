#!/usr/bin/env python3
"""Compute a camera's clock offset from photos of the same moment taken by a reference camera.

Usage:
  python3 offset.py --dir DIR --pair WRONG.JPG=REF.JPG [--pair ...]
Each pair: a photo from the camera with the wrong clock, and a photo of the same moment
(same action, same gesture) from a camera you trust. Pick pairs from grid.py sheets.
Prints each pair's difference, the median, the spread, and the --shift value for rename_by_time.py.
Use 3+ pairs from different parts of the event: a constant offset gives a small spread;
a large spread means wrong pairs or a camera whose clock drifted / was changed mid-event.
"""
import argparse
import json
import subprocess
import sys
from datetime import datetime
from pathlib import Path
from statistics import median

ap = argparse.ArgumentParser()
ap.add_argument("--dir", default="input")
ap.add_argument("--pair", action="append", required=True, help="WRONG=REF filenames")
a = ap.parse_args()
DIR = Path(a.dir).resolve()

pairs = [p.split("=", 1) for p in a.pair]
names = sorted({n.strip() for p in pairs for n in p})
out = subprocess.run(["exiftool", "-j", "-q", "-Model", "-EXIF:DateTimeOriginal", "-EXIF:SubSecTimeOriginal",
                      "-EXIF:OffsetTimeOriginal", *[str(DIR / n) for n in names]], capture_output=True, text=True)
meta = {Path(it["SourceFile"]).name: it for it in json.loads(out.stdout or "[]")}


def when(name):
    it = meta.get(name) or sys.exit(f"Not found or unreadable: {name}")
    v = it.get("DateTimeOriginal") or sys.exit(f"{name}: no EXIF capture time")
    sub = str(it.get("SubSecTimeOriginal", "") or "0")
    return datetime.strptime(str(v)[:19], "%Y:%m:%d %H:%M:%S").timestamp() + float("0." + sub), it


diffs, models = [], set()
for wrong, ref in pairs:
    tw, iw = when(wrong.strip())
    tr, ir = when(ref.strip())
    d = tr - tw
    diffs.append(d)
    off = iw.get("OffsetTimeOriginal")
    models.add(f"{iw.get('Model', '?')}@{off}" if off else str(iw.get("Model", "?")))
    print(f"{wrong.strip():24} {iw.get('Model', '?'):16} -> {ref.strip():24} {ir.get('Model', '?'):16} {d:+10.1f}s")


def fmt(sec):
    sign = "+" if sec >= 0 else "-"
    s = int(round(abs(sec)))
    return f"{sign}{s // 3600:02d}:{s % 3600 // 60:02d}:{s % 60:02d}"


m = median(diffs)
spread = max(diffs) - min(diffs)
print(f"\nmedian {m:+.1f}s  spread {spread:.1f}s  over {len(diffs)} pair(s)")
if len(models) > 1:
    print(f"! wrong-side photos come from several cameras: {sorted(models)}")
if spread > 30:
    print("! spread > 30s: check the pairs, or the clock changed during the event (split the shift by day/body)")
key = sorted(models)[0]
print(f'--shift "{key}={fmt(m)}"   (use the bare model if only one body of that model is in the batch)')
