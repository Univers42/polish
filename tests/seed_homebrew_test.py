#!/usr/bin/env python3
"""Regression test: a login polish keeps the Homebrew environment on macOS.

THE BUG. Homebrew's installer tells people to put
`eval "$(/opt/homebrew/bin/brew shellenv)"` in ~/.zprofile. A login polish
reads /etc/profile, ~/.profile and its own rc, never ~/.zprofile, so
`make my_shell` silently lost HOMEBREW_PREFIX/CELLAR/REPOSITORY, MANPATH and
INFOPATH, and on a machine without an /etc/paths.d entry brew's bin too.

THE FIX. tools/seed_hellishrc.sh asks brew ONCE at install time and writes
the answer as a static, marker-delimited block in the rc (never an eval,
which would spawn brew on every interactive start). Darwin only, and only
when a brew exists.

Hermetic: a temporary HOME and a FAKE brew whose `shellenv` prints known
values. POLISH_BREW / POLISH_UNAME are the script's test-only overrides, so
neither the real brew nor the real ~/.polishrc is read or written.

Usage: python3 seed_homebrew_test.py /path/to/polish
"""
import os
import shutil
import stat
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SEEDER = os.path.join(ROOT, "tools", "seed_hellishrc.sh")
REGISTER = os.path.join(ROOT, "tools", "register_shell.sh")
EXAMPLE = os.path.join(ROOT, "hellishrc.example")
SHELL = os.path.abspath(sys.argv[1] if len(sys.argv) > 1
                        else os.path.join(ROOT, "build", "bin", "polish"))
BEGIN = "# >>> polish homebrew >>>"
END = "# <<< polish homebrew <<<"
LEGACY_BEGIN = "# >>> hellish homebrew >>>"
FAILS = []

FAKE_BREW = """#!/bin/sh
[ "$1" = shellenv ] || exit 2
[ "$2" = sh ] || exit 2
%s
"""

SHELLENV = """cat <<'OUT'
export HOMEBREW_PREFIX="{p}";
export HOMEBREW_CELLAR="{p}/Cellar";
export HOMEBREW_REPOSITORY="{p}";
export PATH="{p}/bin:{p}/sbin${{PATH+:$PATH}}";
[ -z "${{MANPATH-}}" ] || {{ export MANPATH="${{MANPATH%"${{MANPATH##*[!:]}}"}}"; export MANPATH=":${{MANPATH#"${{MANPATH%%[!:]*}}"}}"; }};
export INFOPATH="{p}/share/info:${{INFOPATH:-}}";
OUT"""


def check(name, ok, detail=""):
    print(("ok   " if ok else "FAIL ") + name + ("  " + detail if not ok
                                                 else ""))
    if not ok:
        FAILS.append(name)


def fake_brew(tmp, body=None, name="brew"):
    prefix = os.path.join(tmp, "hb")
    path = os.path.join(tmp, name)
    with open(path, "w") as f:
        f.write(FAKE_BREW % (body or SHELLENV.format(p=prefix)))
    os.chmod(path, os.stat(path).st_mode | stat.S_IXUSR)
    return path, prefix


def seed(home, brew, uname="Darwin", *args):
    env = {"PATH": os.environ["PATH"], "HOME": home}
    if brew:
        env["POLISH_BREW"] = brew
    if uname:
        env["POLISH_UNAME"] = uname
    return subprocess.run(
        ["sh", SEEDER, "--home", home, "--example", EXAMPLE, "--bin", SHELL]
        + list(args), env=env, capture_output=True, text=True, timeout=120)


def read(path):
    with open(path) as f:
        return f.read()


def count(text, marker):
    return sum(1 for ln in text.splitlines() if ln == marker)


def in_shell(home, script, extra=None):
    env = {"PATH": "/usr/bin:/bin", "HOME": home, "TERM": "dumb",
           "HELLISH_NO_BANNER": "1", "POLISH_NO_BANNER": "1",
           "HELLISH_NO_UPDATE_CHECK": "1", "POLISH_NO_UPDATE_CHECK": "1",
           "ASAN_OPTIONS": "detect_leaks=0"}
    env.update(extra or {})
    return subprocess.run([SHELL, "-c", script], env=env,
                          capture_output=True, text=True, timeout=60)


