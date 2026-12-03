---
id: apple-clang-no-lsan-arm64
topic: toolchain
applies-to: macOS 13+ on arm64, Apple clang
status: verified
verified-on: 2026-12-03, macOS 27.2.1 (26B131), arm64, Apple clang 21.0.0, Homebrew clang 23.1.6
sources: clang driver diagnostics; compiler-rt runtime message
verify: echo 'int main(void){return 0;}' | cc -fsanitize=address,leak -x c - -o /dev/null
affects: Makefile, tests/sanitizer_flags_test.py, tests/run_scripts.sh, tests/verify_alloc.sh
issues: #214, #353
---

Apple clang has no LeakSanitizer for arm64. `-fsanitize=leak` is rejected by
the driver (`unsupported option '-fsanitize=leak' for target
'arm64-apple-darwin'`), and an AddressSanitizer binary built with it aborts
at start when run with `ASAN_OPTIONS=detect_leaks=1` (`detect_leaks is not
supported on this platform`).

Homebrew's LLVM clang on the same machine does ship LSan for arm64: it
accepts `-fsanitize=address,leak` and reports leaks at exit. `leaks
--atExit -- <cmd>` also works on an unsanitized binary.

For the shell: the debug build probes the flag instead of assuming it, a
leak-checked build on a Mac is `make re CC="$(brew --prefix llvm)/bin/clang"`,
and a script must not export `detect_leaks=1` without checking the binary
accepts it.
