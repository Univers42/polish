"""The preamble every standalone tests/*.py repeats: the shell under test
(argv[1], else the repo build) and an ok/FAIL tally that sets the exit code.
New tests import it instead of pasting the same lines again."""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(
    os.path.abspath(__file__))))


def shell_path():
    """argv[1] when given, else build/bin/hellish, as an absolute path."""
    if len(sys.argv) > 1:
        return os.path.abspath(sys.argv[1])
    return os.path.join(ROOT, "build", "bin", "hellish")


class Checks:
    """Print one ok/FAIL line per check; finish() returns the exit code."""

    def __init__(self):
        self.fails = []

    def check(self, name, ok, detail=""):
        print(("ok   " if ok else "FAIL ") + name
              + ("" if ok else "  " + detail))
        if not ok:
            self.fails.append(name)

    def finish(self):
        print("FAILED: " + ", ".join(self.fails) if self.fails else "all ok")
        return 1 if self.fails else 0
