---
id: apple-signal-numbers
topic: signals
applies-to: macOS 13+
status: verified
verified-on: 2026-12-03, macOS 27.2.1 (26B131), arm64
sources: SDK usr/include/sys/signal.h; man 3 signal
verify: grep -nE 'define[[:space:]]+(__DARWIN_NSIG|SIGBUS|SIGUSR1|SIGCHLD|SIGINFO|SIGEMT)[[:space:]]' "$(xcrun --show-sdk-path)/usr/include/sys/signal.h"
affects: incs/shell.h, src/builtins/builtin_trap.c, src/builtins/builtin_kill.c
issues: #341
---

Darwin has 31 signals (`NSIG` is 32, counting 0) and no realtime signals.
The numbers differ from Linux above 6: `SIGEMT` 7, `SIGBUS` 10, `SIGCHLD`
20, `SIGINFO` 29, `SIGUSR1` 30, `SIGUSR2` 31. Linux has `SIGBUS` 7,
`SIGUSR1` 10, `SIGCHLD` 17 and realtime signals 34..64. `SIGEMT` and
`SIGINFO` do not exist on Linux; `SIGSTKFLT` and `SIGPWR` do not exist on
Darwin.

For the shell: a numeric signal spec is host-dependent (`kill -10` is
SIGUSR1 on Linux and SIGBUS on macOS), `SH_NSIG` 65 admits numbers Darwin
does not have, and any table of names must come from the `SIG*` macros of
the host, never from literal numbers.
