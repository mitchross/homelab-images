#!/usr/bin/env bash
set -euo pipefail
image=${1:?image required}
# Same identity as the deployment. No GPU here, so Mesa's CPU driver does the work.
id=$(docker run -d --user 1000:1000 --read-only --network none --cap-drop ALL \
  --security-opt no-new-privileges --tmpfs /tmp:mode=1777 "$image")
trap 'docker logs "$id" | tail -n 40; docker rm -f "$id" > /dev/null' EXIT
docker exec "$id" python3 /app/smoke.py http://127.0.0.1:8080
