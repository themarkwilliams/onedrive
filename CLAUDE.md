# onedrive: notes for Claude

A repo of OneDrive tools, one folder each, each its own uv project (`pyproject.toml`, `.pref\`, `.cmd\` launcher,
`README.md`, `CLAUDE.md`). **This repo is public** (`themarkwilliams/onedrive`): nothing private or secret goes in
it, notes included.

| Folder | What |
|---|---|
| `photo-namer\` | Renames and moves camera uploads; Task Till Dawn every 30 minutes (`photo-namer\CLAUDE.md`) |
| `assets\` | Repo artwork (gitignored) |

A new tool gets its own folder, its own uv project (mark-modules path `../../mark-modules`), a launcher that calls
mark-modules' `runjob.cmd` by a relative path (`%~dp0..\..\..\mark-modules\bin\runjob.cmd`), and a row here and in `README.md`.

## Issues

To-dos, bugs and deferred work are GitHub issues in `themarkwilliams/onedrive` (rules: `C:\Code\issues.md`),
never TODO files or notes. Area labels: `rename` (dates, names and moves, `photo-namer\main.py`), `scheduling`
(the Task Till Dawn job and launcher), `logging` (the job log and levels).
