---
id: apple-login-path-helper
topic: session
applies-to: macOS 13+
status: verified
verified-on: 2026-12-03, macOS 27.2.1 (26B131), arm64
sources: /etc/profile; /etc/zprofile; man 8 path_helper
verify: grep -n path_helper /etc/profile /etc/zprofile; cat /etc/paths
affects: src/core/profile.c, incs/sys.h
issues: #223
---

On macOS the system `PATH` is not built into the shell. `/etc/profile` (and
`/etc/zprofile`) run `eval $(/usr/libexec/path_helper -s)`, which
assembles `PATH` from `/etc/paths` and the files in `/etc/paths.d`. Terminal
emulators start the user's shell as a login shell, so this runs for every
new window. `/etc/paths` here is `/usr/local/bin`,
`/System/Cryptexes/App/usr/bin`, `/usr/bin`, `/bin`, `/usr/sbin`, `/sbin`.

For the shell: a login polish that sources `/etc/profile` gets the right
`PATH` for free, a non-login one inherits it, and the compiled-in default
`PATH` (`DFT_PATH`) is only a last resort. Homebrew adds its own directory
from the user's profile (`/opt/homebrew/bin` on arm64, `/usr/local/bin` on
Intel), not through `path_helper`.
