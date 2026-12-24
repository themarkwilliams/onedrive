# photo-namer

Renames photos and videos from a camera-upload folder to the Dropbox Camera Uploads naming convention
(`YYYY-MM-DD HH.MM.SS.ext`) and moves them to a destination folder, logging every rename to a spreadsheet. Works on
png, jpg, jpeg, dng and mp4 files; the date comes from the file's metadata or its name (`Screenshot_YYYYMMDD-HHMMSS`,
`PXL_YYYYMMDD_HHMMSS` (UTC, converted to local time), `IMG_YYYYMMDD_HHMMSS`, `YYYY_MM_DD_HH_MM_SS`, or already
`YYYY-MM-DD HH.MM.SS`). Only files directly in the source folder are handled, not subfolders.

## Run it

`uv sync`, then `uv run --frozen main.py` (proof mode: shows what it would do, changes nothing) or
`uv run --frozen main.py final` (makes the changes). Tested on Windows only.

## Configuration

`.pref\config.json` (gitignored; copy `.pref\config.example.json` to start):

| Key | What it is | Example |
|---|---|---|
| `source` | Folder to rename from | `C:\path\Camera Uploads Raw\` |
| `dest` | Where renamed files go | `C:\path\Camera Uploads\` |
| `log` | Spreadsheet the renames are logged to | `log.xlsx` |
| `timezone` | Time zone for dates ([list](https://gist.github.com/heyalexej/8bf688fd67d7199be4a1682b3eec7568)) | `America/Chicago` |

## Schedule

On the author's PC: Task Till Dawn, every 30 minutes, via `.cmd\final-mode.cmd` (final mode, through a shared job
runner that writes a JSON log).

## Output

Renamed files in `dest`, and one row per rename in the `log` spreadsheet (saved only when something was renamed; a
run that can't save it, e.g. because it's open in Excel, exits 1 and lists the renames in its log). Files whose date
can't be read, or that can't be moved, are left where they are with a warning and tried again next run.
