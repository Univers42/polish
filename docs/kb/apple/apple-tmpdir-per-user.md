---
id: apple-tmpdir-per-user
topic: filesystem
applies-to: macOS 13+
status: verified
verified-on: 2026-12-03, macOS 27.2.1 (26B131), arm64
sources: man 3 confstr; getconf DARWIN_USER_TEMP_DIR
verify: getconf DARWIN_USER_TEMP_DIR; readlink /tmp
affects: incs/sys.h, src/builtins/builtin_fc.c, src/expander/cmdsub_fast.c, src/expander/redirect_herestring.c, src/heredoc/collect3.c
issues: #342
---

Each user has a private temporary directory under `/var/folders/.../T/`,
exported as `TMPDIR` in every session and returned by
`confstr(_CS_DARWIN_USER_TEMP_DIR)`. `/tmp` still exists but is a symbolic
link to `private/tmp` and is shared by all users.

For the shell: a temp file created under a literal `/tmp` works but lands in
the shared directory, and its path differs from its physical path
(`/private/tmp/...`), which shows up in `pwd -P` and in any comparison of
resolved paths. Temp files belong in `TMPDIR` when it is set.
