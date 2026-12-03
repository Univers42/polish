#!/usr/bin/env python3
"""A malformed environment must not stop the shell from starting.

Issue #380. execve() passes envp[] through untouched: nothing makes every
entry look like NAME=value. The shell assumed it and asserted on the first
entry without an '=':

    $ ./launcher polish -c 'echo started'      # envp = {"NOEQUALS", ...}
    Segmentation fault                           (exit 139; 134 under ASan)

Any launcher, wrapper or terminal that hands over one stray string could
therefore keep a user out of their login shell. bash starts, imports the
well-formed entries and drops the others; so must this.

No shell or Python API can create such an environment (every one of them
builds NAME=value pairs), so the test compiles a ten-line C launcher that
calls execve() with a hand-written envp. Without a C compiler it reports
SKIP rather than passing.

Usage: python3 env_malformed_test.py /path/to/hellish
"""
import os
import shutil
import subprocess
import sys
import tempfile

FAILS = []
LAUNCHER = r"""
#include <unistd.h>

int	main(int argc, char **argv)
{
	char	*envp[] = {"PATH=/usr/bin:/bin", "NOEQUALS", "=emptyname",
		"GOOD=1", "TRAILING=", NULL};

	(void)argc;
	execve(argv[1], argv + 1, envp);
	return (126);
}
"""
SCRIPT = ('echo started; echo "[$GOOD][$NOEQUALS][${TRAILING-unset}]"; '
          'env | grep -c -e NOEQUALS -e emptyname')


def check(name, cond, detail=""):
    if cond:
        print("ok   %s" % name)
        return
    print("FAIL %s %s" % (name, detail))
    FAILS.append(name)


def main():
    if len(sys.argv) < 2:
        print("usage: env_malformed_test.py /path/to/shell")
        sys.exit(2)
    shell = os.path.abspath(sys.argv[1])
    compiler = shutil.which("cc")
    if not compiler:
        print("SKIP: env_malformed_test needs a C compiler (cc) to build "
              "an environment no shell can create")
        sys.exit(0)
    with tempfile.TemporaryDirectory() as tmp:
        source = os.path.join(tmp, "launch.c")
        launcher = os.path.join(tmp, "launch")
        with open(source, "w") as handle:
            handle.write(LAUNCHER)
        built = subprocess.run([compiler, source, "-o", launcher],
                               capture_output=True, text=True)
        check("the launcher builds", built.returncode == 0, built.stderr[:200])
        if built.returncode != 0:
            sys.exit(1)
        run = subprocess.run([launcher, shell, "-c", SCRIPT], timeout=30,
                             capture_output=True, text=True)
    lines = run.stdout.split("\n")
    check("the shell starts and runs the command", lines[0] == "started",
          "rc=%d out=%r err=%r" % (run.returncode, run.stdout[:80],
                                   run.stderr[-200:]))
    check("it was not killed by a signal", run.returncode in (0, 1),
          "rc=%d" % run.returncode)
    check("well-formed entries are imported, an empty value included",
          len(lines) > 1 and lines[1] == "[1][][]", repr(lines[1:2]))
    check("malformed entries are not handed on to children",
          len(lines) > 2 and lines[2] == "0", repr(lines[2:3]))
    print("\n%d checks failed" % len(FAILS))
    sys.exit(1 if FAILS else 0)


main()
