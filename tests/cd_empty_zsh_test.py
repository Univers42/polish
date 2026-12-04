#!/usr/bin/env python3
"""`cd ""` in the zsh dialect is zsh's silent no-op; elsewhere it is bash's
"null directory" error.

omz-dirhistory binds Down to `cd "$(find . -mindepth 1 -maxdepth 1 -type d
| sort -n | head -n 1)"`. In a directory with no subdirectory that is
`cd ""`: zsh stays put and says nothing, hellish printed
"cd: null directory" on every key press (seen in /.nofollow).

Each case is diffed against the pinned zsh 5.9 (zsh dialect) or bash 5.3.9
--posix (default dialect) when the oracle is installed, and against the
literal expectation otherwise.

Usage: python3 cd_empty_zsh_test.py [/path/to/hellish]
"""
import os
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SHELL = os.path.abspath(sys.argv[1] if len(sys.argv) > 1
                        else os.path.join(ROOT, "build", "bin", "hellish"))
ZSH = os.path.expanduser("~/zsh-5.9/bin/zsh")
BASH = os.path.expanduser("~/bash-5.3.9/bin/bash")
ENV = dict(os.environ, HELLISH_NO_BANNER="1", HELLISH_NO_UPDATE_CHECK="1",
           HELLISH_NO_ANIM="1")
FAILS = []


def check(name, ok, detail=""):
    print(("ok   " if ok else "FAIL ") + name + ("" if ok else "  " + detail))
    if not ok:
        FAILS.append(name)


def run(argv, cwd):
    r = subprocess.run(argv, capture_output=True, text=True, env=ENV,
                       cwd=cwd, timeout=30)
    return r.stdout, r.stderr.replace(argv[0], "SH"), r.returncode


def main():
    with tempfile.TemporaryDirectory() as d:
        d = os.path.realpath(d)
        body = 'cd ""; echo "rc=$?"; pwd'
        out, err, _ = run([SHELL, "-c", "set -o zsh; " + body], d)
        check("zsh dialect: cd \"\" is a silent no-op",
              out == "rc=0\n%s\n" % d and err == "", repr((out, err)))
        if os.path.exists(ZSH):
            zout, _, _ = run([ZSH, "-fc", body], d)
            check("zsh dialect matches zsh 5.9", out == zout, repr(zout))
        fn = ('function w(){ cd "$(find . -mindepth 1 -maxdepth 1 -type d '
              '| head -n 1)" || return 1; }\n')
        path = os.path.join(d, "w.zsh")
        with open(path, "w") as f:
            f.write(fn)
        out, err, _ = run([SHELL, "-c", '. %s; w; echo "rc=$?"; pwd' % path],
                          d)
        check("function from a .zsh file keeps zsh's cd \"\"",
              out == "rc=0\n%s\n" % d and err == "", repr((out, err)))
        out, err, rc = run([SHELL, "-c", body], d)
        check("default dialect: still bash's null directory error",
              rc == 0 and out.startswith("rc=1\n") and "null directory" in err,
              repr((out, err)))
        if os.path.exists(BASH):
            bout, _, _ = run([BASH, "--posix", "-c", body], d)
            check("default dialect matches bash", out == bout, repr(bout))
    print("FAILED: " + ", ".join(FAILS) if FAILS else "all ok")
    return 1 if FAILS else 0


sys.exit(main())
