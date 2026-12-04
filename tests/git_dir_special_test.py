#!/usr/bin/env python3
"""A `.git` that is not an ordinary readable directory must not hurt the
prompt (git_dir_for in src/infrastructure/prompt_metadata.c).

  .git is a FIFO: a blocking open() waits for a writer forever, freezing
      the prompt of whoever cd's into the directory. The open is
      O_NONBLOCK | O_NOCTTY, so the prompt returns at once.
  .git is a mode-0311 directory (searchable, not readable): open(O_RDONLY)
      fails with EACCES, yet it IS a repository; the shell must keep
      treating it as one and keep answering.

Run in the rich prompt (PS1=\\B), the theme that asks for the branch.

Usage: python3 git_dir_special_test.py [/path/to/hellish]
"""
import os
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "helpers"))
from ptyexpect import Tty  # noqa: E402
from testkit import Checks, shell_path  # noqa: E402

SHELL = shell_path()
CHECKS = Checks()
check = CHECKS.check


def answers(t, label):
    """The shell still executes a command after the prompt for it."""
    t.send("echo ALIVE_$((20+22))\r")
    return t.expect(b"ALIVE_42\r\n", timeout=8.0)


def case(base, name, make_git, branch):
    d = os.path.join(base, name)
    os.makedirs(d)
    make_git(os.path.join(d, ".git"))
    t = Tty(SHELL, rc="PS1='\\B'\n")
    t.expect(b"$", timeout=8.0)
    t.send("cd %s\r" % d)
    ok = answers(t, name)
    check("%s: prompt does not hang after cd" % name, ok,
          repr(t.out[-200:]))
    if branch:
        check("%s: branch is still shown" % name, branch in t.out,
              repr(t.out[-200:]))
    t.close()


def fifo_git(path):
    os.mkfifo(path)


def mode0311_git(path):
    os.makedirs(path)
    with open(os.path.join(path, "HEAD"), "w") as f:
        f.write("ref: refs/heads/trunk\n")
    os.chmod(path, 0o311)


def main():
    if os.geteuid() == 0:
        print("skip (root ignores directory modes)")
        return 0
    with tempfile.TemporaryDirectory() as base:
        case(base, "fifo_git", fifo_git, None)
        case(base, "mode0311_git", mode0311_git, b"trunk")
        os.chmod(os.path.join(base, "mode0311_git", ".git"), 0o755)
    return CHECKS.finish()


sys.exit(main())
