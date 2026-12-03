---
id: apple-maxfiles-256
topic: process
applies-to: macOS 13+
status: verified
verified-on: 2026-12-03, macOS 27.2.1 (26B131), arm64
sources: launchctl limit maxfiles; man 2 getrlimit
verify: launchctl limit maxfiles
affects: src/builtins/builtin_ulimit.c, src/expander/redir_fd.c
issues: #352
---

The default soft limit on open files is 256 with an unlimited hard limit
(`launchctl limit maxfiles` prints `256 unlimited`). A process started from
an application that raised it inherits the raised value, so `ulimit -n` in
a given terminal can be far higher; Linux usually starts at 1024.

For the shell: `sysconf(_SC_OPEN_MAX)` can return 256 or about a million on
the same machine, so nothing may loop over "every possible descriptor", and
tests that open many descriptors must not assume 1024.
