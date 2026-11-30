---
name: event-photo-sort
description: 'Sort an event photo album shot on several cameras into one correct timeline: find cameras with a wrong clock or timezone and measure the offset (also visually, from ffmpeg contact-sheet grids of the photos), place photos that lost their EXIF time, rename everything to IMG_YYYYMMDDHHMMSS by real capture time, rewrite EXIF/XMP/IPTC/Finder dates to match, and optionally split the album into folders per event segment. Use whenever the user has a batch of event, wedding, conference or trip photos to order, merge from several photographers, rename by time, fix wrong dates or a camera set to the wrong hour, or check that an album is in order ("xử lý loạt ảnh mới", "sắp xếp album", "đổi tên ảnh theo thời gian", "chỉnh ngày ảnh", "máy ảnh lệch giờ", "ghép ảnh nhiều máy"), even if they only say "loạt ảnh mới".'
---

# Event photo sort

The user drops one event's photos into a folder, then only answers questions and approves commands. You do the rest: analyze, look at the photos, choose options, run the scripts, verify. Never ask the user to run commands or edit files themselves. Talk in the user's language (Vietnamese by default for this user).

Scripts are in this skill's `scripts/` folder (call it `<scripts>`). Every script takes `--dir DIR` (default `./input`), only touches top-level files of DIR, and ignores subfolders starting with `_`. Always pass absolute paths.

Needs `exiftool` and `python3`; `ffmpeg` for grids. Check with `which exiftool ffmpeg` and offer `brew install exiftool ffmpeg` if missing.

## Facts about event batches

- One batch = one event, usually one day. Shots before ~06:00 or after ~22:00 usually mean a wrong camera clock or timezone.
- Several cameras (several photographers, plus phones). Bodies of the same model are told apart by the `OffsetTimeOriginal` tag or by the day.
- Target timezone is usually **+07:00** (Vietnam). If the data hints otherwise (event abroad, a whole batch tagged with another offset), ask.
- An offset tag that differs from +07:00 does not by itself mean a wrong clock. If that camera's time range matches the others, the wall clock was local time and only the tag is wrong: no shift.
- Most photos went through Lightroom/Photoshop; some lost their EXIF on the way (see "Files without capture time").

## Workflow

### 1. Find the folder

Use the folder the user names. Otherwise look for `./input`, then ask. Confirm the photo count before going on.

### 2. Analyze (read-only)

```sh
python3 <scripts>/analyze.py /abs/DIR [--tz +07:00] [--hours 06-22]
```

It prints days, per-camera ranges and offset tags, filename prefix → camera, duplicate seconds, files not on the main day, and WARNINGS: several days, offset tags ≠ tz, shots outside the hours, and a camera whose whole range sits early or late against the others (likely wrong clock, with a rough offset).

### 3. Look at the photos (grids)

Numbers say a camera may be off; pictures say by how much. Build contact sheets and open them with the image viewer tool:

```sh
python3 <scripts>/grid.py --dir /abs/DIR --by time [--from 09:00 --to 10:00] [--shift "MODEL=-01:00:00"]
```

| Goal | Command | What to look for |
|---|---|---|
| Is a camera off, roughly how much? | `--by time` (whole batch, `--every N` if large) | A camera stripe colour that shows a scene the others finished long ago, or shows it early |
| Exact offset | `--by camera --from .. --to ..` around a clear moment, one sheet per camera | The same instant in two cameras: ribbon cut, a speaker's gesture, the group photo, a flash going off, people mid-step |
| Check a proposed shift | `--by time --shift "..."` | Scenes from all cameras now interleave instead of forming blocks |
| Place files without EXIF | `--nodate` next to `--by time` sheets | Which scene each one belongs to; between which two shots it fits |
| Order check after renaming | `--by name` | Out-of-place tiles: a stage photo inside the welcome, a repeated scene later |
| Event segments | `--by time --every N` over the whole day | Where the scene changes: welcome, opening, talks, break, group photo, lunch, party |

Each tile has a colour stripe per camera on top. If ffmpeg has `drawtext`, tiles also carry `time cam filename`; otherwise read `<sheet>.txt` beside each sheet, which maps tile position (row, column) to time, camera and file. Homebrew's default ffmpeg has no drawtext: rely on the index. Keep sheets small enough to read (default 5×4 tiles of 360 px); zoom in with `--from/--to` instead of making huge sheets. Sheets go to `DIR/_grids/`.

Then measure the offset from 3 or more matched pairs spread across the event:

```sh
python3 <scripts>/offset.py --dir /abs/DIR --pair WRONG.JPG=REF.JPG --pair ... 
```

It prints each pair's difference, the median, the spread and the `--shift` to use. Spread under ~10 s: good. A large spread means a wrong pair, or a clock that was changed mid-event (then shift by body/day separately). Pick the reference camera whose times fit the event schedule or a visible clock; phones with network time are usually right.

