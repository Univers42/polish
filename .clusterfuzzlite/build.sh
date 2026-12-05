#!/bin/bash -eu
# Builds the libFuzzer targets for ClusterFuzzLite / OSS-Fuzz. The engine,
# sanitizer and coverage flags come from the environment ($CC, $CFLAGS,
# $LIB_FUZZING_ENGINE); the Makefile's `fuzz` target does the compile.
#
# -Wno-error: the shell builds with -Werror against the compilers it pins;
# the base-builder clang is newer and a new warning must not turn into a
# failed fuzz build (the normal CI build still enforces -Werror).
cd "$SRC/polish"
rm -rf build/fuzz vendor/libft/build-fuzz
make fuzz \
	FUZZ_CC="$CC" \
	FUZZ_OPT="" \
	FUZZ_COMPILE_SAN="$CFLAGS" \
	FUZZ_LINK_SAN="$CFLAGS $LIB_FUZZING_ENGINE" \
	FUZZ_EXTRA_CFLAGS="-Wno-error"

cp build/fuzz/fuzz_parse "$OUT/fuzz_parse"
cp fuzz/parse.dict "$OUT/fuzz_parse.dict"
zip -jqr "$OUT/fuzz_parse_seed_corpus.zip" fuzz/corpus/parse
printf '[libfuzzer]\nclose_fd_mask=2\nmax_len=4096\n' \
	> "$OUT/fuzz_parse.options"
