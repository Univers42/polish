# ============================================================================
# Build hellish from source AND install zsh, so the zsh-style two-argument
# `cd old new` extension can be diffed against the shell it imitates. The host
# has no zsh; this image is its oracle.
#
#   docker build -f docker/Dockerfile.zsh -t hellish:zsh .
#   docker run --rm hellish:zsh            # runs tests/cd_zsh_compare.sh
# or simply:  make cd-zsh-test
# ============================================================================
FROM debian:stable-slim@sha256:a64d9dbf633e2a2503afac76be521dc25d9b5765150b30d31a3914d4ae969cab

RUN set -eux; \
	apt-get update; \
	apt-get install -y --no-install-recommends \
		build-essential libreadline-dev git ca-certificates bash zsh; \
	rm -rf /var/lib/apt/lists/*

# Non-root (S6471): the build and the tests need no privilege, and a user
# that cannot write outside /hellish keeps a stray test from touching the image.
RUN useradd -m -s /bin/bash tester \
	&& mkdir /hellish && chown tester:tester /hellish
USER tester
WORKDIR /hellish
COPY --chown=tester:tester Makefile Makefile
COPY --chown=tester:tester mk/ mk/
COPY --chown=tester:tester src/ src/
COPY --chown=tester:tester incs/ incs/
COPY --chown=tester:tester vendor/ vendor/
COPY --chown=tester:tester tests/ tests/
COPY --chown=tester:tester tools/ tools/
COPY --chown=tester:tester share/ share/

# Optimised, libc-allocator binary: the most portable combination.
RUN make fclean >/dev/null 2>&1 || true; \
	make all OPT=1 SAFE=1; \
	./build/bin/hellish -c 'echo "hellish built OK for zsh-compare"'

ENV HELLISH_NO_UPDATE_CHECK=1 HELLISH_NO_BANNER=1
CMD ["bash", "tests/cd_zsh_compare.sh"]
