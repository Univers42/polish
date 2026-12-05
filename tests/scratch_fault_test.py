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
  the same failures with a `2>/dev/null` before or after the here-document
      on the command, or around it: the message is written to the stderr
      the redirects LEFT of the failing one have made (bash applies them
      in order), so it used to leak past `cat 2>/dev/null <<< big`.
  fc -e with fork() failing: "fork: <strerror>", status 1 (interactive:
      history needs a pty).

bash with the same shim is the oracle for the here-document cases.

Whether the injection works is decided by a probe program that is not the
shell: only if THAT cannot see the injected errno (SIP-protected platform,
no C compiler) is the test skipped.  A crash, a sanitizer report or a wrong
message from the shell is a FAIL, never a skip.

Usage: python3 scratch_fault_test.py [/path/to/hellish]
"""
import os
import re
import resource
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

PROBE_C = r"""
#include <errno.h>
#include <fcntl.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>
static char big[70000];
int main(int argc, char **argv)
{
    char t[] = "/tmp/probeXXXXXX";
    int fd;
    pid_t p;

    if (argc < 2)
        return 2;
    if (!strcmp(argv[1], "mkstemp"))
    {
        fd = mkstemp(t);
        if (fd >= 0)
            unlink(t);
        return !(fd < 0 && errno == ENOSPC);
    }
    if (!strcmp(argv[1], "write"))
    {
        fd = open("/dev/null", O_WRONLY);
        return !(write(fd, big, sizeof big) < 0 && errno == ENOSPC);
    }
    p = fork();
    if (p == 0)
        _exit(0);
    return !(p < 0 && errno == EAGAIN);
}
"""


def compile_c(base, name, src, extra):
    path = os.path.join(base, name + ".c")
    with open(path, "w") as f:
        f.write(src)
    out = os.path.join(base, name)
    try:
        r = subprocess.run(["cc"] + extra + ["-o", out, path],
                           capture_output=True, text=True, timeout=60)
    except (OSError, subprocess.TimeoutExpired):
        return None
    return out if r.returncode == 0 else None


def build_shim(base):
    out = os.path.join(base, "fault_shim.so")
    cmd = ["cc", "-shared", "-fPIC", "-o", out,
           os.path.join(HERE, "helpers", "fault_shim.c")]
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
    except (OSError, subprocess.TimeoutExpired):
        return None
    return out if r.returncode == 0 else None


def asan_options():
    """The caller's ASAN_OPTIONS plus verify_asan_link_order=0: the shim is
    preloaded ahead of the ASan runtime, which ASan refuses by default."""
    cur = os.environ.get("ASAN_OPTIONS", "detect_leaks=0")
    if "verify_asan_link_order" in cur:
        return cur
    return cur + ":verify_asan_link_order=0"


def shim_env(shim, fault):
    return {"FAULT": fault, "LD_PRELOAD": shim,
            "DYLD_INSERT_LIBRARIES": shim, "ASAN_OPTIONS": asan_options()}


def injection_works(base, shim):
    """Probe the shim with a program that is not the shell."""
    exe = compile_c(base, "probe", PROBE_C, [])
    if not exe:
        print("no C compiler for the injection probe")
        return False
    for fault in ("mkstemp", "write", "fork"):
        env = dict(os.environ, **shim_env(shim, fault))
        p = subprocess.run([exe, fault], env=env, timeout=30)
        if p.returncode != 0:
            print("injection probe for %s failed (rc %d)"
                  % (fault, p.returncode))
            return False
    return True


def run(shell, shim, fault, script, stack=None):
    """-c for a short script; a script file when it would not fit one argv
    string (Linux caps a single argument at 128 KiB)."""
    env = dict(os.environ, HELLISH_NO_BANNER="1",
               HELLISH_NO_UPDATE_CHECK="1", **shim_env(shim, fault))
    lim = None
    if stack:
        lim = lambda: resource.setrlimit(resource.RLIMIT_STACK,
                                         (stack, stack))
    if len(script) < 100000:
        return subprocess.run([shell, "-c", script], capture_output=True,
                              text=True, env=env, timeout=30,
                              preexec_fn=lim)
    with tempfile.NamedTemporaryFile("w", suffix=".sh") as f:
        f.write(script)
        f.flush()
        return subprocess.run([shell, f.name], capture_output=True,
                              text=True, env=env, timeout=60,
                              preexec_fn=lim)


def err_text(r):
    """stderr with the program and `line N:` prefix cut off."""
    return re.sub(r"^.*?: (line \d+: )?", "", r.stderr.strip(), count=1)


def out_text(r):
    """stdout with the same prefix cut off each line (`2>&1` puts the
    message there)."""
    return re.sub(r"(?m)^[^\n]*?: (line \d+: )?(?=cannot create)", "",
                  r.stdout)


def agrees_with_bash(label, shim, fault, script, r):
    if not os.path.exists(ORACLE):
        return
    o = run(ORACLE, shim, fault, script)
    check(label + " (bash agrees)",
          err_text(o) == err_text(r) and out_text(o) == out_text(r)
          and o.returncode == r.returncode,
          repr((o.stdout, o.stderr[-200:], r.stdout, r.stderr[-200:])))


def sane(r):
    return "Sanitizer" not in r.stderr and r.returncode == 0


def case(label, shim, fault, script, out_ok):
    r = run(SHELL, shim, fault, script)
    check(label, err_text(r) == MSG and r.stdout.split() == out_ok
          and sane(r), repr((r.returncode, r.stdout, r.stderr[-300:])))
    agrees_with_bash(label, shim, fault, script, r)


def test_here(shim):
    probe = "cat <<< \"$v\"; echo st=$?; echo next"
    heredoc = "cat <<EOF\n$v\nEOF\necho st=$?; echo next"
    for fault in ("write", "mkstemp"):
        case("heredoc, %s fails" % fault, shim, fault, BIG + heredoc,
             ["st=1", "next"])
        case("herestring, %s fails" % fault, shim, fault, BIG + probe,
             ["st=1", "next"])


# (script, message expected on stderr, status line).  The message goes to
# the stderr the redirects LEFT of the failing one have made, as bash does.
ORDER = [
    ('cat 2>/dev/null <<< "$v"', False, "st=1"),
    ('cat <<< "$v" 2>/dev/null', True, "st=1"),
    ('{ cat <<< "$v"; } 2>/dev/null', False, "st=1"),
    ('cat 2>&- <<< "$v"', False, "st=1"),  # write: shim needs fd > 2
    ('cat 2>/dev/null <<EOF\n$v\nEOF', False, "st=1"),
    ('cat <<EOF 2>/dev/null\n$v\nEOF', True, "st=1"),
    ('{ cat <<EOF\n$v\nEOF\n} 2>/dev/null', False, "st=1"),
    ('if false; then cat <<EOF\n$v\nEOF\nfi', False, "st=0"),
]


def test_order(shim):
    for fault in ("write", "mkstemp"):
        for script, shown, st in ORDER:
            if fault == "write" and "2>&-" in script:
                continue
            full = BIG + script + "\necho st=$?"
            r = run(SHELL, shim, fault, full)
            label = "%s, message %s: %s" % (
                fault, "shown" if shown else "silent",
                script.replace("\n", " | "))
            check(label, err_text(r) == (MSG if shown else "")
                  and r.stdout.split() == [st] and sane(r),
                  repr((r.returncode, r.stdout, r.stderr[-300:])))
            agrees_with_bash(label, shim, fault, full, r)
    for script in ('cat 2>&1 <<< "$v" >/dev/null',
                   'cat >/dev/null 2>&1 <<< "$v"'):
        full = BIG + script + "\necho st=$?"
        r = run(SHELL, shim, "mkstemp", full)
        check("stderr dup: " + script, sane(r),
              repr((r.stdout, r.stderr[-200:])))
        agrees_with_bash("stderr dup: " + script, shim, "mkstemp", full, r)


# Redirects are resolved before set_up_redirection dup2s the pipe ends, so
# `2>&1` here must map the command's stdout to ITS pipe, not the shell's.
PIPED = [
    'cat 2>&1 <<< "$v" | sed s/^/P:/',
    'cat 2>&1 <<EOF | sed s/^/P:/\n$v\nEOF',
    'echo a | cat 2>&1 <<< "$v" | sed s/^/P:/',
    '{ cat; } 2>&1 <<< "$v" | sed s/^/P:/',
    'f() { cat; }; f 2>&1 <<< "$v" | sed s/^/P:/',
]


def test_piped(shim):
    for fault in ("write", "mkstemp"):
        for script in PIPED:
            full = BIG + script + "\necho st=$?"
            r = run(SHELL, shim, fault, full)
            lines = r.stdout.split("\n")
            label = "%s, 2>&1 lands in the pipe: %s" % (
                fault, script.replace("\n", " | "))
            check(label, r.stderr == "" and lines[0].startswith("P:")
                  and "cannot create" in lines[0] and sane(r),
                  repr((r.returncode, r.stdout, r.stderr[-300:])))
            agrees_with_bash(label, shim, fault, full, r)


def test_long_dup_chain(shim):
    """30000 `2>&2` before the failing here-string under a 1 MiB stack:
    fd_after used to recurse once per link and overflow it (an 8 MiB stack
    needs ~10x the links, a script too long for a CI box)."""
    full = BIG + "cat" + " 2>&2" * 30000 + ' <<< "$v"\necho st=$?'
    r = run(SHELL, shim, "mkstemp", full, stack=1 << 20)
    check("long 2>&2 chain: reported, no crash",
          err_text(r) == MSG and r.stdout.split() == ["st=1"] and sane(r),
          repr((r.returncode, r.stdout, r.stderr[-300:])))
    agrees_with_bash("long 2>&2 chain", shim, "mkstemp", full, r)


def fork_failure(shim):
    env = shim_env(shim, "fork")
    t = Tty(SHELL, env=env)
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
        if not injection_works(base, shim):
            print("SKIP the platform ignores the injected fault library")
            return 0
        test_here(shim)
        test_order(shim)
        test_piped(shim)
        test_long_dup_chain(shim)
        test_fc_fork(shim)
    return CHECKS.finish()


sys.exit(main())
