#!/bin/sh
# build_readline_macos.sh PREFIX [WORKDIR]
#
# Builds a static GNU readline 8.3 (+ official patches 001-006, the level
# Homebrew ships as 8.3.6) into PREFIX, targeting MACOSX_DEPLOYMENT_TARGET
# (default 13.0). Use it with: make OPT=1 BREW_PREFIX_RL=PREFIX all
#
# Why not `brew install readline`: Homebrew's libreadline.a is built for the
# runner's own macOS, so linking it into a macOS 13 binary makes ld warn
# "built for newer 'macOS' version" and the binary can reference symbols
# older systems lack. Building from source with the floor set avoids that.
#
# Caveat: integrity rests on the pinned sha256 values below; the patch set is
# pinned as one digest of the six files concatenated, so a single swapped
# patch is caught but not named. Bumping readline means updating both.
set -eu

RL_SHA256=fe5383204467828cd495ee8d1d3c037a7eba1389c22bc6a041f627976f9061cc
RL_PATCHES_SHA256=9be523a374ea682d5b3821e4ad25c2c7d5c2b89ae5234767ea49faeac7eaa73e
BASE=https://ftp.gnu.org/gnu/readline

prefix=${1:?usage: build_readline_macos.sh PREFIX [WORKDIR]}
work=${2:-$(mktemp -d)}
export MACOSX_DEPLOYMENT_TARGET="${MACOSX_DEPLOYMENT_TARGET:-13.0}"

mkdir -p "$work" "$prefix"
cd "$work"
curl --proto "=https" --proto-redir "=https" --tlsv1.2 -fsSL -o readline-8.3.tar.gz "$BASE/readline-8.3.tar.gz"
echo "$RL_SHA256  readline-8.3.tar.gz" | shasum -a 256 -c -
for n in 1 2 3 4 5 6; do
	curl --proto "=https" --proto-redir "=https" --tlsv1.2 -fsSL -o "readline83-00$n" "$BASE/readline-8.3-patches/readline83-00$n"
done
got=$(cat readline83-001 readline83-002 readline83-003 readline83-004 \
	readline83-005 readline83-006 | shasum -a 256 | sed 's/ .*//')
[ "$got" = "$RL_PATCHES_SHA256" ] || {
	echo "readline patches sha256 mismatch: $got" >&2
	exit 1
}
tar xzf readline-8.3.tar.gz
cd readline-8.3
for n in 1 2 3 4 5 6; do
	patch -p0 < "../readline83-00$n"
done
./configure --prefix="$prefix" --disable-shared --enable-static \
	> configure.log 2>&1
make -j"$(getconf _NPROCESSORS_ONLN)" > make.log 2>&1
make install > install.log 2>&1
test -s "$prefix/lib/libreadline.a"
echo "readline built: $prefix/lib/libreadline.a (target $MACOSX_DEPLOYMENT_TARGET)"