### 4. Ask the user once

One round of questions (ask-questions tool if available), recommended option first, with short evidence (cite the grid sheet and pairs):

- Event date (default: main day).
- Each suspicious camera: keep, or shift by X (from offset.py).
- Files without capture time: method per group, or leave in `_xu_ly_sau/`.
- **Album layout**: flat folder of `IMG_*` (default), or folders per segment (propose segment names and start times from the grids).
- Backup confirmation: step 6 overwrites the originals.

Skip a question whose answer is obvious and state the assumption instead.

### 5. Rename (dry run, then `--apply`)

```sh
python3 <scripts>/rename_by_time.py --dir /abs/DIR --date YYYY:MM:DD [--shift "MODEL=+HH:MM:SS"] [--invalid neighbor,modifydate] [--set "NAME=YYYY:MM:DD HH:MM:SS"] [--apply]
```

- Same-second files get `_1`, `_2`… (ordered by SubSec, then name).
- Unresolved files move to `DIR/_xu_ly_sau/`. Log: `DIR/_logs/rename_log_<ts>.csv`.
- The dry run tags fallback files `[neighbor]`, `[xmpcreate]`, `[modifydate]`, `[manual]`.
- Several days: `--date 2024:07:06,2024:07:27`. Same-model bodies: `--shift "ILCE-7M3@-04:00=-01:00:16"` (Model@OffsetTag) or `--shift "ILCE-7M3@2024:09:24=+7162:28:42"` (Model@original day). Hours may exceed 24.
- For a file placed by looking at the grid, use `--set` with a time between its neighbours.

### 6. Set dates from the names (dry run, then `--apply`)

```sh
python3 <scripts>/set_date_from_name.py --dir /abs/DIR [--tz +07:00] [--apply]
```

Writes EXIF DateTimeOriginal/CreateDate/ModifyDate and OffsetTime* in the tz, updates existing XMP/IPTC dates, and sets Finder created/modified.

### 7. Segment folders (only if the user chose them)

```sh
python3 <scripts>/organize.py --dir /abs/DIR --segment "01_don-khach=08:00" --segment "02_khai-mac=09:00" ... [--apply]
```

Names: number prefix, short kebab-case, no accents (`03_talk-1`, `05_chup-anh-tap-the`). Dry run first; an empty segment usually means a wrong start time. Logged to `DIR/_logs/`.

### 8. Verify

- `IMG_*` count = analyzed count − files in `_xu_ly_sau`.
- `grid.py --by name --every N` once: scenes should flow in order with no block of one camera out of place.
- Spot-check 2 files: `exiftool -a -G1 -time:all FILE` and `stat -f '%SB' FILE` (Finder created date).

### 9. Report and clean up

Short summary: photos per camera, shifts applied and the evidence, files placed by fallback or by eye, files left in `_xu_ly_sau`, layout. `_grids/` is disposable: offer **one** command to delete it and any temp files you made. Never delete photos or `_logs/` unless asked.

## Files without capture time

| Symptom | Likely cause | Method |
|---|---|---|
| Camera-style name (`HNG_4640`), Lightroom Software, no Model, XMP CreateDate days later | Lightroom export that lost EXIF | `neighbor`: interpolate from same-series numbers; very reliable when neighbours are close |
| Same, but XMP CreateDate is on the event day | Lightroom export that kept capture time in XMP | `xmpcreate` |
| Generic names (`1.JPG`), Photoshop Software, several files share one XMP CreateDate | Photoshop composite from a template | `modifydate` (export time, a bit after capture); not xmpcreate |
| Nothing at all, name without series (`received_4471.jpeg`) | Messaging or social media export | Look at it next to the `--by time` sheets, pick the moment, `--set` a time between its neighbours; or leave in `_xu_ly_sau` |

Default order: `--invalid neighbor,modifydate`, adding `xmpcreate` only after checking the XMP times are not template times.

## Pitfalls

- exiftool `-FileName`/`-d` with a relative dir is relative to the CWD, not the file: use absolute paths.
- Plain `-AllDates=` also overwrites XMP dates and drops the tz; the scripts write the `-EXIF:` group explicitly.
- Read `-EXIF:DateTimeOriginal`, not plain `DateTimeOriginal`: the Composite tag falls back to IPTC/XMP.
- zsh aborts on unmatched globs; quote them or use `(N)`. zsh sometimes drops a leading `cd x &&`: prefer absolute paths over `cd`.
- `mdls` (Spotlight) can show the old date for a while after `set_date_from_name.py`: Spotlight re-indexes later. Check the file itself with `stat -f '%SB' FILE` (birth time) instead.
- RAW and HEIC tiles come from the embedded preview; a red-bordered grey tile means unreadable (marked in the index).
