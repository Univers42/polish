---
id: apple-posix-spawn-attributes
topic: process
applies-to: macOS 13+
status: verified
verified-on: 2026-12-03, macOS 27.2.1 (26B131), arm64
sources: SDK usr/include/spawn.h; SDK usr/include/sys/spawn.h; man 2 posix_spawn
verify: grep -ohE 'POSIX_SPAWN_(SETPGROUP|SETSIGDEF|SETSIGMASK|SETSID|CLOEXEC_DEFAULT|SETEXEC)|posix_spawn_file_actions_add(f)?chdir_np' "$(xcrun --show-sdk-path)"/usr/include/spawn.h "$(xcrun --show-sdk-path)"/usr/include/sys/spawn.h | sort -u
affects: src/platform/posix/exe_bg.c, src/platform/posix/job_pgrp.c
issues: #252
---

Darwin's `posix_spawn` covers most of what a shell does between `fork` and
`exec`: process group (`POSIX_SPAWN_SETPGROUP`), default signal
dispositions and mask (`SETSIGDEF`, `SETSIGMASK`), a new session
(`POSIX_SPAWN_SETSID`), close-on-exec for every descriptor not named
(`POSIX_SPAWN_CLOEXEC_DEFAULT`), a working directory
(`posix_spawn_file_actions_addchdir_np`, `addfchdir_np`), and exec without
a new process (`POSIX_SPAWN_SETEXEC`).

There is no attribute for the controlling terminal: handing the foreground
to the child's group still needs `tcsetpgrp` from the parent, after the
child exists.

`vfork` is declared deprecated in the same SDK (`unistd.h`: "Use
posix_spawn or fork"), so it is not an option for a cheap path.

Whether `posix_spawn` is faster than `fork` plus `exec` for this shell on
macOS is not measured yet; #252 requires that number before any change.
