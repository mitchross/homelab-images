#!/usr/bin/env bash
set -euo pipefail
image=${1:?image required}
docker run --rm "$image" --version 2>&1 | grep -E '^smartctl_exporter, version [0-9]+\.[0-9]+\.[0-9]+-pr[0-9]+ '
docker run --rm --entrypoint smartctl "$image" --version | head -1
# Runtime user, read-only root, empty home, no devices: the exporter must still serve /metrics.
id=$(docker run -d --read-only --tmpfs /tmp -e HOME=/tmp -p 127.0.0.1::9633 "$image")
trap 'docker rm -f "$id" >/dev/null' EXIT
port=$(docker port "$id" 9633/tcp | sed 's/.*://')
for _ in $(seq 1 20); do
  curl -fsS -o /dev/null "http://127.0.0.1:$port/metrics" 2>/dev/null && break
  sleep 1
done
curl -fsS "http://127.0.0.1:$port/metrics" | grep '^smartctl_exporter_build_info'
