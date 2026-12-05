#!/usr/bin/env python3
"""A failing scratch file or fork is reported, status 1, shell carries on.

Each case preloads tests/helpers/fault_shim.c into the shell and makes one
libc call fail (see the shim for the knobs):

  heredoc, body >= 64 KiB, write() fails (ENOSPC): used to hit an
      ft_assert and kill the whole shell; now bash's
      "cannot create temp file for here-document: <strerror>", status 1,
      and the next command runs.
  heredoc, mkstemp() fails: same text, no `<dir>:` field.
  herestring, mkstemp() fails: was a silent status 1; now the same text.
  fc -e with fork() failing: "fork: <strerror>", status 1 (interactive:
      history needs a pty).

bash with the same shim is the oracle for the three here-document cases.
SKIP when no C compiler is found or the platform ignores the injection
(SIP-protected binaries); the shell under test is our own build, so a
skip means a broken environment, not a hellish bug.

Usage: python3 scratch_fault_test.py [/path/to/hellish]
"""
import os
import re
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "helpers"))
from ptyexpect import Tty  # noqa: E402
from testkit import Checks, shell_path  # noqa: E402

SHELL = shell_path()
CHECKS = Checks()
check = CHECKS.check
ORACLE = os.path.expanduser("~/bash-5.3.9/bin/bash")
BIG = "v=$(printf %070000d 0); "
ENOSPC = "No space left on device"
MSG = "cannot create temp file for here-document: " + ENOSPC


def build_shim(base):
    out = os.path.join(base, "fault_shim.so")
    cmd = ["cc", "-shared", "-fPIC", "-o", out,
           os.path.join(HERE, "helpers", "fault_shim.c")]
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
    except (OSError, subprocess.TimeoutExpired):
        return None
    return out if r.returncode == 0 else None


def shim_env(shim, fault):
    return {"FAULT": fault, "LD_PRELOAD": shim,
            "DYLD_INSERT_LIBRARIES": shim}


def run(shell, shim, fault, script):
    env = dict(os.environ, HELLISH_NO_BANNER="1",
               HELLISH_NO_UPDATE_CHECK="1", **shim_env(shim, fault))
    return subprocess.run([shell, "-c", script], capture_output=True,
                          text=True, env=env, timeout=30)


def err_text(r):
    """stderr with the program and `line N:` prefix cut off."""
    return re.sub(r"^.*?: (line \d+: )?", "", r.stderr.strip(), count=1)


def case(label, shim, fault, script, out_ok):
    r = run(SHELL, shim, fault, script)
    check(label, err_text(r) == MSG and r.stdout.split() == out_ok
          and "Sanitizer" not in r.stderr and r.returncode == 0,
          repr((r.returncode, r.stdout, r.stderr[-300:])))
    if os.path.exists(ORACLE):
        o = run(ORACLE, shim, fault, script)
        check(label + " (bash agrees)",
              err_text(o) == err_text(r) and o.stdout == r.stdout,
              repr((o.stdout, o.stderr[-200:])))


def test_here(shim):
    probe = "cat <<< \"$v\"; echo st=$?; echo next"
    heredoc = "cat <<EOF\n$v\nEOF\necho st=$?; echo next"
    for fault in ("write", "mkstemp"):
        case("heredoc, %s fails" % fault, shim, fault, BIG + heredoc,
             ["st=1", "next"])
        case("herestring, %s fails" % fault, shim, fault, BIG + probe,
             ["st=1", "next"])


def fork_failure(shim):
    t = Tty(SHELL, env=shim_env(shim, "fork"))
    t.expect(b"P$ ")
    for c in ("HISTFILE=/dev/null", "echo one"):
        t.send(c + "\r")
        t.expect(b"P$ ")
    t.send("fc -e true -1; echo st=$?\r")
    t.expect(b"P$ ")
    out = t.out.decode(errors="replace")
    t.send("exit\r")
    t.close()
    return out


def test_fc_fork(shim):
    out = fork_failure(shim)
    check("fc: fork failure is reported, status 1",
          re.search(r"fork: Resource temporarily unavailable", out)
          is not None and "st=1" in out, repr(out[-300:]))


def main():
    with tempfile.TemporaryDirectory() as base:
        shim = build_shim(base)
        if not shim:
            print("SKIP no C compiler for the fault shim")
            return 0
        probe = run(SHELL, shim, "mkstemp", BIG + "cat <<EOF\n$v\nEOF")
        if "cannot create temp file" not in probe.stderr:
            print("SKIP the platform ignores the injected fault library")
            return 0
        test_here(shim)
        test_fc_fork(shim)
    return CHECKS.finish()


sys.exit(main())
