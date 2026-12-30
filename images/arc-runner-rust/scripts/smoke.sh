#!/usr/bin/env bash
# Runs as the runner user with no network: everything CI needs must already be in the image.
set -euo pipefail
for command in cargo rustc rustup sccache cc c++ make cmake pkg-config protoc git docker curl jq; do
  command -v "$command" >/dev/null || { echo "Missing command: $command" >&2; exit 1; }
done
test "$(id -un)" = runner
test -x /home/runner/run.sh && test -d /home/runner/externals
test -f /usr/include/google/protobuf/timestamp.proto
/home/runner/externals/node24/bin/node -e 'require("node:assert").strictEqual(process.platform, "linux")'
docker --version
docker buildx version
rustc --version
cargo clippy --version
cargo fmt --version
sccache --version
protoc --version
cmake --version | head -1
test -w "$(rustup show home)"
work=$(mktemp -d)
trap 'sccache --stop-server >/dev/null 2>&1 || true; rm -r "$work"' EXIT
cd "$work"
printf 'target "default" { context = "." }\n' | docker buildx bake --print -f - | jq -e '.target.default.context == "."' >/dev/null
# Exercise the Linux userspace headers and native linker used by Rust build scripts.
printf '%s\n' '#include <linux/limits.h>' 'int path_limit(void) { return PATH_MAX; }' | cc -x c -c -o limit.o -
printf '%s\n' 'unsafe extern "C" { fn path_limit() -> i32; }' 'fn main() { assert!(unsafe { path_limit() } > 0); }' \
  | rustc -C link-arg=limit.o -o native -
./native
# A repo pinning the baked toolchain must not trigger a download.
printf '[toolchain]\nchannel = "%s"\ncomponents = ["clippy", "rustfmt"]\nprofile = "minimal"\n' \
  "$(rustc --version | cut -d' ' -f2)" > rust-toolchain.toml
cargo new --quiet --vcs none --lib smoke
mv rust-toolchain.toml smoke/
cd smoke
rustup toolchain install
cargo fmt --check
cargo clippy --quiet -- -D warnings
# Bin crates are not cacheable; a lib built twice must hit the cache.
export SCCACHE_DIR=$work/sccache RUSTC_WRAPPER=sccache
sccache --start-server
cargo build --quiet --release
cargo clean --quiet
cargo build --quiet --release
cargo test --quiet --release
sccache --show-stats --stats-format json | jq -e '.stats.cache_hits.counts.Rust >= 1' >/dev/null
echo "arc-runner-rust smoke OK"
