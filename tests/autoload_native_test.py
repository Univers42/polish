#!/usr/bin/env python3
"""`autoload` must not replace a native builtin with a file from $FPATH.

Issue #372. macOS ships zsh together with its function library and every
zsh session exports FPATH pointing at it:

    FPATH=...:/usr/share/zsh/5.9/functions

`autoload -Uz add-zsh-hook` -- the first line of most oh-my-zsh style
configs -- therefore found /usr/share/zsh/5.9/functions/add-zsh-hook and
sourced it. That file is real zsh, which this shell does not parse:

    add-zsh-hook: line 26: integer: command not found
    add-zsh-hook: line 90: set: invalid option

and the half-defined function then shadowed the working builtin. Six pty
files failed on the first macOS run for this one reason, and none on
Linux, because no CI runner has a system zsh function directory.

So this test brings its own: a directory holding poisoned files named like
three native builtins, plus one ordinary autoloadable function. The
builtins must stay builtins and stay quiet; the ordinary function must
still load, or the fix would have been "autoload does nothing".

Usage: python3 autoload_native_test.py /path/to/hellish
"""
import os
import subprocess
import sys
import tempfile

FAILS = []
NATIVE = ("add-zsh-hook", "is-at-least", "vcs_info")
POISON = "echo POISON-$0\ninteger broken=1\nset -o no_such_zsh_option\n"


def check(name, cond, detail=""):
    if cond:
        print("ok   %s" % name)
        return
    print("FAIL %s %s" % (name, detail))
    FAILS.append(name)


def run(shell, fpath, script):
    env = dict(os.environ, FPATH=fpath, HELLISH_BANNER="0",
               HELLISH_NO_UPDATE_CHECK="1")
    env.pop("fpath", None)
    out = subprocess.run([shell, "-c", script], env=env, timeout=30,
                         capture_output=True, text=True)
    return out.returncode, out.stdout, out.stderr


def main():
    if len(sys.argv) < 2:
        print("usage: autoload_native_test.py /path/to/shell")
        sys.exit(2)
    shell = os.path.abspath(sys.argv[1])
    with tempfile.TemporaryDirectory() as fdir:
        for name in NATIVE:
            with open(os.path.join(fdir, name), "w") as handle:
                handle.write(POISON)
        with open(os.path.join(fdir, "plainfn"), "w") as handle:
            handle.write("plainfn() { echo plain-loaded; }\n")
        names = " ".join(NATIVE)
        rc, out, err = run(shell, fdir,
                           "emulate zsh; autoload -Uz %s; echo rc=$?; "
                           "type %s" % (names, names))
        check("autoload of native names succeeds", "rc=0" in out, repr(out))
        check("no file from FPATH was sourced for them",
              "POISON" not in out + err, repr(out + err))
        check("nothing is printed on stderr", err == "", repr(err))
        for name in NATIVE:
            check("%s is still a builtin" % name,
                  "%s is a shell builtin" % name in out, repr(out))
        rc, out, err = run(shell, fdir,
                           "emulate zsh; autoload -Uz is-at-least; "
                           "is-at-least 5.0 5.9 && echo works")
        check("the builtin still works after autoload", "works" in out,
              repr(out + err))
        rc, out, err = run(shell, fdir,
                           "emulate zsh; autoload -Uz plainfn; plainfn")
        check("an ordinary function is still loaded from FPATH",
              out.strip() == "plain-loaded", repr(out + err))
    print("\n%d checks failed" % len(FAILS))
    sys.exit(1 if FAILS else 0)


main()
