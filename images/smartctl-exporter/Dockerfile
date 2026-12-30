# syntax=docker/dockerfile:1@sha256:572cebbc2b15e6f84c077742952674889cb63cd5e9b80abdffcbe587b6f19183
# Upstream smartctl_exporter at a pinned release, plus one upstream fix that is not merged yet (PR 397).
# Without the fix, a drive that reports SCSI verify or endurance counters makes every scrape return HTTP 500.
FROM golang:1.27.5-alpine3.25@sha256:8a75a689dd0c842764e6df05ff6d8a06fd2c2824f3668352f747bef28e6b39fa AS build
ARG SMARTCTL_EXPORTER_VERSION=0.15.0
# Commit that the upstream v0.15.0 tag points to.
ARG UPSTREAM_COMMIT=110b8cd0a97524bcc9f5f3ac8f4ebbfeba02fdd8
ARG PATCH_ID=pr397
# git only applies the patch; it does not reach the final image.
RUN apk add --no-cache git=2.56.1-r0
WORKDIR /src
RUN wget -qO- "https://codeload.github.com/prometheus-community/smartctl_exporter/tar.gz/${UPSTREAM_COMMIT}" \
    | tar -xz --strip-components=1
COPY scsi-descriptors.patch /tmp/
# The patch brings its own test: Describe must list every descriptor that Collect can emit.
RUN git apply /tmp/scsi-descriptors.patch \
    && go test ./... \
    && CGO_ENABLED=0 go build -trimpath -ldflags "-s -w \
       -X github.com/prometheus/common/version.Version=${SMARTCTL_EXPORTER_VERSION}-${PATCH_ID} \
       -X github.com/prometheus/common/version.Revision=${UPSTREAM_COMMIT}" \
       -o /smartctl_exporter .

# The upstream release image supplies smartmontools, the user and the entrypoint; only the binary changes.
FROM docker.io/prometheuscommunity/smartctl-exporter:v0.15.0@sha256:a76e08dbf5db4781fefd1ed81c65ad46ae8d2849dae6b6d3acebcde2fc4e59d6
COPY --from=build /smartctl_exporter /bin/smartctl_exporter
LABEL org.opencontainers.image.source="https://github.com/mitchross/homelab-images" \
      org.opencontainers.image.description="smartctl_exporter with the upstream SCSI descriptor fix (PR 397)"