def main():
    tmp = tempfile.mkdtemp(prefix="polish-hb-")
    try:
        brew, prefix = fake_brew(tmp)
        home = os.path.join(tmp, "home")
        os.mkdir(home)
        rc = os.path.join(home, ".polishrc")

        r = seed(home, brew)
        check("seeder succeeds", r.returncode == 0, r.stderr[-300:])
        text = read(rc)
        check("block written once on Darwin", count(text, BEGIN) == 1
              and count(text, END) == 1)
        check("HOMEBREW_PREFIX from brew's own output",
              'export HOMEBREW_PREFIX="%s"' % prefix in text)
        check("HOMEBREW_CELLAR from brew's own output",
              'export HOMEBREW_CELLAR="%s/Cellar"' % prefix in text)
        check("HOMEBREW_REPOSITORY from brew's own output",
              'export HOMEBREW_REPOSITORY="%s"' % prefix in text)
        code = [ln for ln in text.split(BEGIN)[1].split(END)[0].splitlines()
                if not ln.startswith("#")]
        check("no eval and no brew spawn in the rc",
              not any("eval" in ln or "$(" in ln or "brew" in ln
                      for ln in code), repr(code))
        check("block carries the Caveat line",
              "# Caveat:" in text.split(BEGIN)[1])

        r = seed(home, brew)
        again = read(rc)
        check("re-run does not duplicate the block",
              count(again, BEGIN) == 1 and again == text)

        # Sourced twice in the real shell: PATH and INFOPATH must not stack.
        script = '. "$HOME/.polishrc"; . "$HOME/.polishrc"; ' \
                 'echo "P=$PATH"; echo "I=$INFOPATH"; echo "H=$HOMEBREW_PREFIX"'
        r = in_shell(home, script, {"MANPATH": "/usr/share/man:"})
        out = dict(ln.split("=", 1) for ln in r.stdout.splitlines()
                   if ln[:2] in ("P=", "I=", "H="))
        check("rc sources cleanly in the built shell", r.returncode == 0,
              r.stderr[-300:])
        check("HOMEBREW_PREFIX exported", out.get("H") == prefix, repr(out))
        check("brew bin on PATH exactly once",
              out.get("P", "").split(":").count(prefix + "/bin") == 1,
              out.get("P", ""))
        check("brew sbin on PATH exactly once",
              out.get("P", "").split(":").count(prefix + "/sbin") == 1)
        check("INFOPATH carries brew's dir exactly once",
              out.get("I", "").split(":").count(prefix + "/share/info") == 1,
              out.get("I", ""))
        r = in_shell(home, '. "$HOME/.polishrc"; echo "M=$MANPATH"',
                     {"MANPATH": "/usr/share/man"})
        check("MANPATH keeps the system directories",
              r.stdout.strip() == "M=:/usr/share/man", r.stdout)

        # Coexists with, and is stripped alongside, the PATH block.
        seed(home, brew, "Darwin", "--path-dir", os.path.join(tmp, "bin"))
        both = read(rc)
        check("PATH and Homebrew blocks coexist",
              count(both, "# >>> polish path >>>") == 1
              and count(both, BEGIN) == 1)
        with open(rc, "a") as f:
            f.write("export MINE=1\n")
        # user-uninstall: only its own PATH block goes; a my_shell login
        # shell installed beside it keeps the Homebrew environment.
        r = seed(home, brew, "Darwin", "--strip-path")
        kept = read(rc)
        check("--strip-path removes the PATH block",
              "# >>> polish path >>>" not in kept)
        check("--strip-path keeps the Homebrew block",
              count(kept, BEGIN) == 1 and "HOMEBREW_PREFIX" in kept,
              kept[-200:])
        # my-shell-uninstall: both go.
        r = seed(home, brew, "Darwin", "--strip-all")
        gone = read(rc)
        check("--strip-all removes the Homebrew block",
              BEGIN not in gone and END not in gone and
              "HOMEBREW_PREFIX" not in gone, gone[-200:])
        check("--strip-all leaves the user's lines", "export MINE=1" in gone)

        # Linux: nothing, even with a brew sitting there.
        lhome = os.path.join(tmp, "linux")
        os.mkdir(lhome)
        r = seed(lhome, brew, "Linux")
        check("non-Darwin: seeder succeeds", r.returncode == 0)
        check("non-Darwin: no block written",
              BEGIN not in read(os.path.join(lhome, ".polishrc")))

        # A brew that fails: warn, keep the install green, write nothing.
        bad, _ = fake_brew(tmp, "exit 1", "brew-bad")
        bhome = os.path.join(tmp, "bad")
        os.mkdir(bhome)
        r = seed(bhome, bad)
        check("failing brew: install still succeeds", r.returncode == 0)
        check("failing brew: warns", "no Homebrew block" in r.stderr,
              r.stderr)
        check("failing brew: nothing written",
              BEGIN not in read(os.path.join(bhome, ".polishrc")))

        # A value that could break out of the quoted string is refused.
        evil, _ = fake_brew(tmp, SHELLENV.format(p='/x";touch /tmp/pwn;"'),
                            "brew-evil")
        ehome = os.path.join(tmp, "evil")
        os.mkdir(ehome)
        r = seed(ehome, evil)
        check("unsafe brew output is refused",
              BEGIN not in read(os.path.join(ehome, ".polishrc")))

        # A machine whose rc is the legacy ~/.hellishrc keeps one spelling.
        lg = os.path.join(tmp, "legacy")
        os.mkdir(lg)
        with open(os.path.join(lg, ".hellishrc"), "w") as f:
            f.write("# mine\n")
        seed(lg, brew)
        ltext = read(os.path.join(lg, ".hellishrc"))
        check("legacy rc gets the hellish-spelled block",
              count(ltext, LEGACY_BEGIN) == 1 and BEGIN not in ltext)
        check("no ~/.polishrc grows beside a legacy rc",
              not os.path.exists(os.path.join(lg, ".polishrc")))
        seed(lg, brew, "Darwin", "--strip-all")
        check("legacy block stripped",
              LEGACY_BEGIN not in read(os.path.join(lg, ".hellishrc")))

        # The uninstall route has to reach the stripper.
        check("register_shell --uninstall strips the managed blocks",
              "seed_hellishrc.sh" in read(REGISTER) and
              "--strip-all" in read(REGISTER))
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print("\n%d failure(s)" % len(FAILS))
    return 1 if FAILS else 0


if __name__ == "__main__":
    sys.exit(main())
