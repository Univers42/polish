#!/usr/bin/env python3
"""Regression test: `-l` is a synonym for `--login`.

bash accepts -l (and +l, since the sign is ignored for invocation flags) and
sources /etc/profile then ~/.profile.  The short-option scanner accepted the
letter but never acted on it, so `-l -c ...` silently skipped the profile
while argv[0]="-polish" worked.

Each case runs with an empty environment and a temp HOME whose .profile
prints a marker, and asserts the marker appears exactly when bash's does.

Usage: python3 login_short_flag_test.py /path/to/hellish
"""
import shutil
import subprocess
import sys
import tempfile

SHELL = sys.argv[1]
MARK = "LOGIN_PROFILE_READ"
CASES = [
    (["-l", "-c", "true"], "", True),
    (["-lc", "true"], "", True),
    (["-cl", "true"], "", True),
    (["+l", "-c", "true"], "", True),
    (["--login", "-c", "true"], "", True),
    (["-c", "true"], "", False),
    (["-il"], "exit\n", True),
]


def run(home, args, stdin):
    env = {"HOME": home, "HELLISH_NO_UPDATE_CHECK": "1",
           "HELLISH_BANNER": "0", "ASAN_OPTIONS": "symbolize=0"}
    r = subprocess.run([SHELL] + args, input=stdin, env=env,
                       capture_output=True, text=True, timeout=20)
    return MARK in r.stdout


def main():
    home = tempfile.mkdtemp()
    fails = 0
    try:
        with open(home + "/.profile", "w") as f:
            f.write("echo %s\n" % MARK)
        for args, stdin, want in CASES:
            got = run(home, args, stdin)
            ok = got == want
            fails += not ok
            print("%s %s: profile read=%s (want %s)"
                  % ("ok  " if ok else "FAIL", " ".join(args), got, want))
    finally:
        shutil.rmtree(home)
    sys.exit(1 if fails else 0)


main()
