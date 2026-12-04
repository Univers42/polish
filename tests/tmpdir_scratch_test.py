#!/usr/bin/env python3
"""Scratch files follow $TMPDIR (Sonar c:S5443), and still work.

fc, large herestrings, $(..) captures and =(..) files hard-coded /tmp, so
a TMPDIR pointing at a private directory was ignored and the file landed in
the world-writable one. Each case proves the file is created under TMPDIR
and the feature still behaves:

  herestring (>= 60000 bytes, the file-backed path): works with a private
      TMPDIR and leaves nothing behind. An unusable TMPDIR (missing,
      relative, a file, longer than PATH_MAX) falls back to /tmp: same
      output and rc 0 as bash. (bash itself would USE a relative writable
      TMPDIR; we reject it on purpose, a relative scratch dir changes
      meaning with cd. Only the file location differs, not the output.) TMPDIR assigned inside
      the script, exported or not, is honoured (bash reads the variable).
  $(..) capture: output round-trips and the private dir stays empty.
  fc -e: the editor receives a path inside TMPDIR (a pty is needed, history
      is interactive-only).

Usage: python3 tmpdir_scratch_test.py [/path/to/hellish]
"""
import os
import shlex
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
BIG = "x" * 70000
# Prints where fd 0 lives: /proc on Linux, F_GETPATH (50) on macOS.
FDPATH = ("import os,fcntl\n"
          "try: p=os.readlink('/proc/self/fd/0')\n"
          "except OSError: p=fcntl.fcntl(0,50,b'\\0'*1024)"
          ".split(b'\\0')[0].decode()\n"
          "print(p)")


def run(script, tmpdir, shell=None):
    env = dict(os.environ, TMPDIR=tmpdir, HELLISH_NO_BANNER="1",
               HELLISH_NO_UPDATE_CHECK="1", HELLISH_NO_ANIM="1")
    return subprocess.run([shell or SHELL, "-c", script],
                          capture_output=True, text=True, env=env,
                          timeout=30)


def norm(out):
    """wc -c pads its count on BSD/macOS; compare the words only."""
    return " ".join(out.split())


def oracle_same(label, script, tmpdir, want):
    """hellish prints `want`, and so does the pinned bash when present."""
    r = run(script, tmpdir)
    check(label, norm(r.stdout) == want and r.returncode == 0,
          repr((r.returncode, r.stdout, r.stderr[-200:])))
    if os.path.exists(ORACLE):
        o = run(script, tmpdir, ORACLE)
        check(label + " (bash agrees)", norm(o.stdout) == want, repr(o.stdout))


def test_herestring(priv):
    script = "v=%s; cat <<< \"$v\" | wc -c" % BIG
    r = run(script, priv)
    check("herestring big, private TMPDIR", r.stdout.strip() == "70001",
          repr(r.stdout))
    check("herestring leaves TMPDIR empty", os.listdir(priv) == [],
          repr(os.listdir(priv)))


def test_unusable_tmpdir(priv):
    """We ignore a TMPDIR that is not an absolute, writable directory and
    use /tmp (bash does the same except for a relative writable one, which
    it uses; the output is identical): the herestring still works."""
    script = "v=%s; cat <<< \"$v\" | wc -c; echo rc=$?" % BIG
    plain = os.path.join(os.path.dirname(priv), "plainfile")
    open(plain, "w").close()
    for label, bad in (("nonexistent", "/nonexistent/dir"),
                       ("relative", "relative_dir"),
                       ("a file", plain),
                       ("longer than PATH_MAX",
                        "/" + "d" * (os.pathconf("/", "PC_PATH_MAX") + 1))):
        oracle_same("herestring, TMPDIR %s, falls back" % label, script,
                    bad, "70001 rc=0")
    hd = "v=%s\ncat <<EOF | wc -c\n$v\nEOF\n" % BIG
    r = run(hd, "/nonexistent/dir")
    check("heredoc, unusable TMPDIR, falls back",
          r.stdout.strip() == "70001" and r.returncode == 0,
          repr((r.returncode, r.stdout, r.stderr[-200:])))


