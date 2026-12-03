---
id: apple-bash-identity-vars
topic: session
applies-to: macOS 13+
status: verified
verified-on: 2026-12-03, macOS 27.2.1 (26B131), arm64, bash 5.3.9 built from source
sources: bash 5.3.9 built by tests/build_oracle.sh
verify: ~/bash-5.3.9/bin/bash -c 'echo $OSTYPE $MACHTYPE $HOSTTYPE ${BASH_VERSINFO[5]}'
affects: src/environment/init_dft_env.c
issues: #218
---

bash takes its identity variables from the configure triplet of the build,
not from `uname` at run time. Built on an Apple Silicon Mac, bash 5.3.9
reports `OSTYPE=darwin27.2.0`, `MACHTYPE=aarch64-apple-darwin27.2.0`,
`HOSTTYPE=aarch64` and `BASH_VERSINFO[5]` equal to `MACHTYPE`. The machine
is `aarch64`, although `uname -m` prints `arm64`, and the OS carries the
kernel release of the build host.

Other shells on the same machine disagree: Apple's bash 3.2 says
`arm64-apple-darwin26` and `HOSTTYPE=arm64`; zsh says `OSTYPE=darwin26.0`
with `CPUTYPE=arm64`.

For the shell: the values to match are the pinned oracle's on each host.
On Darwin that is `darwin<release>`, `<machine>-apple-darwin<release>` with
`arm64` spelled `aarch64`.
