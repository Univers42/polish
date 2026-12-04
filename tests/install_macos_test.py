#!/usr/bin/env python3
"""install.sh on macOS: the one-liner used to stop at "no prebuilt binary".

THE BUG. install.sh only knew polish-linux-x86_64 and verified it with
sha256sum, which macOS does not ship (it has `shasum -a 256`). On a Mac the
script printed "build from source" and exited before downloading anything;
and the account-shell lookup used getent, also absent, so a Mac whose login
shell is not $SHELL hooked the wrong rc.

WHAT THIS PROVES, against a fake release channel on 127.0.0.1 and a
throwaway HOME (never the real HOME, never sudo, never system mode):
  1. a user-mode install from polish-darwin-arm64 succeeds: the binary runs,
     the rc hook and ~/.polishrc are written;
  2. a corrupted .sha256 is refused and installs nothing;
  3. with neither sha256sum nor shasum on PATH it refuses, never skips;
  4. asset selection: Linux x86_64 keeps polish-linux-x86_64 + the legacy
     hellish-linux-x86_64 fallback, Linux aarch64 gets the same pair for
     aarch64 (from 3.5.0), Darwin picks per arch, Rosetta picks arm64,
     anything else keeps the build-from-source message.
Part 4 uses the test-only POLISH_UNAME_S / POLISH_UNAME_M /
POLISH_PROC_TRANSLATED / POLISH_ASSET_ONLY knobs of install.sh and runs on
any OS; parts 1-3 need a real Mac and SKIP elsewhere.

Caveat: the Intel and Rosetta paths are exercised only as asset NAMES --
no x86_64 binary runs here.

Usage: python3 install_macos_test.py [/path/to/hellish]   (the binary that
is served as the release asset; defaults to build/bin/polish)
"""
import functools
import http.server
import os
import platform
import shutil
import subprocess
import sys
import tarfile
import tempfile
import threading

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BIN = os.path.abspath(sys.argv[1] if len(sys.argv) > 1
                      else os.path.join(ROOT, "build", "bin", "polish"))
FAILS = 0


def check(ok, what, detail=""):
    global FAILS
    print(("  ok    " if ok else "  FAIL  ") + what)
    if not ok:
        FAILS += 1
        if detail:
            print("        " + detail.strip().replace("\n", "\n        "))


def run_install(script, home, base, args, path=None):
    env = {"PATH": path or "/usr/bin:/bin:/usr/sbin:/sbin", "HOME": home,
           "RC_TARGET": os.path.join(home, ".zshrc"),
           "POLISH_RELEASE_BASE": base,
           "POLISH_RAW_BASE": base + "/no-raw"}
    return subprocess.run(["sh", script] + args, cwd=home, env=env,
                          stdin=subprocess.DEVNULL, capture_output=True,
                          text=True, timeout=120)


def asset_pick(script, osname, arch, translated=""):
    env = {"PATH": "/usr/bin:/bin", "POLISH_UNAME_S": osname,
           "POLISH_UNAME_M": arch, "POLISH_PROC_TRANSLATED": translated,
           "POLISH_ASSET_ONLY": "1", "HOME": "/nonexistent"}
    r = subprocess.run(["sh", script], env=env, capture_output=True,
                       text=True, stdin=subprocess.DEVNULL, timeout=30)
    return r.returncode, r.stdout.strip(), r.stderr


def test_asset_selection(script):
    print("asset selection")
    rc, out, _ = asset_pick(script, "Linux", "x86_64")
    check(out == "polish-linux-x86_64 hellish-linux-x86_64" and rc == 0,
          "Linux x86_64 unchanged (polish + legacy fallback)", out)
    rc, out, _ = asset_pick(script, "Darwin", "arm64")
    check(out.split() == ["polish-darwin-arm64"], "Darwin arm64", out)
    rc, out, _ = asset_pick(script, "Darwin", "x86_64", "0")
    check(out.split() == ["polish-darwin-x86_64"], "Darwin x86_64", out)
    rc, out, _ = asset_pick(script, "Darwin", "x86_64", "1")
    check(out.split() == ["polish-darwin-arm64"],
          "Darwin x86_64 under Rosetta takes arm64", out)
    for arch in ("aarch64", "arm64"):
        rc, out, _ = asset_pick(script, "Linux", arch)
        check(out == "polish-linux-aarch64 hellish-linux-aarch64" and rc == 0,
              "Linux %s (polish + legacy fallback)" % arch, out)
    for osname, arch in (("FreeBSD", "amd64"), ("Linux", "riscv64")):
        rc, out, err = asset_pick(script, osname, arch)
        check(rc == 1 and "build from source" in err and out == "",
              "%s/%s keeps the build-from-source message" % (osname, arch),
              err)


