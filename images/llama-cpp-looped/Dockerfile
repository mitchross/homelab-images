# syntax=docker/dockerfile:1@sha256:572cebbc2b15e6f84c077742952674889cb63cd5e9b80abdffcbe587b6f19183
# Patched llama-server for looped Qwen4, repackaged from the upstream release zip.
FROM debian:trixie-slim@sha256:faa19aad47c2bab02ff384beff2e98af8a452d6a089015a639b502e123d48979 AS fetch
ARG LOOPED_RELEASE=llama-4066b9d-loop5
ARG LOOPED_SHA256=3135b1919a619308bda61428b957d404b717252d6d266200c7eb029fe259b48a
RUN apt-get update && apt-get install -y --no-install-recommends ca-certificates curl unzip
RUN curl -fsSL -o /tmp/looped.zip "https://github.com/internet-projects/looped-qwen4/releases/download/${LOOPED_RELEASE}/looped-qwen4-llama-linux-x64-cuda12.zip" \
    && echo "${LOOPED_SHA256}  /tmp/looped.zip" | sha256sum -c - \
    && unzip -q /tmp/looped.zip -d /app \
    && chmod -R a+rX /app \
    && chmod 0755 /app/llama-server

FROM debian:trixie-slim@sha256:faa19aad47c2bab02ff384beff2e98af8a452d6a089015a639b502e123d48979
RUN apt-get update \
    && apt-get install -y --no-install-recommends libgomp1 libstdc++6 \
    && rm -rf /var/lib/apt/lists/*
COPY --from=fetch /app/ /app/
ENV HOME=/tmp \
    LD_LIBRARY_PATH=/app \
    LLAMA_ARG_HOST=0.0.0.0 \
    LLAMA_ARG_PORT=8080
LABEL org.opencontainers.image.source="https://github.com/mitchross/homelab-images" \
      org.opencontainers.image.url="https://github.com/internet-projects/looped-qwen4" \
      org.opencontainers.image.description="Patched llama-server and loop file for looped Qwen4-35B-A3B, CUDA 12"
USER 65532:65532
WORKDIR /tmp
EXPOSE 8080
ENTRYPOINT ["/app/llama-server"]
