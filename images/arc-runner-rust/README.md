# ARC Rust runner

Use this image as the GitHub Actions runner for Rust repos on actions-runner-controller (ARC).
The image extends the official `actions-runner` image with native build tools and a patched Docker client plugin.

```mermaid
flowchart LR
    GH[GitHub job] --> ARC[ARC scale set] --> Runner[runner container: this image]
    Runner -->|DOCKER_HOST socket| DinD[dind sidecar]
    Runner --> Cache[(sccache backend, optional)]
```

## What is installed

| Component | Purpose |
| --- | --- |
| `ghcr.io/actions/actions-runner` base | Runner, JavaScript action runtime, Docker CLI, git, curl, jq, sudo |
| Buildx | Stable plugin rebuilt with updated Go, networking, archive and telemetry dependencies |
| build-essential, cmake, pkg-config, protoc with the protobuf well-known types | Native crates and build-time proto compilation |
| Rust (rustup, clippy, rustfmt) | The toolchain in `rust-toolchain.toml` of the Rust repos |
| sccache | Rust compile cache. Not turned on by default; set `RUSTC_WRAPPER=sccache` in the job. |

The image supports `linux/amd64` and runs as user `runner` (1001).
Rust lives in `/home/runner/.rustup` and `/home/runner/.cargo`, writable by the runner.
A repo that pins a different toolchain still works: rustup downloads it in that job.
See [Dockerfile](Dockerfile) for exact versions.

## Build and test

Run these commands from the repository root:

```sh
docker build --platform linux/amd64 -t arc-runner-rust:local images/arc-runner-rust
bash images/arc-runner-rust/scripts/test-image.sh arc-runner-rust:local
```

The test runs offline as the runner user with an empty temporary home.
It checks the runner, Node runtime and Docker Buildx Bake.
It links C into Rust using Linux headers and checks a Rust cache hit through sccache.
It does not register with GitHub or talk to a Docker daemon.

## Storage and secrets

None in the image. The ARC scale-set values give the runner its GitHub token, its work volume and the Docker socket.
Deployment lives in `my-apps/development/arc-runners` of mitchross/talos-argocd-proxmox.

## Updates and rollback

Renovate tracks both image digests, Buildx, its pinned Go dependencies, rustup, Rust and sccache.
Compare the upstream Buildx binary with the rebuilt plugin after each update.
Remove the build stage when the upstream plugin includes the fixes.
On a sccache PR (always its own PR), copy the new SHA256 from the release's `sccache-v<version>-x86_64-unknown-linux-musl.tar.gz.sha256` asset into `SCCACHE_SHA256`. The build fails until it matches.
Bump `RUST_VERSION` together with `rust-toolchain.toml` in the Rust repos, or those jobs download their own toolchain.
Every push publishes a `sha-` tag; `main` also moves `ghcr.io/mitchross/arc-runner-rust:<runner-version>` (matching the `actions-runner` base tag in `Dockerfile`) and `ghcr.io/mitchross/arc-runner-rust:main`. Pin the scale set to `<runner-version>@sha256:<digest>`. Roll back by pinning the previous tag and digest.

## Limits

- The runner uses Docker through a separate daemon. The image omits daemon binaries.
- JavaScript actions use the runner's Node binary. Use `actions/setup-node` for project Node, npm and npx.
- The image omits the runner's unused private npm distribution. [npm still bundles the affected tar package](https://github.com/npm/cli/issues/10404).
- Native builds need `linux-libc-dev`. [Ubuntu explains why kernel advisories can match these headers](https://lists.ubuntu.com/archives/kernel-team/2024-February/148886.html).
- Buildx imports a [name generator from the legacy Docker module](https://github.com/docker/buildx/issues/3792#issuecomment-5777615868). Scanners can match daemon advisories against that module.
- One Rust toolchain baked in. Others download per job.
