# syntax=docker/dockerfile:1@sha256:572cebbc2b15e6f84c077742952674889cb63cd5e9b80abdffcbe587b6f19183
# Storage benchmark pod: fio plus jq for parsing its JSON output.
# bash, coreutils, findutils and util-linux ship in the Debian base image.
FROM debian:trixie-slim@sha256:faa19aad47c2bab02ff384beff2e98af8a452d6a089015a639b502e123d48979
ARG FIO_VERSION=3.39-1
ARG JQ_VERSION=1.7.1-6+deb13u4
RUN apt-get update \
    && apt-get install -y --no-install-recommends "fio=$FIO_VERSION" "jq=$JQ_VERSION" \
    && rm -rf /var/lib/apt/lists/*
COPY scripts/smoke.sh /usr/local/bin/fio-image-smoke
ENV HOME=/tmp
LABEL org.opencontainers.image.source="https://github.com/mitchross/homelab-images" \
      org.opencontainers.image.description="fio storage benchmark with jq, for in-cluster volume tests"
USER 65532:65532
WORKDIR /tmp
CMD ["fio", "--version"]
