---
id: apple-libreadline-is-libedit
topic: terminal
applies-to: macOS 13+
status: verified
verified-on: 2026-12-03, macOS 27.2.1 (26B131), arm64
sources: SDK usr/lib/libreadline.tbd; man 3 editline
verify: readlink "$(xcrun --show-sdk-path)/usr/lib/libreadline.tbd"
affects: Makefile
issues: #219, #348
---

The system `libreadline` is a symbolic link to libedit (`libedit.3.tbd`).
It answers `-lreadline` and provides a small compatibility subset of the
GNU readline API, not the hooks this shell uses (`rl_getc_function`,
`rl_signal_event_hook` and about two hundred other symbols).

For the shell: macOS builds need GNU readline from elsewhere (Homebrew's is
keg-only, so the Makefile adds its include and lib directories), a missing
GNU readline must stop the build with a clear message instead of linking
libedit, and a release binary that links Homebrew's dylib only runs on
machines that have it (`otool -L` shows
`/opt/homebrew/opt/readline/lib/libreadline.8.dylib`).
