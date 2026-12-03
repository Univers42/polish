---
id: apple-bin-bash-is-3-2
topic: session
applies-to: macOS 13+
status: verified
verified-on: 2026-12-03, macOS 27.2.1 (26B131), arm64
sources: /bin/bash --version; /private/var/select/sh
verify: /bin/bash --version | head -1; readlink /private/var/select/sh
affects: Makefile, tests/benchmark, tests/tester
issues: #349, #216
---

`/bin/bash` is bash 3.2.57 and will stay there (later versions are GPLv3).
It has no associative arrays (`declare -A`), no `mapfile`, no `${var,,}`
and no `|&`. `/bin/sh` runs whatever `/private/var/select/sh` points at,
which is `/bin/bash` by default, in POSIX mode.

For the shell: any script the Makefile runs with a pinned `/bin/bash` must
stay within bash 3.2, or must be run with a newer bash found on `PATH`.
The golden suite is unaffected in what it compares, because it prepends the
pinned 5.3.9 oracle to `PATH`; only the harness itself runs under 3.2.
