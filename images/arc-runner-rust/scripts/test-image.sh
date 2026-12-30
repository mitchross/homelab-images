#!/usr/bin/env bash
set -euo pipefail
image=${1:?image required}
# The runner user, no network, like a job that must not download tools.
docker run --rm --network none --tmpfs /tmp/runner-home:uid=1001,gid=1001,mode=700 \
  --env HOME=/tmp/runner-home --env RUSTUP_HOME=/home/runner/.rustup --env CARGO_HOME=/home/runner/.cargo \
  --entrypoint /usr/local/bin/arc-runner-rust-smoke "$image"
# ARC's init container copies the runner externals out of this image.
docker run --rm --network none --entrypoint /usr/bin/test "$image" -x /home/runner/externals/node24_alpine/bin/node
docker run --rm --network none --entrypoint /home/runner/bin/Runner.Listener "$image" --version
