#!/usr/bin/env python3
"""The debug build asks the compiler for LeakSanitizer; it does not assume it.

Issue #214. The default `make all` is MODE=debug, and its sanitizer flags
were the literal `-fsanitize=address,leak`. Apple clang ships no LSan
runtime for arm64 and refuses the flag at the driver:

    clang: error: unsupported option '-fsanitize=leak' for target
    'arm64-apple-darwin27.2.0'

so on an Apple Silicon Mac nothing built at all -- not `make all`, not
`make test`, not `make pty-test`. The macOS CI rung never saw it because
it only builds OPT=1, which has no sanitizer.

The fix probes: if `$(CC) -fsanitize=address,leak` links, use it, else
fall back to `-fsanitize=address`. This file pins both halves with two
fake compilers, so the answer does not depend on the machine running it:

  * a cc that rejects any `leak` sanitizer  -> flags must drop `leak`
  * a cc that accepts everything            -> flags must keep `leak`

and then checks the real compiler accepts whatever the Makefile chose for
it, which is the property that actually broke.

Caveat: this reads `make flags`, so it proves what the Makefile would pass,
not that a full build succeeds; the build itself is the gate for that.

Usage: python3 sanitizer_flags_test.py [ignored]
"""
import os
import shutil
import stat
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FAILS = []

# When the suite itself is started as `make pty-test CC=...`, make exports
# that override to every child through MAKEFLAGS, and the nested `make flags`
# below would answer for that compiler while this file checks the answer
# against plain `cc`. Drop make's own variables so each call here is a fresh
# top-level make.
CLEAN_ENV = {k: v for k, v in os.environ.items()
             if k not in ("MAKEFLAGS", "MFLAGS", "MAKEOVERRIDES",
                          "MAKELEVEL", "CC")}

REJECT_LEAK = """#!/bin/sh
for a in "$@"; do
	case "$a" in
	-fsanitize=*leak*) echo "unsupported option '$a'" >&2; exit 1 ;;
	esac
done
exec cc "$@"
"""

ACCEPT_ALL = """#!/bin/sh
case " $* " in
*" --version "*) exec cc --version ;;
esac
cat >/dev/null
exit 0
"""


def check(name, cond, detail=""):
    if cond:
        print("ok   %s" % name)
        return
    print("FAIL %s %s" % (name, detail))
    FAILS.append(name)


def fake_cc(directory, name, body):
    path = os.path.join(directory, name)
    with open(path, "w") as handle:
        handle.write(body)
    os.chmod(path, os.stat(path).st_mode | stat.S_IXUSR)
    return path


def make_flags(compiler):
    """CFLAGS and LDFLAGS the debug build would use with this compiler."""
    cmd = ["make", "-s", "flags", "MODE=debug"]
    if compiler:
        cmd.append("CC=" + compiler)
    out = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True,
                         env=CLEAN_ENV)
    flags = {}
    for line in out.stdout.splitlines():
        key, sep, value = line.partition("=")
        if sep:
            flags[key] = value
    return flags


def sanitizers(flag_string):
    return [word for word in flag_string.split()
            if word.startswith("-fsanitize=")]


def real_cc_accepts(flag_string):
    with tempfile.TemporaryDirectory() as tmp:
        run = subprocess.run(
            ["cc"] + sanitizers(flag_string)
            + ["-x", "c", "-", "-o", os.path.join(tmp, "probe")],
            input="int main(void){return 0;}\n",
            capture_output=True, text=True)
    return run.returncode == 0, run.stderr.strip()[:200]


def main():
    if not shutil.which("make") or not shutil.which("cc"):
        print("skip sanitizer_flags_test: needs make and cc")
        sys.exit(0)
    with tempfile.TemporaryDirectory() as tmp:
        without = make_flags(fake_cc(tmp, "cc_no_lsan", REJECT_LEAK))
        withlsan = make_flags(fake_cc(tmp, "cc_all", ACCEPT_ALL))
    for key in ("CFLAGS", "LDFLAGS"):
        check("no LSan: %s keeps AddressSanitizer" % key,
              sanitizers(without.get(key, "")) == ["-fsanitize=address"],
              "got %r" % without.get(key))
        check("LSan available: %s asks for it" % key,
              sanitizers(withlsan.get(key, "")) == ["-fsanitize=address,leak"],
              "got %r" % withlsan.get(key))
    native = make_flags(None)
    check("the debug build is sanitized at all",
          bool(sanitizers(native.get("CFLAGS", ""))),
          "got %r" % native.get("CFLAGS"))
    accepted, why = real_cc_accepts(native.get("CFLAGS", ""))
    check("cc accepts the sanitizer flags chosen for it", accepted, why)
    print("\n%d checks failed" % len(FAILS))
    sys.exit(1 if FAILS else 0)


main()
