#!/usr/bin/env bash
set -euo pipefail
image=${1:?image required}
run() {
  docker run --rm --user 65532:65532 --read-only --tmpfs /tmp:uid=65532,gid=65532 "$@"
}
# CI has no GPU driver, so only the driver's own library may be missing.
missing="$(run --entrypoint ldd "$image" /app/llama-server | awk '/not found/ { print $1 }')"
[[ -z "$missing" || "$missing" == "libcuda.so.1" ]] || { echo "unexpected missing libraries: $missing"; exit 1; }
# v2.2 loop file, as listed in the upstream release.
run --entrypoint sha256sum "$image" /app/looped-qwen4-loop.gguf \
  | grep -q '^a9388bb7be806a0546b0605c7af93645a4a04b32b22c8593b1c96d9e37136dd0 '
run --entrypoint cat "$image" /app/BUILD.txt
echo ok
