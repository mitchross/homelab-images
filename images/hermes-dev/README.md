# Hermes agent image

Use this image to run Hermes Agent in your Kubernetes cluster with the coding agents and cluster CLIs its skills call.
The image contains tools. The `/opt/data` volume contains config, sessions, skills, memories and provider logins.
Add a program Hermes needs again to the Dockerfile. A tool installed on the volume exists only in the volume backup.

```mermaid
flowchart LR
    subgraph Clients["Thin Clients"]
        Desktop["Hermes Desktop (Mac / CachyOS)"]
        Mobile["Conduit Mobile (VPN)"]
    end

    subgraph Pod["hermes-dev Container"]
        Dash["Dashboard :9119"] --> Gateway["Hermes Gateway (default + codex-reviewer + Qwen Lab)"]
        Gateway --> CLIs["claude -p · codex exec · agy -p · kubectl / talosctl / omnictl / hubble"]
    end

    subgraph Cluster["Cluster Services"]
        Data[("/opt/data PVC")]
        Hindsight[("Hindsight DB")]
        VLLM["vLLM (local Qwen4)"]
        Secrets["1Password -> ESO"]
    end

    subgraph Peers["Tier 2 LAN Peer Spokes (:8642)"]
        Mac["Mac Peer (Xcode / iOS)"]
        Cachy["CachyOS Peer (Linux / ROCm)"]
    end

    Desktop & Mobile --> HTTPS["HTTPS Gateway"] --> Dash
    Gateway <--> Data
    Gateway <--> Hindsight
    Gateway --> VLLM
    Secrets --> Gateway
    Gateway <-->|"Bearer key over :8642"| Mac & Cachy
```

## What is installed

| Component | Purpose |
| --- | --- |
| Official Hermes Agent base | Gateway, dashboard, s6 supervision, Node 26, Python |
| Claude Code, Codex, Antigravity CLI (`agy`) | Coding agents that Hermes drives through its `claude-code`, `codex`, and `antigravity-cli` skills |
| kubectl, helm, kustomize, omnictl, talosctl, hubble, GitHub CLI, git, tmux, jq, ssh | Cluster and Omni checks, chart and overlay rendering for GitOps pull requests, network flows (`hubble observe --server hubble-relay.kube-system.svc:80`), pull requests, interactive agent sessions |
| aiortc venv at `/opt/conduit-watch-audio` | Apple Watch live voice for the Conduit plugin. Point `CONDUIT_WATCH_AUDIO_ENV` at it. Keep `AIORTC_VERSION` equal to the plugin's pin, or the plugin treats the venv as stale |
| Rust (rustup, clippy, rustfmt), Go, bun, build-essential, pkg-config, OpenSSL headers, protoc with the protobuf well-known types, pytest | Build and test the owner's Rust, Go, Node and Python repos; Node and Python come with the base |

The image supports `linux/amd64`. The container starts as root; s6-overlay drops the gateway and dashboard to user `hermes` (10000:10000).
Claude auto-updates are disabled. Update the CLIs through a new image build.
See [Dockerfile](Dockerfile) for exact versions.

## Build and test

Run these commands from the repository root:

```sh
docker build --platform linux/amd64 -t hermes-dev:local images/hermes-dev
bash scripts/test-hermes.sh hermes-dev:local
```

The test runs the smoke script as the `hermes` user with an empty data volume, then boots the container once and checks the Hermes version.
It does not test provider logins or cluster permissions.

The recall regression uses the installed Hermes initialization and memory manager with a delayed fake provider.
It checks that current-turn recall survives the configured bound, while the default still limits waiting.

## Automatic recall timeout bridge

Upstream initializes `MemoryManager` without its existing timeout argument ([#104405](https://github.com/NousResearch/hermes-agent/issues/104405)).
The build applies one guarded constructor change, exposing `memory.external_prefetch_timeout` in seconds.
Unset or invalid values keep the upstream eight-second default.
The Hindsight plugin still needs `recall_sync: true` for first-turn recall.
The deployment owns both settings.

The patch adds a comment to `uv.lock` to invalidate PM's cached source snapshot on existing volumes.
Dependency versions and memory data stay intact.
A changed upstream initialization stops the image build for review.
Remove this bridge and its lock marker when upstream ships equivalent configuration.

## Storage and secrets

| Need | Where |
| --- | --- |
| `/opt/data` | Persistent volume. Everything Hermes writes lives here. |
| `CLAUDE_CODE_OAUTH_TOKEN` | Environment. From `claude setup-token` on a workstation, stored in 1Password. Gives `claude -p` your Claude subscription. |
| Codex login | Run `codex login --device-auth` once inside the container. The login stays in `/opt/data/.codex`. |
| Antigravity CLI login | Run `agy` once inside the container and complete the printed Google sign-in URL. State stays in `/opt/data/.gemini` (symlinked into `$HOME/.gemini`). |
| Peer spoke keys | `HERMES_PEER_MAC_KEY` and `HERMES_PEER_CACHY_KEY` in the environment (via ESO) for `hermes peer` handoffs to Mac and CachyOS spokes. |
| Dashboard login | `HERMES_DASHBOARD_BASIC_AUTH_USERNAME`, `_PASSWORD`, `_SECRET` in the environment. |
| Model | `OPENAI_BASE_URL` style custom endpoint or `config.yaml` on the volume. |

Deployment manifests live in `my-apps/development/hermes` of mitchross/talos-argocd-proxmox.

## Updates and rollback

Renovate opens pull requests for the base image digest, the npm CLIs, `gh`, Go and the Rust toolchain. A weekly workflow (`.github/workflows/bump-agy.yml`) opens pull requests for Antigravity CLI (`agy`) from its official release manifest. The build checks every download against the release's published checksums.
`omnictl`, `talosctl` and `kubectl` arrive as one "cluster CLIs" PR. Merge it only after the Omni server, Talos and Kubernetes run those versions.
Every push to `main` publishes `ghcr.io/mitchross/hermes-dev:<hermes-version>` (matching the `FROM` base tag in `Dockerfile`), `ghcr.io/mitchross/hermes-dev:main`, and a `sha-` tag. Pin the deployment to `<hermes-version>@sha256:<digest>`. Roll back by pinning the previous tag and digest.

## Limits

- No Docker or image builds, no Android SDK, no Xcode. Native iOS and Expo builds delegate to the Mac peer spoke over `:8642`.
- No Pi, no browser. This image supports Hermes-driven automation.
- `kubectl`, `omnictl` and `talosctl` have no credentials in the image. The cluster deployment mounts a read-only kubeconfig and an Omni service-account key.
