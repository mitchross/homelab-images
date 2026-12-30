# God's Eye View image

Run [God's Eye View](https://github.com/bilawalsidhu/gods-eye-view), an MIT-licensed 3D globe with live public data.
This image builds upstream's own `Dockerfile` at a pinned release commit. It is not a fork: it adds no code and patches no file.
Upstream has a `Dockerfile` but publishes no image.

```mermaid
flowchart LR
  Ref[SOURCE_REF] --> WF[build-gods-eye-view.yml]
  Up[upstream at SOURCE_REF] -->|upstream Dockerfile, amd64| WF
  WF -->|test read-only as uid 1000| WF
  WF -->|main only| GHCR[ghcr.io/mitchross/gods-eye-view:VERSION]
```

Find deployment manifests in [talos-argocd-proxmox](https://github.com/mitchross/talos-argocd-proxmox/tree/main/my-apps/utility/gods-eye-view).

## Version pin

`SOURCE_REF` holds the full upstream commit, a space, then its release tag. The image tag is the release without the `v`.
The workflow fails if the tag does not point at that commit. It never overwrites a published tag.

## Build and test

Pull requests build and test. A push to `main` also publishes the tested image and writes `tag@digest` to the run summary.

From a checkout of upstream at `SOURCE_REF` and this repository:

```sh
docker buildx build --load --platform linux/amd64 -t gods-eye-view:local /path/to/gods-eye-view
bash scripts/test-gods-eye-view.sh gods-eye-view:local
```

The test uses a read-only root, uid 1000, no capabilities and a 2 GiB limit. It checks the page, the host allowlist and that Provider Settings refuses proxied requests.
It does not call live data feeds or draw the globe.

## Runtime contract

| Setting | Requirement |
| --- | --- |
| User | `1000:1000` |
| Port | `4173`. Probe `/`. |
| Writable paths | `/tmp`, `/app/.gev-cache`, `/app/.gev-logs`, `/app/node_modules/.vite`, `/app/node_modules/.vite-temp`. All disposable. |
| `GEV_ALLOWED_HOSTS` | The hostname you serve it on. Other names get 403, but IP addresses and `localhost` always work, so this is not access control. |
| `GEV_KEY_SETUP_TRUSTED_PEERS` | Set `none` in a cluster, so the pod gateway cannot open Provider Settings. |
| Secrets | None required. Provider keys are optional environment variables. |

## Update

1. Renovate proposes the new release in `SOURCE_REF`.
2. Read upstream's release notes and `SECURITY.md`, then wait for the build and test.
3. After the owner merges, use the digest from the `main` run summary in the talos deployment.

## Known limits

- The app has no login, and it runs on Vite's development server. Keep it on a private network.
- `linux/amd64` only.
- A new GHCR package is private. Make it public, or give the cluster a pull secret, before you deploy.
