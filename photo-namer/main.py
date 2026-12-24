"""Rename camera uploads to 'YYYY-MM-DD HH.MM.SS.ext' and move them to the destination folder.

Usage: main.py [final]  (proof mode, the default, only shows what it would do; README.md)
"""
import json
import logging
import os
import re
import shutil
import sys
from datetime import datetime

import dateutil.parser
import ffmpeg
import pytz
from mark_modules import mark_log
from openpyxl import load_workbook
from PIL import Image

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
CONFIG_PATH = os.path.join(SCRIPT_DIR, '.pref', 'config.json')
SYSTEM_FILES = ('desktop.ini', 'thumbs.db', '.ds_store')  # onedrive#1
PICTURE_EXTS = ('.png', '.jpg', '.jpeg', '.dng')
VIDEO_EXTS = ('.mp4',)
EXIF_DATE_ORIGINAL, EXIF_DATE_DIGITIZED = 36867, 36868
NEW_NAME = "%Y-%m-%d %H.%M.%S"

# Dates in file names, tried when the metadata has none
SCREENSHOT_NAME = re.compile(r'^Screenshot_(\d{8}-\d{6})')               # Screenshot_20250108-143022.png
UNDERSCORE_NAME = re.compile(r'^(\d{4})_(\d{2})_(\d{2})_(\d{2})_(\d{2})_(\d{2})(?:_\d+)?$')  # re-encoded videos (#4)
PXL_NAME = re.compile(r'^PXL_(\d{8})_(\d{6})')  # PXL_20251009_235442470.RAW-02.ORIGINAL.dng; the time is UTC
IMG_NAME = re.compile(r'^IMG_(\d{8})_(\d{6})')  # IMG_20260906_130656.jpg; local time
DONE_NAME = re.compile(r'^(\d{4}-\d{2}-\d{2} \d{2}\.\d{2}\.\d{2})')  # already 'YYYY-MM-DD HH.MM.SS'

log = logging.getLogger('onedrive-photo-namer')


def video_date(path, timezone):
    """The recording time from a video's creation_time tag, in the configured time zone; None if it has none."""
    probe = ffmpeg.probe(path)
    # the tag can be on any stream or on the container; re-encoded videos may have none (onedrive#4)
    tagsets = [s.get('tags', {}) for s in probe.get('streams', [])] + [probe.get('format', {}).get('tags', {})]
    created = next((t['creation_time'] for t in tagsets if 'creation_time' in t), None)
    if created is None:
        return None
    return dateutil.parser.isoparse(created).astimezone(timezone)


def picture_date(path, name, ext):
    """When a picture was taken, from EXIF (original, then digitized); None if there's no readable date."""
    try:
        with Image.open(path) as im:
            exif = im._getexif() or {}
    except Exception:  # not an image Pillow can read: no EXIF date
        exif = {}
    taken = exif.get(EXIF_DATE_ORIGINAL) or exif.get(EXIF_DATE_DIGITIZED)
    if taken:
        try:
            return datetime.strptime(taken, "%Y:%m:%d %H:%M:%S")
        except (TypeError, ValueError):
            pass
    if ext == ".jpeg":  # the plant-checking app's jpegs have incomplete metadata, but a dated name
        try:
            return datetime.strptime(os.path.splitext(name)[0][:19], "%Y-%m-%dT%H_%M_%S")
        except ValueError:
            pass
    return None


def name_date(name, timezone):
    """A date from the file name (screenshots, Pixel and other camera names, re-encoded videos, names already in
    the target form); None if none fits."""
    stem = os.path.splitext(name)[0]
    try:
        if m := SCREENSHOT_NAME.match(name):
            return datetime.strptime(m.group(1), '%Y%m%d-%H%M%S')
        if m := UNDERSCORE_NAME.match(stem):
            return datetime(*map(int, m.groups()))
        if m := PXL_NAME.match(name):  # Pixel names carry UTC: the photo's EXIF time is the local one
            utc = datetime.strptime(m.group(1) + m.group(2), '%Y%m%d%H%M%S').replace(tzinfo=pytz.utc)
            return utc.astimezone(timezone)
        if m := IMG_NAME.match(name):
            return datetime.strptime(m.group(1) + m.group(2), '%Y%m%d%H%M%S')
        if m := DONE_NAME.match(name):
            return datetime.strptime(m.group(1), NEW_NAME)
    except ValueError:  # an impossible date is no date
        return None
    return None


def file_date(path, name, ext, timezone):
    if ext in PICTURE_EXTS:
        date = picture_date(path, name, ext)
    elif ext in VIDEO_EXTS:
        date = video_date(path, timezone)
    else:
        date = None
    return date or name_date(name, timezone)


def save_rows(log_path, rows):
    """Append the renames to the 'Pictures' sheet of the log spreadsheet."""
    wb = load_workbook(filename=log_path)
    ws = wb["Pictures"]
    for row in rows:
        ws.append(row)
    wb.save(log_path)


def main():
    mark_log.setup_logging(project='onedrive-photo-namer')  # JSON lines; mark-modules' job runner writes them
    final = any(a.upper() == "FINAL" for a in sys.argv[1:])
    with open(CONFIG_PATH, encoding='utf-8') as f:
        config = json.load(f)
    source, dest = config["source"], config["dest"]
    log_path = os.path.join(SCRIPT_DIR, config["log"])
    timezone = pytz.timezone(config["timezone"])
    log.debug("%s mode: %s -> %s", "Final" if final else "Proof", source, dest)

    used = set()  # new names given this run, so two files from the same second get -1, -2
    rows = []
    names = sorted(e.name for e in os.scandir(source) if e.is_file())  # top level only, as it always moved
    for i, name in enumerate((n for n in names if n.lower() not in SYSTEM_FILES), start=1):
        path = os.path.join(source, name)
        ext = os.path.splitext(name)[1].lower()
        try:
            date = file_date(path, name, ext, timezone)
        except ffmpeg.Error as e:
            detail = ((e.stderr or b'').decode(errors='replace').strip().splitlines() or ['?'])[-1][-200:]
            log.warning("%s\t%s: ffprobe couldn't read it: %s", i, name, detail)
            continue
        if date is None:
            log.warning("%s\tDate not determinable: %s", i, name)
            continue

        new_name = date.strftime(NEW_NAME) + ext
        count = 1
        while new_name in used:
            new_name = f"{date.strftime(NEW_NAME)}-{count}{ext}"
            count += 1
        used.add(new_name)
        if count > 1:
            log.warning("%s\tFilename already used: %s gets %s", i, name, new_name)
        if name == new_name:
            log.info("%s\t%s correctly named", i, name)
        else:
            log.info("%s\t%s  ->  %s", i, name, new_name)
        if not final:
            continue
        try:
            os.makedirs(dest, exist_ok=True)
            shutil.move(path, os.path.join(dest, new_name))
        except OSError as e:  # locked by OneDrive's sync and the like: tried again next run
            log.warning("%s\tFile can't be renamed and moved: %s: %s", i, name, e)
            continue
        rows.append([datetime.now(), i, source, name, dest, new_name])

    if rows:
        try:
            save_rows(log_path, rows)
        except OSError as e:  # open in Excel, usually; the files have already moved
            log.error("Couldn't add %s rename(s) to %s: %s. Not logged: %s", len(rows), config["log"], e,
                      "; ".join(f"{r[3]} -> {r[5]}" for r in rows))
            return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
