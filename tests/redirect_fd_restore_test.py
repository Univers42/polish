#!/usr/bin/env python3
"""A redirect on any fd of an in-process command is undone afterwards (#412).

Builtins, functions and compounds run inside the shell and used to give
back only fds 0-2, so `: 4</etc/hosts` left fd 4 open for the rest of the
script and for every child.  Every exit path of such a command must leave
the shell's fd table exactly as it found it; the list of open fds from a
child before and after is the oracle (bash agrees on every case).

  exit paths: normal, `return`, `break`, `continue`, a trap firing inside,
      a failing special builtin that aborts the shell.
  growth: 1000 iterations of a loop with a here-document on fd 3 add no fd.
  persistence: a bare `exec`, `command exec` and `exec cmd` keep theirs.

Usage: python3 redirect_fd_restore_test.py [/path/to/hellish]
"""
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "helpers"))
from testkit import Checks, shell_path  # noqa: E402

SHELL = shell_path()
CHECKS = Checks()
check = CHECKS.check
ORACLE = os.path.expanduser("~/bash-5.3.9/bin/bash")
FDDIR = "/proc/self/fd" if os.path.isdir("/proc/self/fd") else "/dev/fd"
LS = "ls " + FDDIR
ENV = dict(os.environ, HELLISH_BANNER="0", HELLISH_NO_UPDATE_CHECK="1")


def run(shell, script, flags=()):
    r = subprocess.run([shell, *flags, "-c", script], env=ENV, cwd=HERE,
                       stdin=subprocess.DEVNULL, capture_output=True, text=True,
                       timeout=60)
    return re.sub(r"^\S*(bash|hellish)\S*: (line \d+: )?", "",
                  r.stdout + r.stderr, flags=re.M)


def same_fds(name, body):
    """`body` must leave the fd list as it found it (listed before/after)."""
    script = "b=$(%s); %s; a=$(%s); [ \"$a\" = \"$b\" ] && echo SAME" \
        % (LS, body, LS)
    out = run(SHELL, script)
    check("fds restored: " + name, out.strip().endswith("SAME"), out[-300:])


def same_as_bash(name, script):
    if not os.path.exists(ORACLE):
        return
    want = run(ORACLE, script, ("--posix",))
    got = run(SHELL, script)
    check("matches bash: " + name, got == want,
          "want %r got %r" % (want[-120:], got[-120:]))


def main():
    f = "/etc/hosts"
    same_fds("builtin", ": 4<%s; : 11>/dev/null 12>/dev/null" % f)
    same_fds("brace group", "{ :; } 5<%s 6>/dev/null" % f)
    same_fds("function", "g() { :; }; g 7<%s; g 3<<< hi" % f)
    same_fds("return", "g() { { return 2; } 4<%s; }; g" % f)
    same_fds("function return", "g() { : ; return 3; }; g 4<%s" % f)
    same_fds("break", "for i in 1 2; do { :; break; } 4<%s; done" % f)
    same_fds("continue", "for i in 1 2; do { :; continue; } 4<%s; done" % f)
    same_fds("trap", "trap ': 5<%s' USR1; kill -USR1 $$" % f)
    same_fds("while", "while read l; do :; done 3<%s" % f)
    same_fds("if", "if :; then :; fi 4>/dev/null")
    same_fds("case", "case 1 in 1) : ;; esac 4<%s" % f)
    same_fds("nested", "{ { :; } 4<%s; } 3<%s" % (f, f))
    same_fds("pre-opened", "exec 4<%s; : 4</dev/null; : 4<&-; exec 4<&-" % f)
    same_fds("many targets", ": 3<%s 4<%s 5<%s 6<%s 7<%s 8<%s 9<%s 10<%s "
             "11<%s 12<%s 13<%s 14<%s 15<%s 16<%s 17<%s 18<%s 19<%s"
             % ((f,) * 17))
    same_fds("1000 iterations", "i=0; while [ $i -lt 1000 ]; do "
             "i=$((i+1)); : 3<<< x; { :; } 4>/dev/null; done")
    same_as_bash("failing special builtin aborts, fd undone first",
                 "trap 'sh -c \"head -c3 <&4\"; echo exit' EXIT; "
                 "set -o nosuch 4<%s; echo after" % __file__)
    same_as_bash("set -e abort", "trap 'sh -c \"head -c3 <&4\"' EXIT; "
                 "set -e; { false; } 4<%s; echo after" % __file__)

    same_as_bash("closed afterwards", ": 4</etc/hosts; head -c3 <&4")
    same_as_bash("child sees closed",
                 ": 4</etc/hosts; sh -c 'head -c3 <&4'")
    same_as_bash("pre-opened fd comes back",
                 "exec 4<%s; : 4</etc/hosts; head -c5 <&4" % __file__)
    same_as_bash("save never lands on a target",
                 "exec 10>/dev/null; : 10>/dev/null 11>/dev/null; "
                 "echo ok >&10; echo $?; echo z >&11")
    same_as_bash("targets 11 12 closed",
                 ": 11>/dev/null 12>/dev/null; echo z >&11; echo z >&12")
    same_as_bash("bare exec persists", "exec 3<%s; : 3</dev/null; "
                 "head -c3 <&3" % __file__)
    same_as_bash("command exec persists",
                 "command exec 3<%s; head -c3 <&3" % __file__)
    same_as_bash("builtin exec does not",
                 "builtin exec 3<%s; head -c3 <&3" % __file__)
    same_as_bash("exec cmd keeps fd for the program",
                 "exec sh -c 'head -c3 <&3' 3<%s" % __file__)
    return CHECKS.finish()


sys.exit(main())
