#!/usr/bin/env python3
"""Build labelled contact sheets (grids) of event photos with ffmpeg, for an agent to look at.

Usage:
  python3 grid.py --dir DIR [--by camera|time|name] [options]
Modes:
  --by camera   one series of sheets per camera (Model@OffsetTag), sorted by capture time  (clock sync)
  --by time     all cameras interleaved by capture time (+ --shift)                       (sync check, segments)
  --by name     files in filename order, e.g. IMG_* after renaming                        (order check)
Options:
  --from HH:MM[:SS] --to HH:MM[:SS]   only shots in this time window (after shifts)
  --camera TEXT        only cameras whose Model@Offset contains TEXT (repeatable)
  --files A,B,C        only these files (e.g. files without capture time and their neighbours)
  --nodate             only files without an EXIF capture time
  --shift "MODEL=+HH:MM[:SS]"   same syntax as rename_by_time.py; label and sort with corrected times
  --every N            keep every Nth photo (overview of a big batch)
  --cols 5 --rows 4 --tile 360   sheet layout; tile = width in px (height = 3/4 width)
  --out DIR            default: <DIR>/_grids/<mode>
Each tile has a camera colour stripe on top and, when ffmpeg has drawtext, a label "HH:MM:SS cam  filename"
(time after shift). Every sheet gets a <sheet>.txt index: position -> time, camera, file.
Prints the sheet paths; open them with the image viewer tool.
"""
import argparse
import json
import re
import shutil
import subprocess
import sys
import tempfile
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta
from pathlib import Path

EXTS = ["jpg", "jpeg", "heic", "heif", "png", "tif", "tiff", "arw", "cr2", "cr3", "nef", "dng", "raf", "orf", "rw2"]
RAW = {"heic", "heif", "arw", "cr2", "cr3", "nef", "dng", "raf", "orf", "rw2"}
FONTS = ["/System/Library/Fonts/Supplemental/Arial.ttf", "/System/Library/Fonts/Helvetica.ttc",
         "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", "C:/Windows/Fonts/arial.ttf"]

ap = argparse.ArgumentParser()
ap.add_argument("--dir", default="input")
ap.add_argument("--by", choices=["camera", "time", "name"], default="camera")
ap.add_argument("--from", dest="t_from")
ap.add_argument("--to", dest="t_to")
ap.add_argument("--camera", action="append", default=[])
ap.add_argument("--files")
ap.add_argument("--nodate", action="store_true")
ap.add_argument("--shift", action="append", default=[])
ap.add_argument("--every", type=int, default=1)
ap.add_argument("--cols", type=int, default=5)
ap.add_argument("--rows", type=int, default=4)
ap.add_argument("--tile", type=int, default=360)
ap.add_argument("--out")
a = ap.parse_args()

for tool in ("ffmpeg", "exiftool"):
    if not shutil.which(tool):
        sys.exit(f"{tool} not found (brew install {tool})")
DIR = Path(a.dir).resolve()
if not DIR.is_dir():
    sys.exit(f"No such folder: {DIR}")
W, H = a.tile, a.tile * 3 // 4
FONT = next((f for f in FONTS if Path(f).exists()), None)


def parse_shift(s):
    m = re.fullmatch(r"([+-])(\d+):(\d{2})(?::(\d{2}))?", s.strip())
    if not m:
        sys.exit(f"Bad shift: {s}")
    sign, h, mi, sec = m.groups()
    td = timedelta(hours=int(h), minutes=int(mi), seconds=int(sec or 0))
    return -td if sign == "-" else td


shifts = {k.strip(): parse_shift(v) for k, _, v in (s.rpartition("=") for s in a.shift)}

cmd = ["exiftool", "-j", "-q", "-fast", "-n"]
for e in EXTS:
    cmd += ["-ext", e]
cmd += ["-EXIF:DateTimeOriginal", "-EXIF:SubSecTimeOriginal", "-EXIF:OffsetTimeOriginal", "-Model",
        "-Orientation", str(DIR)]
