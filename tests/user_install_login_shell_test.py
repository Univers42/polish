#!/usr/bin/env python3
"""user-install.sh must find the login shell from the account, not $SHELL.

On macOS there is no getent, and user-install.sh fell back to $SHELL. The
rc hook it installs sets SHELL to polish, so from inside a hooked session
`make user-uninstall` concluded the login shell was polish and refused:

    user-install.sh: don't know which rc file 'polish' reads.

The account's real shell (here from dscl) is zsh, whose rc holds the hook.
This test runs --uninstall in a temp HOME with SHELL naming polish and
checks the script picks the rc of the account's shell instead.

Caveat: it reads the shell of the account running the test. When that
shell is one user-install.sh has no rc for (polish itself, fish), the
check cannot apply and is reported as SKIP.

Usage: python3 user_install_login_shell_test.py /path/to/hellish
"""
import os
import shutil
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RC_OF = {"bash": ".bashrc", "zsh": ".zshrc", "sh": ".profile",
         "dash": ".profile", "ash": ".profile"}


def account_shell():
    """The login shell the account database records, or ''."""
    user = subprocess.run(["id", "-un"], capture_output=True,
                          text=True).stdout.strip()
    for cmd in (["getent", "passwd", user],
                ["dscl", ".", "-read", "/Users/" + user, "UserShell"]):
        if shutil.which(cmd[0]) is None:
            continue
        out = subprocess.run(cmd, capture_output=True, text=True).stdout
        if out.strip():
            return out.strip().split(":")[-1].split()[-1]
    return ""


def main():
    if len(sys.argv) < 2:
        print("usage: user_install_login_shell_test.py /path/to/shell")
        sys.exit(2)
    shell = os.path.abspath(sys.argv[1])
    login = os.path.basename(account_shell())
    if login not in RC_OF:
        print("SKIP: account shell %r has no rc user-install.sh knows"
              % login)
        sys.exit(0)
    with tempfile.TemporaryDirectory() as home:
        env = dict(os.environ, HOME=home, SHELL=shell,
                   PREFIX=os.path.join(home, ".local"))
        env.pop("ZDOTDIR", None)
        env.pop("RC_TARGET", None)
        out = subprocess.run(["sh", os.path.join(ROOT, "user-install.sh"),
                              "--uninstall"], env=env, timeout=60,
                             capture_output=True, text=True)
        text = out.stdout + out.stderr
    fails = 0
    for name, ok in (
            ("SHELL naming polish does not stop the uninstall",
             "don't know which rc file" not in text),
            ("the account shell's rc (%s) is the one looked at"
             % RC_OF[login], RC_OF[login] in text),
            ("the uninstall succeeds", out.returncode == 0)):
        print(("ok   " if ok else "FAIL ") + name)
        fails += not ok
    if fails:
        print(text)
    print("\n%d checks failed" % fails)
    sys.exit(1 if fails else 0)


main()
