# smartctl-exporter

`ghcr.io/mitchross/smartctl-exporter`: upstream [smartctl_exporter](https://github.com/prometheus-community/smartctl_exporter)
at a pinned release, with one upstream fix that is not merged yet.
The deployment lives in [talos-argocd-proxmox](https://github.com/mitchross/talos-argocd-proxmox/tree/main/host-monitoring).

The pinned upstream release emits SCSI verify and endurance metrics that it does not register.
When a drive reports those counters, as the SAS drives on the NAS do, every `/metrics` scrape returns HTTP 500.
[Upstream PR 397](https://github.com/prometheus-community/smartctl_exporter/pull/397) adds the missing
descriptors. `scsi-descriptors.patch` is that commit.

```mermaid
flowchart LR
  Src[Upstream source at the release commit] --> Patch[scsi-descriptors.patch] --> Bin[smartctl_exporter binary]
  Base[Upstream release image: smartmontools, user, entrypoint] --> Img[This image]
  Bin --> Img
```

## Build and test

Run these commands from the repository root:

```sh
docker build --platform linux/amd64 -t smartctl-exporter:local images/smartctl-exporter
bash scripts/test-smartctl-exporter.sh smartctl-exporter:local
```

The build applies the patch and runs the upstream unit tests, which include the test that the patch adds.
The script checks the version string and `smartctl`, then starts the exporter as the image user with a
read-only root and no devices, and expects `/metrics` to answer.

The workflow builds and tests before publishing an immutable `sha-<commit>-<run>-<attempt>` tag.
On `main` it also moves `<release>-<patch id>` (from the `ARG` lines in `Dockerfile`) and `main`.
Copy the published `<release>-<patch id>@sha256:<digest>` from the job summary for deployment review.

## Runtime contract

Same as the upstream image; only `/bin/smartctl_exporter` differs.

| Setting | Requirement |
| --- | --- |
| User | `nobody` by default. SMART ioctls need root: run as `0:0`, privileged, with the host `/dev` mounted. |
| Storage | None. The root filesystem can be read-only. |
| Secrets | None. |
| Port | 9633 unless `--web.listen-address` says otherwise. |

## Update

1. When upstream releases a version that contains the fix, switch the deployment back to the upstream image and delete this image.
2. `git` in the build stage is pinned to an Alpine package version; update it with the Go base image.
3. Renovate proposes the upstream release image in the final `FROM` line. Treat that pull request as the signal for step 1. Do not merge it alone: the source commit would no longer match the runtime image.
4. If a newer release still lacks the fix, update `SMARTCTL_EXPORTER_VERSION`, `UPSTREAM_COMMIT` and the final `FROM` line together. The build fails if the patch no longer applies.

## Limits

- Linux amd64 only.
- CI has no SAS drives. The patch's unit test covers the descriptors; a real scrape was checked by hand on a host with 12 drives.
- The version string ends in the patch id, so dashboards that match the upstream version exactly need a prefix match.