def test_assigned_tmpdir(priv):
    """bash reads the shell VARIABLE: `TMPDIR=x` counts exported or not,
    and the scratch file really lands there (fd 0's path says so)."""
    real = os.path.realpath(priv) + "/"
    probe = "%s -c %s" % (sys.executable, shlex.quote(FDPATH))
    for label, assign in (("exported", "export TMPDIR=%s"),
                          ("plain", "TMPDIR=%s")):
        script = "v=%s; %s; %s <<< \"$v\"" % (
            BIG, assign % shlex.quote(priv), probe)
        for name, shell in (("hellish", SHELL), ("bash", ORACLE)):
            if not os.path.exists(shell):
                continue
            r = run(script, "/nonexistent", shell)
            check("%s: %s TMPDIR=priv is used" % (name, label),
                  r.stdout.strip().startswith(real)
                  or r.stdout.strip().startswith(priv + "/"),
                  repr((r.stdout, r.stderr[-200:])))
    check("assigned TMPDIR leaves the dir empty", os.listdir(priv) == [],
          repr(os.listdir(priv)))


def test_cmdsub(priv):
    r = run("v=$(printf 'a%.0s' $(seq 1 3000)); echo ${#v}", priv)
    check("cmdsub capture, private TMPDIR", r.stdout.strip() == "3000",
          repr(r.stdout))
    check("cmdsub leaves TMPDIR empty", os.listdir(priv) == [],
          repr(os.listdir(priv)))


def test_fc(base, priv):
    seen_f = os.path.join(base, "seen")
    edit = os.path.join(base, "editor.sh")
    with open(edit, "w") as f:
        f.write("#!/bin/sh\necho \"$1\" > '%s'\n" % seen_f)
    os.chmod(edit, 0o755)
    t = Tty(SHELL, env={"TMPDIR": priv})
    t.expect(b"P$ ")
    for c in ("HISTFILE=/dev/null", "echo one"):
        t.send(c + "\r")
        t.expect(b"P$ ")
    t.send("fc -e %s -1; echo DONE\r" % edit)
    t.expect(b"\nDONE\r\n")
    seen = ""
    if os.path.exists(seen_f):
        seen = open(seen_f).read().strip()
    check("fc editor path is under TMPDIR",
          seen.startswith(priv + "/")
          or seen.startswith(os.path.realpath(priv) + "/"), repr(seen))
    check("fc temp file is gone after the edit", not os.path.exists(seen)
          and os.listdir(priv) == [], repr(os.listdir(priv)))


def test_long_tmpdir():
    """A TMPDIR of exactly PATH_MAX + 1 bytes used to be indexed at
    buf[PATH_MAX] (ASan redzone) before the length check; it is now
    rejected and the shell falls back to /tmp, so the
    herestring prints its full 70001 bytes with no sanitizer report."""
    long_dir = "/" + "d" * os.pathconf("/", "PC_PATH_MAX")
    for label, script, want in (
            ("herestring", "cat <<< %s | wc -c" % BIG, "70001"),
            ("cmdsub", "v=$(printf %03000d 0); echo ${#v}", "3000")):
        r = run(script, long_dir)
        check("%s falls back from a TMPDIR longer than PATH_MAX" % label,
              r.stdout.strip() == want and "AddressSanitizer" not in r.stderr,
              repr((r.returncode, r.stdout, r.stderr[-300:])))


def main():
    with tempfile.TemporaryDirectory() as base:
        priv = os.path.join(base, "private")
        os.mkdir(priv, 0o700)
        test_herestring(priv)
        test_unusable_tmpdir(priv)
        test_assigned_tmpdir(priv)
        test_cmdsub(priv)
        test_fc(base, priv)
    test_long_tmpdir()
    return CHECKS.finish()


sys.exit(main())
