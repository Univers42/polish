# Fuzzing

`fuzz_parse` is a libFuzzer target that feeds arbitrary bytes through the
production lexer, heredoc splitter, parser and word reparser (the path
`hellish --debug=parser -c` takes) under ASan + UBSan. It never executes
anything. The first input byte picks the dialect (even = bash, odd = zsh);
the rest is the script.

Not covered: expansion, execution, aliases, interactive input. A tree is
only built when the tokenizer says the input is complete, as in production.

## Build and run

```sh
make fuzz                       # -> build/fuzz/fuzz_parse
make fuzz-run FUZZ_SECONDS=300  # corpus in build/fuzz/corpus, crashes in fuzz/crashes-found/
```

Needs clang with libFuzzer. Apple clang has none; the Makefile picks
Homebrew LLVM (`brew install llvm`) automatically. `FUZZ_CC=...` overrides.
The target is built from every `src/` object except `src/core/shell.c`
(the `main()`), against a libc-malloc libft so ASan sees every allocation.

Run by hand to keep going past the first crash:

```sh
build/fuzz/fuzz_parse build/fuzz/corpus fuzz/corpus/parse \
    -dict=fuzz/parse.dict -close_fd_mask=2 -max_len=4096 \
    -fork=4 -ignore_crashes=1 -artifact_prefix=fuzz/crashes-found/
```

`-close_fd_mask=2` silences the shell's own diagnostics on stderr.

## Seeds and dictionary

`fuzz/corpus/parse/` is generated from the golden-suite category files:

```sh
sh fuzz/seed.sh [count]   # default 500, deterministic, one input per file
```

`fuzz/parse.dict` lists the tokens the lexer and parser branch on. Add a
seed by dropping a file in `fuzz/corpus/parse/` (first byte `0` or `1`).

## Reproduce a crash

```sh
build/fuzz/fuzz_parse path/to/crash-<hash>
```

From a CI log, decode the printed base64 first:
`printf '%s' '<base64>' | base64 -d > crash-input`. Drop the first byte to
get the script text; run it with `hellish -c "$(tail -c +2 crash-input)"`
to see whether the real shell fails the same way. Keep the reproducer as a
regression seed once the bug is fixed.

## CI

`.github/workflows/cflite_pr.yml` (pull requests touching `src/`, `incs/`,
`fuzz/`; 300 s) and `cflite_batch.yml` (weekly on main; 30 min) run
ClusterFuzzLite with the ASan build from `.clusterfuzzlite/`. Test the
container build locally:

```sh
docker build -f .clusterfuzzlite/Dockerfile -t polish-cflite .
docker run --rm -e SRC=/src -e OUT=/out -v "$PWD/build/cflite-out:/out" \
    polish-cflite bash /src/build.sh
```
