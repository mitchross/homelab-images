# syntax=docker/dockerfile:1@sha256:572cebbc2b15e6f84c077742952674889cb63cd5e9b80abdffcbe587b6f19183
FROM debian:trixie-slim@sha256:faa19aad47c2bab02ff384beff2e98af8a452d6a089015a639b502e123d48979 AS fetch
ARG ENGINE_RELEASE=20251207-174704
ARG ENGINE_SHA256=a9fab3c770b62f2b7a35d8d6d61eb4e8b3aef79128b665c919d080b85a2292f2
ARG MODELS_TAG=v2.15.0
RUN apt-get update \
    && apt-get install -y --no-install-recommends ca-certificates curl unzip \
    && rm -rf /var/lib/apt/lists/*
WORKDIR /opt/upscayl/models
COPY models.sha256 /tmp/models.sha256
RUN set -eu; \
    name="upscayl-bin-${ENGINE_RELEASE}-linux"; \
    curl -fsSL --retry 3 -o /tmp/engine.zip "https://github.com/upscayl/upscayl-ncnn/releases/download/${ENGINE_RELEASE}/${name}.zip"; \
    echo "${ENGINE_SHA256}  /tmp/engine.zip" | sha256sum -c -; \
    unzip -q /tmp/engine.zip -d /tmp/engine; \
    install -m 0755 "/tmp/engine/${name}/upscayl-bin" ../upscayl-bin; \
    install -m 0644 "/tmp/engine/${name}/LICENSE" ../LICENSE; \
    while read -r _ file; do \
      curl -fsSL --retry 3 -o "$file" "https://raw.githubusercontent.com/upscayl/upscayl/${MODELS_TAG}/resources/models/${file}"; \
    done < /tmp/models.sha256; \
    sha256sum -c /tmp/models.sha256; \
    chmod -R a+rX /opt/upscayl

FROM debian:trixie-slim@sha256:faa19aad47c2bab02ff384beff2e98af8a452d6a089015a639b502e123d48979
# Mesa brings the Intel and AMD drivers, plus a CPU driver that CI uses.
RUN apt-get update \
    && apt-get install -y --no-install-recommends libgomp1 libvulkan1 mesa-vulkan-drivers python3 python3-pil \
    && rm -rf /var/lib/apt/lists/*
COPY --from=fetch /opt/upscayl /opt/upscayl
COPY server.py index.html smoke.py /app/
ENV HOME=/tmp PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1
LABEL org.opencontainers.image.source="https://github.com/mitchross/homelab-images" \
      org.opencontainers.image.description="Small web page and API around the Upscayl image upscaling engine"
USER 1000:1000
WORKDIR /app
EXPOSE 8080
CMD ["python3", "/app/server.py"]
