"""Whether the self-updater can reach its install step on this machine.

update_asset_name() (src/platform/posix/update_endpoint.c) publishes and
fetches Linux x86_64/aarch64 binaries only; anywhere else update_apply
stops at step 1 with "no release binary is published for this OS", so a
test of the install step itself cannot run there. The macOS updater is
tracked in #346 and #222.

Caveat: this mirrors that C function by hand. Widening its platform list
without widening REACHES_INSTALL turns real checks into SKIP lines.
"""
import platform
import sys

REACHES_INSTALL = (platform.system() == "Linux"
                   and platform.machine() in ("x86_64", "aarch64"))


def skip_all(names, failed=0):
    """Print one SKIP line per check that cannot run here, then exit.

    A skip is reported, never counted as a pass; the exit status still
    reflects any check that failed before this point."""
    for name in names:
        print("  SKIP: %s (updater has no release binary for %s/%s, #346)"
              % (name, platform.system(), platform.machine()))
    print("\n%d checks failed, %d skipped" % (failed, len(names)))
    sys.exit(1 if failed else 0)