items = [it for it in json.loads(subprocess.run(cmd, capture_output=True, text=True).stdout or "[]")
         if Path(it["SourceFile"]).parent == DIR]


def to_dt(v):
    try:
        return datetime.strptime(str(v)[:19], "%Y:%m:%d %H:%M:%S")
    except ValueError:
        return None


def hms(s):
    parts = [int(x) for x in s.split(":")] + [0]
    return timedelta(hours=parts[0], minutes=parts[1], seconds=parts[2])


rows = []
for it in items:
    model = str(it.get("Model", "") or "?")
    off = str(it.get("OffsetTimeOriginal", "") or "")
    cam = f"{model}@{off}" if off else model
    dt = to_dt(it.get("DateTimeOriginal", ""))
    if dt:
        day = f"{model}@{dt:%Y:%m:%d}"
        dt += shifts.get(cam, shifts.get(day, shifts.get(model, timedelta())))
    rows.append(dict(path=Path(it["SourceFile"]), cam=cam, dt=dt, sub=str(it.get("SubSecTimeOriginal", "")),
                     orient=int(it.get("Orientation") or 1)))

if a.files:
    want = {f.strip() for f in a.files.split(",")}
    rows = [r for r in rows if r["path"].name in want]
if a.nodate:
    rows = [r for r in rows if r["dt"] is None]
if a.camera:
    rows = [r for r in rows if any(c in r["cam"] for c in a.camera)]
if a.t_from or a.t_to:
    lo, hi = hms(a.t_from or "00:00"), hms(a.t_to or "23:59:59")
    rows = [r for r in rows if r["dt"] and lo <= timedelta(hours=r["dt"].hour, minutes=r["dt"].minute,
                                                          seconds=r["dt"].second) <= hi]
if not rows:
    sys.exit("No photos match.")

never = datetime.max
if a.by == "name":
    groups = {"all": sorted(rows, key=lambda r: r["path"].name)}
elif a.by == "time":
    groups = {"all": sorted(rows, key=lambda r: (r["dt"] or never, r["sub"], r["path"].name))}
else:
    groups = defaultdict(list)
    for r in rows:
        groups[r["cam"]].append(r)
    groups = {k: sorted(v, key=lambda r: (r["dt"] or never, r["sub"], r["path"].name)) for k, v in groups.items()}
groups = {k: v[::max(a.every, 1)] for k, v in groups.items()}

cams = sorted({r["cam"] for r in rows})
short = {c: chr(65 + i) if i < 26 else str(i) for i, c in enumerate(cams)}
out = Path(a.out).resolve() if a.out else DIR / "_grids" / a.by
out.mkdir(parents=True, exist_ok=True)
tmp = Path(tempfile.mkdtemp(prefix="grid_"))
ROT = {3: "transpose=1,transpose=1,", 6: "transpose=1,", 8: "transpose=2,"}


def esc(s):
    return s.replace("\\", "\\\\").replace(":", "\\:").replace("'", "\u2019").replace("%", "\\%")


COLORS = ["0xe6194b", "0x3cb44b", "0xffe119", "0x4363d8", "0xf58231", "0x911eb4", "0x46f0f0", "0xf032e6",
          "0xbcf60c", "0xfabebe", "0x008080", "0xe6beff"]
