#!/usr/bin/env python3
"""Regression: a $TMPDIR that is valid but too long for dir + "/name"
must fall back to /tmp, not kill the shell.

THE BUG: tmp_dir() accepted a 1010-char writable $TMPDIR (<= PATH_MAX),
mkostemp then failed with ENAMETOOLONG once the template was appended, and
a >= 64 KiB heredoc turned that into "[ERROR] ... File name too long" and
exit(). bash silently uses /tmp.

THE FIX: tmp_mkstemp retries once in TMP_DIR on ENAMETOOLONG / ENOENT /
EACCES / ENOTDIR; a heredoc backing failure now fails the command instead
of exiting the shell.

Usage: python3 tmpdir_long_fallback_test.py /path/to/shell
"""
import os
import shutil
import subprocess
import sys
import tempfile

SHELL = os.path.abspath(sys.argv[1])
BIG = "v=$(printf %070000d 0); "
CASES = {
    "heredoc": BIG + "cat <<EOF | wc -c\n$v\nEOF\necho after",
    "herestring": BIG + "cat <<< \"$v\" | wc -c; echo after",
    "heredoc 3<<": BIG + "/bin/sh -c 'wc -c <&3' 3<<EOF\n$v\nEOF\necho after",
}
WANT = ["70001", "after"]
FAILS = []


def long_dir(root):
    """Return a directory path of 1010 characters under root."""
    cur = root
    os.chdir(root)
    while len(cur) < 1010:
        part = "d" * min(200, 1010 - len(cur) - 1)
        os.mkdir(part)
        os.chdir(part)
        cur += "/" + part
    return cur


def main():
    root = os.path.realpath(tempfile.mkdtemp(prefix="tmpdir_long_"))
    try:
        target = long_dir(root)
        os.chdir("/")
        for name, cmd in CASES.items():
            env = dict(os.environ, TMPDIR=target)
            r = subprocess.run([SHELL, "-c", cmd], capture_output=True,
                               env=env, timeout=30, stdin=subprocess.DEVNULL)
            got = r.stdout.decode().split()
            ok = got == WANT and r.returncode == 0
            print(("ok   " if ok else "FAIL ") + name,
                  "" if ok else f"got={got} rc={r.returncode} "
                  f"err={r.stderr.decode()[:120]!r}")
            if not ok:
                FAILS.append(name)
    finally:
        os.chdir("/")
        shutil.rmtree(root, ignore_errors=True)
    sys.exit(1 if FAILS else 0)


main()
