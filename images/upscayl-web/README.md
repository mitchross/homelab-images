# upscayl-web

`ghcr.io/mitchross/upscayl-web`: a small web page and API around the [Upscayl](https://github.com/upscayl/upscayl) engine.
Upscayl itself is a desktop app with no server version. This image runs its command-line engine, `upscayl-bin`, on a Vulkan GPU.
Deployment manifests live in [talos-argocd-proxmox](https://github.com/mitchross/talos-argocd-proxmox/tree/main/docs).

```mermaid
flowchart LR
  B[Browser] -->|upload| S[server.py] -->|one job at a time| E[upscayl-bin] --> G[Vulkan GPU]
  E -->|result file| S -->|download| B
```

## Build and test

Run these commands from the repository root:

```sh
docker build --platform linux/amd64 -t upscayl-web:local images/upscayl-web
bash scripts/test-upscayl-web.sh upscayl-web:local
```

The test runs as UID 1000 with a read-only root filesystem and no network.
It upscales a small image with every model on Mesa's CPU driver, then checks that bad uploads are refused.

The workflow tests before it publishes. On `main` it moves the `VERSION` tag and `main`.
Copy the published `<version>@sha256:<digest>` from the job summary for deployment review.

## Runtime contract

| Setting | Requirement |
| --- | --- |
| User | UID/GID 1000. It needs read and write access to `/dev/dri/renderD*`. |
| Port | 8080. Health check: `GET /healthz`. |
| Storage | A writable `/tmp`. Results are deleted 30 minutes after they finish. |
| Secrets | None. There is no login, so keep it on a private network. |
| Replicas | One. Jobs live in memory, and a restart drops them. |

## API

| Request | Result |
| --- | --- |
| `GET /api/models` | Model list |
| `POST /api/jobs?model=upscayl-standard-4x&scale=4&format=png` with the image as the body | `{"id": "..."}` |
| `GET /api/jobs/<id>` | State, progress and any error |
| `GET /api/jobs/<id>/result` | The finished image |

## Update

Bump `VERSION` with every change. Renovate updates the base image digest.
Update these by hand:

- Engine: `ENGINE_RELEASE` and `ENGINE_SHA256` in `Dockerfile`, from the [engine releases](https://github.com/upscayl/upscayl-ncnn/releases).
- Models: `MODELS_TAG` in `Dockerfile` and the hashes in `models.sha256`.

## Limits

- Linux amd64 only. Uploads: PNG, JPEG or WebP, up to 50 MB. Results: up to 100 megapixels.
- One job runs and four can wait.
- Without a GPU it falls back to the CPU, which is very slow.

## Licences

The engine is AGPL-3.0, unmodified, from [upscayl-ncnn](https://github.com/upscayl/upscayl-ncnn). Its licence is in the image at `/opt/upscayl/LICENSE`.
The models come from the [Upscayl repository](https://github.com/upscayl/upscayl) (AGPL-3.0):

- `digital-art-4x` is [Real-ESRGAN](https://github.com/xinntao/Real-ESRGAN) x4plus anime by Xintao Wang and others, BSD-3-Clause.
- `hfa2k-4x` is [4xHFA2k](https://openmodeldb.info/models/4x-HFA2k) by Philip Hofmann, CC BY 4.0, converted to NCNN by Upscayl.

Upscayl's UltraSharp and UltraMix models are left out because their licence is non-commercial.
