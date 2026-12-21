# file-organizer

A command line tool that sorts a messy folder, like Downloads, into
`Images`, `Documents`, `Videos`, `Audio`, `Archives`, `Code`, `Installers` and `Other`.

## Safety rules

1. **Never delete anything.** Files are only moved.
2. **Dry run by default.** Nothing moves until you add `--apply`.
3. **Never overwrite.** If `report.pdf` already exists, the new one becomes `report (1).pdf`.
4. **Skip what isn't finished or meant to be seen:** downloads in progress, hidden files and system files.
5. **Only loose files.** Folders and everything inside them are left alone.
6. **Every run is logged,** so `organize undo` can put everything back.
