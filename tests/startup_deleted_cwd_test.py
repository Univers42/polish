#!/usr/bin/env python3
"""A shell started in a directory that no longer exists still splits words.

Issue #381. The default IFS was seeded under the same `if` as $PWD, which
only runs when getcwd() works. Started in a removed directory, with no IFS
inherited, the shell had none at all -- harmless until a script did the
usual save-and-restore dance, after which unquoted expansions stopped
splitting:

    o=$IFS; IFS=:; IFS=$o; set -- $(echo a b c); echo $#     -> 1, bash 3

A removed working directory is not exotic: it is every terminal left open
in a build tree that was since cleaned.

Usage: python3 startup_deleted_cwd_test.py /path/to/hellish
"""
import os
import subprocess
import sys
import tempfile

FAILS = []
SCRIPT = 'o=$IFS; IFS=:; IFS=$o; set -- $(echo a b c); echo "n=$#"'


def check(name, cond, detail=""):
    if cond:
        print("ok   %s" % name)
        return
    print("FAIL %s %s" % (name, detail))
    FAILS.append(name)


def main():
    if len(sys.argv) < 2:
        print("usage: startup_deleted_cwd_test.py /path/to/shell")
        sys.exit(2)
    shell = os.path.abspath(sys.argv[1])
    gone = tempfile.mkdtemp()
    back = os.getcwd()
    os.chdir(gone)
    os.rmdir(gone)
    try:
        run = subprocess.run([shell, "-c", SCRIPT], timeout=30,
                             env={"PATH": "/usr/bin:/bin"},
                             capture_output=True, text=True)
    finally:
        os.chdir(back)
    check("the shell runs in a removed directory",
          run.returncode == 0, "rc=%d err=%r" % (run.returncode,
                                                 run.stderr[-160:]))
    check("word splitting survives an IFS save and restore",
          run.stdout.strip() == "n=3", repr(run.stdout))
    print("\n%d checks failed" % len(FAILS))
    sys.exit(1 if FAILS else 0)


main()