color = {c: COLORS[i % len(COLORS)] for i, c in enumerate(cams)}
HAS_TEXT = " drawtext " in subprocess.run(["ffmpeg", "-hide_banner", "-filters"], capture_output=True, text=True).stdout
FS = max(W // 22, 11)


def thumb(job):
    i, r = job
    dst = tmp / f"t{i:05d}.jpg"
    src = r["path"]
    if src.suffix.lower().lstrip(".") in RAW:
        # RAW/HEIC: decode the embedded JPEG preview instead.
        prev = tmp / f"p{i:05d}.jpg"
        for tag in ("-PreviewImage", "-JpgFromRaw", "-ThumbnailImage"):
            data = subprocess.run(["exiftool", "-b", tag, str(src)], capture_output=True).stdout
            if len(data) > 1000:
                prev.write_bytes(data)
                src = prev
                break
    # Camera colour stripe on top, so cameras can be told apart at a glance even without text.
    vf = (f"{ROT.get(r['orient'], '')}scale={W}:{H}:force_original_aspect_ratio=decrease,"
          f"pad={W}:{H}:(ow-iw)/2:(oh-ih)/2:color=0x202020,"
          f"drawbox=x=0:y=0:w=iw:h={max(H // 24, 6)}:color={color[r['cam']]}:t=fill")
    if HAS_TEXT:
        label = (f"{r['dt']:%H:%M:%S}" if r["dt"] else "--:--:--") + f" {short[r['cam']]}  {r['path'].name}"
        font = f"fontfile='{FONT}':" if FONT else ""
        vf += (f",drawtext={font}text='{esc(label)}':fontsize={FS}:fontcolor=white:"
               f"box=1:boxcolor=black@0.65:boxborderw=4:x=4:y=h-th-6")
    res = subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(src), "-frames:v", "1", "-vf", vf,
                          "-q:v", "4", str(dst)], capture_output=True, text=True)
    if res.returncode or not dst.exists():
        # Grey placeholder with a red cross so the grid keeps its order; the index marks it UNREADABLE.
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", f"color=c=0x505050:s={W}x{H}",
                        "-frames:v", "1", "-vf", f"drawbox=x=0:y=0:w=iw:h=ih:color=red:t=8", str(dst)],
                       capture_output=True)
        r["unreadable"] = True
    return dst


per = a.cols * a.rows
sheets = []
for key, rs in groups.items():
    slug = re.sub(r"[^A-Za-z0-9+-]+", "_", key).strip("_") or "cam"
    for page in range(0, len(rs), per):
        chunk = rs[page:page + per]
        with ThreadPoolExecutor(8) as ex:
            thumbs = list(ex.map(thumb, enumerate(chunk, start=page)))
        lst = tmp / "list.txt"
        lst.write_text("".join(f"file '{t}'\n" for t in thumbs))
        n = page // per + 1
        sheet = out / f"{slug}_{n:02d}.jpg"
        rows_used = -(-len(chunk) // a.cols)
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", str(lst),
                        "-vf", f"tile={a.cols}x{rows_used}:padding=4:margin=4:color=0x101010",
                        "-frames:v", "1", "-q:v", "3", str(sheet)], check=True)
        first = next((r["dt"] for r in chunk if r["dt"]), None)
        last = next((r["dt"] for r in reversed(chunk) if r["dt"]), None)
        span = f"{first:%H:%M:%S}-{last:%H:%M:%S}" if first and last else "no time"
        # Index: tile position -> file, so the sheet can be read even when ffmpeg cannot draw text.
        idx = [f"# {sheet.name}: {a.cols} columns, read left to right, top to bottom",
               "# pos  row,col  time      cam  file"]
        for j, r in enumerate(chunk):
            t = f"{r['dt']:%H:%M:%S}" if r["dt"] else "--:--:--"
            idx.append(f"{j + 1:5d}  r{j // a.cols + 1},c{j % a.cols + 1:<3d} {t}  {short[r['cam']]:3s}  {r['path'].name}"
                       + ("  UNREADABLE" if r.get("unreadable") else ""))
        sheet.with_suffix(".txt").write_text("\n".join(idx) + "\n")
        sheets.append(f"{sheet}  [{key}] {len(chunk)} photos {span}")
        for t in thumbs:
            t.unlink(missing_ok=True)
shutil.rmtree(tmp, ignore_errors=True)

print("Cameras (stripe colour):", ", ".join(f"{short[c]}={c} {color[c]}" for c in cams))
if not HAS_TEXT:
    print("ffmpeg has no drawtext: tiles are unlabelled; read <sheet>.txt for position -> file/time.")
if shifts:
    print("Shifts applied:", a.shift)
print(f"{len(sheets)} sheet(s) in {out}:")
for s in sheets:
    print("  " + s)
