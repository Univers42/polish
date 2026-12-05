#!/usr/bin/env python3
"""update_is_loopback accepts only the loopback host itself, on any OS.

curl reads `localhost:8080@evil.example` as userinfo `localhost:8080` and
connects to evil.example, so a prefix check that lets `:` through lets a
hostile HELLISH_UPDATE_DL turn the https-only updater into plain http to an
attacker.  tests/update_test.py checks this end to end but only on Linux
(the updater has no release binary elsewhere); this compiles the real
src/platform/posix/update_loopback.c into a table harness so macOS runs it
too.  libft's helpers are stubbed in the harness, so no libft build is needed.

Usage: python3 tests/update_loopback_test.py   (no shell argument used)
"""
import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(HERE, "helpers"))
from testkit import Checks  # noqa: E402

CHECKS = Checks()
GOOD = ["http://localhost", "http://localhost/", "http://localhost:8080",
        "http://localhost:8080/x", "http://localhost:8080/download",
        "http://127.0.0.1", "http://127.0.0.1/", "http://127.0.0.1:8080",
        "http://127.0.0.1:1/x/y"]
BAD = ["http://localhost:8080@evil.example/",
       "http://127.0.0.1:@evil.example/",
       "http://localhost:x@evil/",
       "http://localhost:@evil",
       "http://localhost:80#@evil",
       "http://localhost:80?@evil",
       "http://localhost@evil.example",
       "http://localhost:80@evil",
       "http://localhost:80\\@evil",
       "http://localhost:",
       "http://localhost:/x",
       "http://localhost.evil.example",
       "http://127.0.0.1.evil",
       "http://127.0.0.1x",
       "https://localhost", "ftp://localhost", "", "localhost"]


def build(out):
    inc = ["incs", "incs/platform/posix", "vendor/libft/include",
           "vendor/libft", "vendor/libft/include/internals", "incs/public",
           "vendor/libft/srcs/memory/memalloc/slab"]
    cmd = ["cc", "-Wall", "-Wextra", "-Werror", "-o", out]
    cmd += ["-I" + os.path.join(ROOT, d) for d in inc]
    cmd += [os.path.join(HERE, "helpers", "loopback_table.c"),
            os.path.join(ROOT, "src", "platform", "posix",
                         "update_loopback.c")]
    return subprocess.run(cmd, capture_output=True, text=True, timeout=120)


def main():
    with tempfile.TemporaryDirectory() as base:
        exe = os.path.join(base, "loopback_table")
        r = build(exe)
        if r.returncode != 0:
            print(r.stderr)
            CHECKS.check("harness compiles", False, r.stderr[-300:])
            return CHECKS.finish()
        for want, urls in (("1", GOOD), ("0", BAD)):
            for url in urls:
                p = subprocess.run([exe, want + " " + url],
                                   capture_output=True, text=True)
                CHECKS.check("%s %r" % ("accepts" if want == "1"
                                        else "rejects", url),
                             p.returncode == 0, p.stdout.strip())
    return CHECKS.finish()


sys.exit(main())
