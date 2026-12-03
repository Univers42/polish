#!/usr/bin/env python3
"""Every knowledge-base note is well-formed and still points at real files.

docs/kb holds one platform fact per note (docs/kb/README.md). A note is
only worth having while it can be trusted, and the two ways it rots are
cheap to detect: its header loses a field someone needs to re-check it,
or the source file it says it affects is renamed and the note silently
describes code that is no longer there.

So this gates the format, not the facts. Facts are re-checked by running
each note's `verify` command on the platform it is about, which this file
does not do: most of them only make sense on a Mac.

Usage: python3 kb_notes_test.py [ignored]
"""
import glob
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
KB = os.path.join(ROOT, "docs", "kb")
FIELDS = ("id", "topic", "applies-to", "status", "verified-on", "sources",
          "verify", "affects", "issues")
TOPICS = ("filesystem", "process", "signals", "terminal", "session",
          "toolchain", "libc", "security")
FAILS = []


def check(name, cond, detail=""):
    if cond:
        return
    print("FAIL %s %s" % (name, detail))
    FAILS.append(name)


def header(path):
    """The `key: value` block between the first two `---` lines."""
    with open(path, encoding="utf-8") as handle:
        lines = handle.read().split("\n")
    if not lines or lines[0] != "---" or "---" not in lines[1:]:
        return None, ""
    end = lines.index("---", 1)
    fields = {}
    for line in lines[1:end]:
        key, sep, value = line.partition(":")
        if sep:
            fields[key.strip()] = value.strip()
    return fields, "\n".join(lines[end + 1:]).strip()


def check_note(path, seen):
    rel = os.path.relpath(path, ROOT)
    fields, body = header(path)
    check("%s has a header" % rel, fields is not None)
    if fields is None:
        return
    missing = [f for f in FIELDS if not fields.get(f)]
    check("%s has every field" % rel, not missing, "missing %s" % missing)
    stem = os.path.splitext(os.path.basename(path))[0]
    check("%s id equals its file name" % rel, fields.get("id") == stem)
    check("%s id is unique" % rel, fields.get("id") not in seen)
    seen.add(fields.get("id"))
    check("%s topic is known" % rel, fields.get("topic") in TOPICS,
          "got %r" % fields.get("topic"))
    check("%s status is verified or UNVERIFIED" % rel,
          fields.get("status") in ("verified", "UNVERIFIED"))
    check("%s says something" % rel, len(body) > 80)
    for target in fields.get("affects", "").split(","):
        target = target.strip()
        if target and target != "-":
            check("%s affects an existing path" % rel,
                  os.path.exists(os.path.join(ROOT, target)),
                  "no such path: %s" % target)


def main():
    notes = sorted(glob.glob(os.path.join(KB, "*", "*.md")))
    check("there are notes to check", len(notes) >= 5,
          "found %d under docs/kb" % len(notes))
    seen = set()
    for path in notes:
        check_note(path, seen)
    print("%d notes, %d checks failed" % (len(notes), len(FAILS)))
    sys.exit(1 if FAILS else 0)


main()