def make_release(rel, binary, corrupt=False):
    dl = os.path.join(rel, "latest", "download")
    os.makedirs(dl)
    name = "polish-darwin-arm64"
    shutil.copy(binary, os.path.join(dl, name))
    digest = subprocess.run(["shasum", "-a", "256", name], cwd=dl,
                            capture_output=True, text=True).stdout
    if corrupt:
        digest = ("0" if digest[0] != "0" else "1") + digest[1:]
    with open(os.path.join(dl, name + ".sha256"), "w") as f:
        f.write(digest)
    with tarfile.open(os.path.join(dl, "hellish-install-bundle.tar.gz"),
                      "w:gz") as tar:
        for rel_path in ("user-install.sh", "hellishrc.example",
                         "tools/register_shell.sh",
                         "tools/seed_hellishrc.sh"):
            tar.add(os.path.join(ROOT, rel_path), arcname=rel_path)
        tar.add(os.path.join(ROOT, "share"), arcname="share")


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


def serve(directory):
    handler = functools.partial(Quiet, directory=directory)
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv, "http://127.0.0.1:%d" % srv.server_address[1]


def stub_path_without_hashers(work):
    stub = os.path.join(work, "nosha")
    os.makedirs(stub)
    for d in ("/usr/bin", "/bin", "/usr/sbin", "/sbin"):
        for n in os.listdir(d):
            if n in ("shasum", "sha256sum"):
                continue
            if not os.path.lexists(os.path.join(stub, n)):
                os.symlink(os.path.join(d, n), os.path.join(stub, n))
    return stub


def fresh_home(work, name):
    home = os.path.join(work, name)
    os.makedirs(home)
    return home


def test_good_install(script, work, base):
    home = fresh_home(work, "home-ok")
    r = run_install(script, home, base,
                    ["--user", "--yes", "--plugins=none"])
    dest = os.path.join(home, ".local", "bin", "polish")
    check(r.returncode == 0, "install exits 0", r.stderr[-400:])
    check("sha256 verified (polish-darwin-arm64)" in r.stdout,
          "downloaded and verified the darwin asset", r.stdout)
    v = None
    if os.path.exists(dest):
        v = subprocess.run([dest, "-c", "echo hi; exit 3"],
                           capture_output=True, text=True)
    check(v is not None and v.stdout.strip() == "hi" and v.returncode == 3,
          "installed binary runs a command and keeps its status")
    rc_path = os.path.join(home, ".zshrc")
    rc = ""
    if os.path.exists(rc_path):
        rc = open(rc_path).read()
    check("# >>> polish >>>" in rc and dest in rc, "rc hook written")
    check(os.path.exists(os.path.join(home, ".polishrc")),
          "~/.polishrc seeded")
    stub = stub_path_without_hashers(work)
    home = fresh_home(work, "home-nosha")
    r = run_install(script, home, base,
                    ["--user", "--yes", "--plugins=none"], path=stub)
    check(r.returncode != 0 and "refusing to install" in r.stderr
          and not os.path.exists(os.path.join(home, ".local")),
          "no sha256sum/shasum: refuses, installs nothing", r.stderr)


def test_bad_checksum(script, work):
    bad = os.path.join(work, "bad")
    make_release(bad, BIN, corrupt=True)
    srv, base = serve(bad)
    home = fresh_home(work, "home-bad")
    r = run_install(script, home, base,
                    ["--user", "--yes", "--plugins=none"])
    check(r.returncode != 0 and "verification FAILED" in r.stderr
          and not os.path.exists(os.path.join(home, ".local")),
          "corrupt .sha256: refused, nothing installed", r.stderr)
    srv.shutdown()


def test_install(script, work):
    print("user-mode install from a fake release")
    good = os.path.join(work, "good")
    make_release(good, BIN)
    srv, base = serve(good)
    test_good_install(script, work, base)
    srv.shutdown()
    test_bad_checksum(script, work)


def main():
    work = tempfile.mkdtemp(prefix="install-macos-")
    try:
        script = os.path.join(work, "install.sh")
        shutil.copy(os.path.join(ROOT, "install.sh"), script)
        test_asset_selection(script)
        if platform.system() != "Darwin":
            print("SKIP: the install half needs macOS (shasum, codesign)")
        elif not os.access(BIN, os.X_OK):
            print("SKIP: no binary at %s" % BIN)
        else:
            test_install(script, work)
    finally:
        shutil.rmtree(work, ignore_errors=True)
    print("FAILED: %d" % FAILS if FAILS else "PASS")
    sys.exit(1 if FAILS else 0)


main()
