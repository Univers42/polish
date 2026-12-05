# Build image for ClusterFuzzLite. Pinned by digest (the index digest of
# gcr.io/oss-fuzz-base/base-builder as of 2026-12-05) so a base-image update
# cannot change what a PR is fuzzed with; bump it deliberately.
FROM gcr.io/oss-fuzz-base/base-builder@sha256:cad605b956f8d7a51ad216ff632bd8d8cd7236c8bf1e62e0161dc6c2d6b0a6db

RUN apt-get update \
	&& apt-get install -y --no-install-recommends libreadline-dev make zip \
	&& rm -rf /var/lib/apt/lists/*

COPY . $SRC/polish
WORKDIR $SRC/polish
COPY .clusterfuzzlite/build.sh $SRC/
