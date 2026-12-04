#!/usr/bin/env python3
"""Regression test: `--version` names the platform it actually runs on.

The label came from a hard-coded "polish-linux-x86_64" constant, so a macOS
arm64 build printed "polish, version X (polish-linux-x86_64)".  It now comes
from the updater's runtime asset logic: the asset name where a binary is
published (Linux x86_64/aarch64, unchanged; macOS arm64/x86_64 from 3.5.0),
else "polish-<os>-<arch>, no published binary" built from uname.

Usage: python3 version_platform_test.py /path/to/hellish
"""
import os
import re
import subprocess
import sys

SHELL = sys.argv[1]


def expected():
    os_name, arch = os.uname().sysname.lower(), os.uname().machine
    if os_name == "linux" and arch in ("x86_64", "aarch64"):
        return "polish-linux-" + arch
    if os_name == "darwin" and arch in ("arm64", "x86_64"):
        return "polish-darwin-" + arch
    return "polish-%s-%s, no published binary" % (os_name, arch)


def main():
    env = dict(os.environ, ASAN_OPTIONS="symbolize=0")
    out = subprocess.run([SHELL, "--version"], capture_output=True,
                         text=True, timeout=30, env=env).stdout
    first = out.splitlines()[0]
    m = re.fullmatch(r"polish, version \S+ \((.*)\)", first)
    got = m.group(1) if m else None
    ok = got == expected()
    print("%s --version label: %r (want %r)"
          % ("ok  " if ok else "FAIL", got, expected()))
    sys.exit(0 if ok else 1)


main()
