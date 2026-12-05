#!/bin/sh
# Regenerate fuzz/corpus/parse/ from the golden-suite category files.
#
# usage: fuzz/seed.sh [count]      (default 500)
#
# One input per file, named by content hash. Lines are picked at an even
# stride over every category listed in tests/tester so no single category
# dominates; the pick is deterministic. Byte 0 of an input is the dialect
# selector fuzz_parse.c reads (even = bash, odd = zsh; the seeds use the
# characters 0 and 1): every 8th seed gets the
# zsh byte so both grammars start with coverage.
#
# Caveat: lines are single-command snippets, so multi-line constructs only
# enter the corpus via the fuzzer's own mutations or the dictionary.
set -eu

root=$(cd "$(dirname "$0")/.." && pwd)
out="$root/fuzz/corpus/parse"
want="${1:-500}"
pool=$(mktemp)
trap 'rm -f "$pool"' EXIT

grep -o '"[a-z0-9_]*"' "$root/tests/tester" | tr -d '"' | sort -u |
while read -r name; do
	[ -f "$root/tests/$name" ] && cat "$root/tests/$name"
done | awk 'length($0) > 0 && length($0) < 1500' > "$pool"

total=$(wc -l < "$pool")
stride=$((total / want))
[ "$stride" -ge 1 ] || stride=1
rm -rf "$out"
mkdir -p "$out"
awk -v s="$stride" -v want="$want" -v out="$out" '
	NR % s == 0 && n < want {
		n++
		f = sprintf("%s/seed%04d", out, n)
		printf "%s%s\n", (n % 8 == 0) ? "1" : "0", $0 > f
		close(f)
	}' "$pool"
echo "seeded $(ls "$out" | wc -l | tr -d ' ') files from $total lines"
