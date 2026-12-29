# Looped Qwen4 llama.cpp image

Run Qwen4-35B-A3B with one, two or three passes through its middle layers.
Stock llama.cpp cannot do this. This image repackages the patched `llama-server` from
[internet-projects/looped-qwen4](https://github.com/internet-projects/looped-qwen4) and its v2.2 loop file.

```mermaid
flowchart LR
  Zip[Upstream release zip, pinned by SHA-256] --> WF[build-llama-cpp-looped.yml]
  WF -->|test as UID 65532| WF
  WF -->|main only| GHCR[ghcr.io/mitchross/llama-cpp-looped]
```

Find deployment manifests in [talos-argocd-proxmox](https://github.com/mitchross/talos-argocd-proxmox/tree/main/my-apps/ai).

## Build and test

```sh
docker build --platform linux/amd64 -t llama-cpp-looped:local images/llama-cpp-looped
bash scripts/test-llama-cpp-looped.sh llama-cpp-looped:local
```

Pull requests build and test. A push to `main` publishes the image.

## Run

The model is not in the image. Mount a Qwen4-35B-A3B GGUF and add:

```text
--model /models/<file>.gguf --loop-file /app/looped-qwen4-loop.gguf --loop 3 --jinja
```

`--loop 1` is the plain model. The log prints `qwen4exp loop: 3 passes` when the loop is on.

| Setting | Requirement |
| --- | --- |
| User | UID/GID 65532 |
| Storage | Mount models read-only at `/models`. Mount an empty volume at `/tmp` if the root is read-only. |
| Secrets | None |
| GPU | NVIDIA driver with CUDA 12 support and the NVIDIA container runtime |
| Port | 8080, `GET /health` |

## Update

Change `LOOPED_RELEASE` and `LOOPED_SHA256` together in the Dockerfile.
Update the loop file hash in `scripts/test-llama-cpp-looped.sh` if it changed.

## Known limits

- `linux/amd64` only. The binary is built upstream, not from source here.
- CI has no GPU. It checks libraries and the loop file, not inference.
- Three passes run at a little over half the speed of the plain model.
