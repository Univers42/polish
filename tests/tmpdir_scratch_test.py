#!/usr/bin/env python3
"""Scratch files follow $TMPDIR (Sonar c:S5443), and still work.

fc, large herestrings, $(..) captures and =(..) files hard-coded /tmp, so
a TMPDIR pointing at a private directory was ignored and the file landed in
the world-writable one. Each case proves the file is created under TMPDIR
and the feature still behaves:

  herestring (>= 60000 bytes, the file-backed path): works with a private
      TMPDIR and leaves nothing behind; with an unusable TMPDIR it cannot
      create its file, which is only possible if TMPDIR was consulted.
  $(..) capture: output round-trips and the private dir stays empty.
  fc -e: the editor receives a path inside TMPDIR (a pty is needed, history
      is interactive-only).

Usage: python3 tmpdir_scratch_test.py [/path/to/hellish]
"""
import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "helpers"))
from ptyexpect import Tty  # noqa: E402

ROOT = os.path.dirname(HERE)
SHELL = os.path.abspath(sys.argv[1] if len(sys.argv) > 1
                        else os.path.join(ROOT, "build", "bin", "hellish"))
FAILS = []


def check(name, ok, detail=""):
    print(("ok   " if ok else "FAIL ") + name + ("" if ok else "  " + detail))
    if not ok:
        FAILS.append(name)


def run(script, tmpdir):
    env = dict(os.environ, TMPDIR=tmpdir, HELLISH_NO_BANNER="1",
               HELLISH_NO_UPDATE_CHECK="1", HELLISH_NO_ANIM="1")
    return subprocess.run([SHELL, "-c", script], capture_output=True,
                          text=True, env=env, timeout=30)


def test_herestring(priv):
    script = "v=%s; cat <<< \"$v\" | wc -c" % ("x" * 70000)
    r = run(script, priv)
    check("herestring big, private TMPDIR", r.stdout.strip() == "70001",
          repr(r.stdout))
    check("herestring leaves TMPDIR empty", os.listdir(priv) == [],
          repr(os.listdir(priv)))
    r = run(script, priv + "/missing")
    check("herestring honours an unusable TMPDIR",
          r.stdout.strip() == "0", repr(r.stdout))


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
    """A TMPDIR longer than PATH_MAX is refused (ENAMETOOLONG), never read
    past the buffer: ft_strlcpy returns strlen(TMPDIR), which used to index
    buf[len - 1] beyond it. Under the ASan build that was a crash."""
    # Exactly PATH_MAX + 1 bytes: the stray read is then buf[PATH_MAX], the
    # first byte of ASan's redzone. Far longer lands past it, unseen.
    long_dir = "/" + "d" * os.pathconf("/", "PC_PATH_MAX")
    for label, script in (("herestring", "cat <<< %s >/dev/null; echo rc=$?"
                           % ("x" * 70000)),
                          ("cmdsub", "v=$(printf %03000d 0); echo ${#v}")):
        r = run(script, long_dir)
        check("%s survives a TMPDIR longer than PATH_MAX" % label,
              r.returncode >= 0 and "AddressSanitizer" not in r.stderr
              and r.stdout.strip() != "", repr((r.returncode, r.stdout,
                                                r.stderr[-300:])))


def main():
    with tempfile.TemporaryDirectory() as base:
        priv = os.path.join(base, "private")
        os.mkdir(priv, 0o700)
        test_herestring(priv)
        test_cmdsub(priv)
        test_fc(base, priv)
    test_long_tmpdir()
    print("FAILED: " + ", ".join(FAILS) if FAILS else "all ok")
    return 1 if FAILS else 0


sys.exit(main())
