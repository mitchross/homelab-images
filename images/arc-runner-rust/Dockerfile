# syntax=docker/dockerfile:1@sha256:572cebbc2b15e6f84c077742952674889cb63cd5e9b80abdffcbe587b6f19183
# Rebuild the stable plugin with patched dependencies until Docker ships them.
FROM golang:1.27.5-alpine3.24@sha256:73ccbb50bd7aee45389a12248d61e76f144a841429551fd6208201b535b09868 AS buildx
# renovate: datasource=github-releases depName=docker/buildx extractVersion=^v(?<version>.+)$
ARG BUILDX_VERSION=0.39.1
# renovate: datasource=go depName=github.com/moby/go-archive extractVersion=^v(?<version>.+)$
ARG GO_ARCHIVE_VERSION=0.3.3
# renovate: datasource=go depName=golang.org/x/net extractVersion=^v(?<version>.+)$
ARG X_NET_VERSION=0.65.0
# renovate: datasource=go depName=go.opentelemetry.io/otel/exporters/otlp/otlptrace extractVersion=^v(?<version>.+)$
ARG OTEL_VERSION=1.48.0
WORKDIR /src
RUN --mount=type=cache,target=/go/pkg/mod --mount=type=cache,target=/root/.cache/go-build \
    go mod init local/runner-buildx \
    && go get "github.com/docker/buildx/cmd/buildx@v${BUILDX_VERSION}" \
        "github.com/moby/go-archive@v${GO_ARCHIVE_VERSION}" "golang.org/x/net@v${X_NET_VERSION}" \
        "go.opentelemetry.io/otel/exporters/otlp/otlptrace/otlptracegrpc@v${OTEL_VERSION}" \
        "go.opentelemetry.io/otel/exporters/otlp/otlptrace/otlptracehttp@v${OTEL_VERSION}" \
        "go.opentelemetry.io/otel/exporters/otlp/otlpmetric/otlpmetricgrpc@v${OTEL_VERSION}" \
        "go.opentelemetry.io/otel/exporters/otlp/otlpmetric/otlpmetrichttp@v${OTEL_VERSION}" \
    && go mod verify \
    && CGO_ENABLED=0 go build -trimpath -ldflags "-s -w -X github.com/docker/buildx/version.Version=v${BUILDX_VERSION}+homelab" \
        -o /docker-buildx github.com/docker/buildx/cmd/buildx

# ARC runner for Rust repos: the build tools, Rust toolchain and sccache that CI used to install per job.
FROM ghcr.io/actions/actions-runner:2.339.1@sha256:c42d2486c3e48af611257202bf1616cceaa916d5b56d5a1c84a5a138d206e84f
USER root
SHELL ["/bin/bash", "-o", "pipefail", "-c"]
# renovate: datasource=github-tags depName=rust-lang/rustup
ARG RUSTUP_VERSION=1.29.4
# Keep in step with rust-toolchain.toml in the Rust repos; a different channel still works, rustup downloads it per job.
# renovate: datasource=github-releases depName=rust-lang/rust
ARG RUST_VERSION=1.101.0
# Bump SCCACHE_SHA256 by hand from the release's .tar.gz.sha256 asset; the build fails until it matches.
ARG SCCACHE_SHA256=14a7dbbc66390341a5107c442d01e2c79b384d9730eaa5e480c7fbb75133fecb
# renovate: datasource=github-releases depName=mozilla/sccache extractVersion=^v(?<version>.+)$
ARG SCCACHE_VERSION=0.23.0
RUN apt-get update \
    && apt-get -y upgrade \
    && apt-get install -y --no-install-recommends \
      build-essential cmake pkg-config protobuf-compiler libprotobuf-dev \
    && rm -rf /var/lib/apt/lists/*
RUN curl -fsSL "https://github.com/mozilla/sccache/releases/download/v${SCCACHE_VERSION}/sccache-v${SCCACHE_VERSION}-x86_64-unknown-linux-musl.tar.gz" -o /tmp/sccache.tgz \
    && echo "${SCCACHE_SHA256}  /tmp/sccache.tgz" | sha256sum -c - \
    && tar -xzf /tmp/sccache.tgz -C /tmp \
    && install -m 0755 "/tmp/sccache-v${SCCACHE_VERSION}-x86_64-unknown-linux-musl/sccache" /usr/local/bin/sccache \
    && rm -r /tmp/sccache.tgz "/tmp/sccache-v${SCCACHE_VERSION}-x86_64-unknown-linux-musl"
# ARC delegates Docker to a sidecar. The JavaScript handler only needs node24/bin/node.
RUN rm -f /usr/bin/{containerd,containerd-shim-runc-v2,ctr,dockerd,docker-init,docker-proxy,runc} \
    && rm -r /home/runner/externals/node24/{bin/npm,bin/npx,lib/node_modules/npm}
# Rust lives in the runner's home so rustup can still add a toolchain a repo pins differently.
USER runner
ENV PATH=/home/runner/.cargo/bin:${PATH}
RUN curl -fsSL "https://static.rust-lang.org/rustup/archive/${RUSTUP_VERSION}/x86_64-unknown-linux-gnu/rustup-init" -o /tmp/rustup-init \
    && sha=$(curl -fsSL "https://static.rust-lang.org/rustup/archive/${RUSTUP_VERSION}/x86_64-unknown-linux-gnu/rustup-init.sha256" | cut -d' ' -f1) \
    && echo "${sha:?no checksum}  /tmp/rustup-init" | sha256sum -c - \
    && chmod +x /tmp/rustup-init \
    && /tmp/rustup-init -y --no-modify-path --profile minimal \
         --default-toolchain "$RUST_VERSION" --component clippy,rustfmt \
    && rm /tmp/rustup-init \
    && rustup set auto-self-update disable
COPY --from=buildx /docker-buildx /usr/local/lib/docker/cli-plugins/docker-buildx
COPY --chmod=0755 scripts/smoke.sh /usr/local/bin/arc-runner-rust-smoke
LABEL org.opencontainers.image.source="https://github.com/mitchross/homelab-images" \
      org.opencontainers.image.description="GitHub Actions ARC runner with Rust, clippy, rustfmt, sccache, protoc and cmake"
