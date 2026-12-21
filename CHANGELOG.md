# Changelog

## Unreleased

- New `organize categories` command lists every category and its extensions.
- Recognizes more file types: `.m4b` and `.aiff` audio, `.mpg` and `.mpeg` video, and `.kt`, `.swift`, `.rb` and `.php` code.

## 0.1.0

First release.

- `organize sort` sorts loose files into category folders, as a dry run unless `--apply` is given.
- Never overwrites: clashing names get ` (1)`, ` (2)`, ...
- Skips hidden files, system files and unfinished downloads; never touches folders.
- `--by-date` groups files by month inside each category.
- Every run is logged; `organize undo` puts files back and `organize history` lists runs.
- `organize dupes` finds files with identical contents (size, then SHA-256).
- Custom categories from a TOML config file.
- Tests on Windows and Linux with GitHub Actions.
