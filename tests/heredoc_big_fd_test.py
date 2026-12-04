#!/usr/bin/env python3
"""Regression: a >= 64 KiB heredoc/herestring must survive exec when its
backing fd already is the redirect target.

THE BUG: tmp_mkstemp opens the scratch file O_CLOEXEC. With stdin closed
(`<&-`) the file lands on fd 0, so `wc -c <<< "$big"` skipped dup2
(src == dst), FD_CLOEXEC stayed set, and the exec'd child had no stdin.

THE FIX: apply_redir_now clears FD_CLOEXEC when the fd already is the
target (src/execution/fd_keep.c).

Usage: python3 heredoc_big_fd_test.py /path/to/shell
"""
import os
import subprocess
import sys

SHELL = sys.argv[1]
BIG = "v=$(printf %070000d 0); "
CASES = {
    "herestring, stdin closed": BIG + "/bin/sh -c 'wc -c' <<< \"$v\"",
    "herestring group, stdin closed":
        BIG + "{ /bin/sh -c 'wc -c'; } <<< \"$v\"",
    "heredoc in cmdsub, stdin closed":
        "x=$(cat <<EOF\n$(printf %070000d 0)\nEOF\n); echo ${#x}",
    "herestring 3, stdin closed":
        BIG + "/bin/sh -c 'wc -c <&3' 3<<< \"$v\"",
}
FAILS = []


def close_stdin():
    os.close(0)


def run(shell, cmd):
    r = subprocess.run([shell, "-c", cmd], capture_output=True, timeout=30,
                       preexec_fn=close_stdin)
    return r.stdout.decode().split(), r.returncode


def main():
    for name, cmd in CASES.items():
        got = run(SHELL, cmd)
        want = (["70001"], 0) if "echo" not in cmd else (["70000"], 0)
        ok = got == want
        print(("ok   " if ok else "FAIL ") + name,
              "" if ok else f"got={got} want={want}")
        if not ok:
            FAILS.append(name)
    sys.exit(1 if FAILS else 0)


main()
