---
id: apple-apfs-name-insensitive
topic: filesystem
applies-to: macOS 13+, default APFS volume
status: verified
verified-on: 2026-12-03, macOS 27.2.1 (26B131), arm64
sources: diskutil info /; Apple File System Guide (archived)
verify: d=$(mktemp -d) && touch "$d/lower.txt" && test -e "$d/LOWER.TXT" && echo insensitive; rm -rf "$d"
affects: src/glob/glob_dir.c, src/completion/complete_commands.c, src/execution/find_cmd_path2.c
issues: #343
---

The default APFS volume is case-insensitive and normalization-insensitive,
and preserves both: `LOWER.TXT` opens a file created as `lower.txt`, and a
name spelled with a decomposed accent (NFD) opens a file created with the
precomposed one (NFC). `readdir` returns the name as it was created. A
volume can also be formatted case-sensitive, so this is a property of the
volume, not of the OS.

For the shell: `stat`, `access` and `open` succeed for spellings a glob
does not produce. bash on the same volume expands `l*` to `lower.txt` and
leaves `L*` unmatched, because globbing compares against `readdir` names.
Two different strings can therefore name one file: command-hash keys,
`$PWD` after `cd`, and completion candidates must follow bash on macOS, and
no code may conclude "different name, different file".
