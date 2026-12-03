# Platform knowledge base

Facts about the operating systems polish runs on that the code depends on
and that are not obvious from the code. One fact per note, each with the
command that proves it, so a note can be re-checked instead of trusted.

It exists because macOS bring-up found its defects one CI round trip at a
time (`wiki/platforms.md`). A fact written here is found once.

## Layout

| Path | Content |
|---|---|
| `docs/kb/apple/*.md` | macOS / Darwin facts |
| `tools/kb/fetch_apple.sh` | collects raw reference material into `.cache/kb/` |
| `tests/kb_notes_test.py` | checks every note is well-formed (`make pty-test`) |

## Note format

```
---
id: apple-<slug>            # unique, equals the file name without .md
topic: filesystem | process | signals | terminal | session | toolchain | libc | security
applies-to: macOS 13+       # the OS versions the fact is claimed for
status: verified | UNVERIFIED
verified-on: 2026-12-03, macOS 27.2.1 (26B131), arm64
sources: SDK usr/include/sys/signal.h; man 3 signal
verify: <one shell command that reproduces the fact on a Mac>
affects: incs/shell.h, src/builtins/builtin_kill.c   # repo paths, or "-"
issues: #341
---

One or two paragraphs: the fact, then what it means for the shell.
```

## Rules

- **One fact per note.** Two facts are two notes, linked by `id`.
- **`verified` means the `verify` command was run** on the machine named in
  `verified-on` and printed what the note says. A fact taken only from web
  documentation is `UNVERIFIED` until someone runs a command for it.
- **`applies-to` is a claim, `verified-on` is evidence.** A note verified on
  one release says so; it does not pretend to cover the others.
- **Sources, most authoritative first:** the macOS SDK headers
  (`xcrun --show-sdk-path`: availability and deprecation attributes are what
  the compiler enforces) and man pages; Apple open source (Libc, xnu);
  developer.apple.com documentation and archived guides.
- **Apple's documentation is copyrighted.** Raw pages go to `.cache/kb/`,
  which is not tracked. Notes are written in our own words and link the
  source.
- **`affects` paths must exist.** The check fails when a note points at a
  file that moved, which is how a note finds out it is stale.
- The list of calls banned from shared code lives in the boundary guard
  (`tests/linux_only_apis_test.py`), not here. Notes explain a ban; they do
  not define it.

## What it does not do

It does not cover Linux distributions or Windows yet, it is not a build
input, and a `verified` note says nothing about macOS releases other than
the one in `verified-on`.
