---
id: apple-no-static-adhoc-signed
topic: security
applies-to: macOS 13+ on arm64
status: verified
verified-on: 2026-12-03, macOS 27.2.1 (26B131), arm64, Apple clang 21.0.0
sources: ld diagnostics; man 1 codesign
verify: echo 'int main(void){return 0;}' | cc -static -x c - -o /dev/null; codesign -dv build/bin/polish
affects: Makefile, src/platform/posix/update_apply.c, tools/register_shell.sh
issues: #219, #346
---

A fully static executable cannot be linked on macOS: `cc -static` fails with
`ld: library 'crt0.o' not found`. Every binary links `libSystem` dynamically,
so the Linux release recipe (a static musl binary) has no equivalent.

Every arm64 executable carries a code signature. The linker adds an ad-hoc
one by itself (`codesign -dv` on a fresh build shows `flags=0x20002(adhoc,
linker-signed)`, `Signature=adhoc`), which is enough to run locally.

UNVERIFIED here, from Apple's documentation only: a file whose contents are
modified in place after signing no longer matches its signature and the
kernel may kill it at launch, which is why an updater should write a new
file, sign it, and rename it over the old one; and a binary downloaded by a
browser carries the `com.apple.quarantine` attribute and is checked by
Gatekeeper, which an ad-hoc signature does not satisfy.
