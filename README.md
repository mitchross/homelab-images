# Homelab images

Container images for mitchross's homelab. Each image has its own README.

| Image | README |
| --- | --- |
| Hermes agent with coding agents and cluster CLIs | [Build, test, storage, updates](images/hermes-dev/README.md) |
| `ghcr.io/mitchross/wyze-lake`: native Cam Pan v4 video to RTSP | [images/wyze-lake](images/wyze-lake/README.md) |
| `ghcr.io/mitchross/strata`: Strata LLM server, CUDA sm_86 | [images/strata](images/strata/README.md) |
| `ghcr.io/mitchross/llama-cpp`: mainline llama.cpp server, CUDA sm_86 | [images/llama-cpp](images/llama-cpp/README.md) |
| `ghcr.io/mitchross/llama-cpp-looped`: patched llama.cpp server for looped Qwen4 | [images/llama-cpp-looped](images/llama-cpp-looped/README.md) |
| `ghcr.io/mitchross/fio`: pinned fio storage benchmark with jq | [images/fio](images/fio/README.md) |
| `ghcr.io/mitchross/arc-runner-rust`: ARC GitHub Actions runner with Rust, sccache and protoc | [images/arc-runner-rust](images/arc-runner-rust/README.md) |
| `ghcr.io/mitchross/artex`: upstream ARTEX security agent platform at a pinned release | [images/artex](images/artex/README.md) |
| `ghcr.io/mitchross/gods-eye-view`: upstream God's Eye View globe at a pinned release | [images/gods-eye-view](images/gods-eye-view/README.md) |
| `ghcr.io/mitchross/upscayl-web`: web page around the Upscayl image upscaler | [images/upscayl-web](images/upscayl-web/README.md) |
| `ghcr.io/mitchross/smartctl-exporter`: upstream smartctl_exporter with the SCSI descriptor fix | [images/smartctl-exporter](images/smartctl-exporter/README.md) |

| Folder | Holds |
| --- | --- |
| `images/<name>/` | Dockerfile, config, and README for one image |
| `scripts/` | Image tests |

Deployment docs live in [talos-argocd-proxmox](https://github.com/mitchross/talos-argocd-proxmox/tree/main/docs). Each image README links to its guide.
