#!/usr/bin/env python3
"""--debug=parser writes out.dot in the cwd: created, but never group/other
writable whatever the umask (S2612: it used to ask for 0666).

Usage: python3 tests/debug_ast_perm_test.py path/to/hellish
"""
import os
import stat
import subprocess
import sys
import tempfile

SHELL = os.path.abspath(sys.argv[1])
d = tempfile.mkdtemp()
os.umask(0)
env = {"PATH": os.environ["PATH"], "HELLISH_BANNER": "0",
       "HELLISH_NO_UPDATE_CHECK": "1", "ASAN_OPTIONS": "detect_leaks=0"}
subprocess.run([SHELL, "--debug=parser"], cwd=d, input=b"echo hi | cat\n",
               env=env, capture_output=True, timeout=30)
p = os.path.join(d, "out.dot")
if not os.path.exists(p):
    sys.exit("FAIL out.dot was not created")
mode = stat.S_IMODE(os.stat(p).st_mode)
if mode & 0o022:
    sys.exit("FAIL out.dot is group/other writable: %o" % mode)
print("ok   out.dot created with mode %o under umask 0" % mode)
