# Fuzzing build, included from the top-level Makefile (needs SRCS, INCLUDES,
# CFLAGS_BASE, UNAME_S, BREW_PREFIX_RL from there).
#
# Every src/ object except src/core/shell.c (the only file with main()) is
# compiled with sanitizer coverage into build/fuzz/obj, linked with libft
# (libc allocator; SAFE=0/ft_malloc would hide heap bugs from ASan) and the
# libFuzzer harness. Nothing here touches the normal build trees.
#
# OSS-Fuzz / ClusterFuzzLite override FUZZ_CC, FUZZ_COMPILE_SAN and
# FUZZ_LINK_SAN with $CC, $CFLAGS and $LIB_FUZZING_ENGINE (see
# .clusterfuzzlite/build.sh). Locally on macOS Apple clang ships no
# libFuzzer, so Homebrew LLVM is preferred when present.

ifeq ($(UNAME_S),Darwin)
FUZZ_LLVM := $(shell brew --prefix llvm 2>/dev/null)
endif
ifneq ($(wildcard $(FUZZ_LLVM)/bin/clang),)
FUZZ_CC ?= $(FUZZ_LLVM)/bin/clang
else
FUZZ_CC ?= clang
endif

FUZZ_DIR         := build/fuzz
FUZZ_BIN         := $(FUZZ_DIR)/fuzz_parse
FUZZ_COMPILE_SAN ?= -fsanitize=fuzzer-no-link,address,undefined \
	-fno-sanitize-recover=undefined
FUZZ_LINK_SAN    ?= -fsanitize=fuzzer,address,undefined
FUZZ_OPT         ?= -O1 -g -fno-omit-frame-pointer
FUZZ_SRCS        := $(filter-out $(SRC_DIR)/core/shell.c,$(SRCS))
FUZZ_OBJS        := $(patsubst $(SRC_DIR)/%.c,$(FUZZ_DIR)/obj/%.o,$(FUZZ_SRCS))
FUZZ_LIBFT       := vendor/libft/build-fuzz/lib/libft.a
FUZZ_EXTRA_CFLAGS ?=
FUZZ_CFLAGS      := $(CFLAGS_BASE) $(FUZZ_OPT) $(FUZZ_COMPILE_SAN) \
	$(INCLUDES) $(FUZZ_EXTRA_CFLAGS)
FUZZ_SECONDS     ?= 60

# Platform files see the private headers of the modules they implement
# (same rule as the main build).
$(FUZZ_DIR)/obj/platform/%.o: FUZZ_CFLAGS += -I./src/execution \
	-I./src/expander -I./src/builtins -I./src/job_control \
	-I./src/infrastructure

$(FUZZ_DIR)/obj/%.o: $(SRC_DIR)/%.c
	@mkdir -p $(dir $@)
	@$(FUZZ_CC) $(FUZZ_CFLAGS) -MMD -MP -c $< -o $@

$(FUZZ_DIR)/fuzz_parse.o: fuzz/fuzz_parse.c
	@mkdir -p $(dir $@)
	@$(FUZZ_CC) $(FUZZ_CFLAGS) -MMD -MP -c $< -o $@

# Only the static archive is built: the .so link needs the sanitizer runtime.
# SAFE=1: libc malloc, so ASan sees every allocation. libft is instrumented
# for coverage too, otherwise the fuzzer is blind inside the string helpers.
$(FUZZ_LIBFT):
	@$(MAKE) -C vendor/libft SAFE=1 BUILD_DIR=build-fuzz CC="$(FUZZ_CC)" \
		EXTRA_CFLAGS="$(FUZZ_OPT) $(FUZZ_COMPILE_SAN)" \
		build-fuzz/lib/libft.a

$(FUZZ_BIN): $(FUZZ_OBJS) $(FUZZ_DIR)/fuzz_parse.o $(FUZZ_LIBFT)
	@$(FUZZ_CC) $(FUZZ_LINK_SAN) $(FUZZ_OBJS) $(FUZZ_DIR)/fuzz_parse.o \
		$(FUZZ_LIBFT) \
		$(if $(BREW_PREFIX_RL),-L$(BREW_PREFIX_RL)/lib) -lreadline \
		-o $@
	@echo "built $@"

-include $(FUZZ_OBJS:.o=.d) $(FUZZ_DIR)/fuzz_parse.d

fuzz: $(FUZZ_BIN)  ## Build the libFuzzer parser target → build/fuzz/fuzz_parse

# stderr is closed for the target (diagnostics are noise); libFuzzer
# restores it for its own reports. Crashes land in fuzz/crashes-found/.
fuzz-run: fuzz  ## Run the parser fuzzer for FUZZ_SECONDS (default 60)
	@mkdir -p fuzz/crashes-found $(FUZZ_DIR)/corpus
	@$(FUZZ_BIN) $(FUZZ_DIR)/corpus fuzz/corpus/parse \
		-dict=fuzz/parse.dict -close_fd_mask=2 -max_len=4096 \
		-artifact_prefix=fuzz/crashes-found/ \
		-max_total_time=$(FUZZ_SECONDS)

.PHONY: fuzz fuzz-run
