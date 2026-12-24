# photo-namer: notes for Claude

Renames camera uploads to `YYYY-MM-DD HH.MM.SS.ext` and moves them to the destination folder (`main.py final`).
Running it and config keys: `README.md`. Part of the public `onedrive` repo (`..\CLAUDE.md`): nothing private or
secret goes in it, notes included.

## How it runs

- Task Till Dawn on xps, "OneDrive Photo Namer", every 30 minutes, via `.cmd\final-mode.cmd` under mark-modules' job
  runner (25 min timeout, homelab#254). Log: `C:\Code\.logs\onedrive-photo-namer.rename.log`; Grafana's `xps-jobs`
  alerts cover it.
- Logs through `mark_log` since 2026-11-13: each rename at INFO, "Filename already used" at WARNING (#2).
- Ask Mark before adding or changing a schedule.

## Config and secrets

`.pref\config.json` is gitignored since 2026-12-23 (#6; the repo is public and it held local paths; it was tracked
before, so older commits still have it). `.pref\config.example.json` is the tracked template. `.pref\config-u.json`
(an alternate config) is gitignored too.

## Gotchas and decisions

- Lives in `C:\Code\onedrive\photo-namer` since 2026-12-19 (was `C:\Code\onedrive-photo-namer`); the job and its
  log keep the name `onedrive-photo-namer`.
- `desktop.ini` is skipped; a file whose date can't be read (e.g. `IMG_20260906_130656.jpg`) stays in the source
  folder.
- A video with no `creation_time` tag (re-encoded, e.g. `2026_11_19_16_27_34_0.mp4`) is dated from a
  `YYYY_MM_DD_HH_MM_SS[_n]` file name, else it stays in the source folder; before #4 one such file crashed every run.
- **Pixel names carry UTC** (`PXL_20261113_201033636` was taken at 14:10:33 local): the name fallback converts it
  (#6, 2026-12-23; before, a DNG that Pillow can't read got the UTC time). `IMG_` names are local time.
- Only files directly in the source folder are handled; subfolder files always failed to move (#6).
- Levels: each rename INFO; "Date not determinable", "Filename already used" and a file that can't be moved WARNING
  (left for the next run); a spreadsheet that can't be saved ERROR and exit 1.
- `.gitignore` ignored itself until 2026-11-13, and the README was tracked as `readme.md`; both fixed then.

## Issues

In `themarkwilliams/onedrive`; see `..\CLAUDE.md`.
