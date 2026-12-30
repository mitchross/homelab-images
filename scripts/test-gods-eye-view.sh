#!/usr/bin/env bash
set -euo pipefail
image=${1:?image required}
host=gods-eye-view.example.test
# Same identity, read-only root and writable paths as the deployment.
own=uid=1000,gid=1000,mode=0755
id=$(docker run -d --user 1000:1000 --read-only --cap-drop ALL --security-opt no-new-privileges --memory 2g \
  --tmpfs /tmp:mode=1777 --tmpfs "/home/node:$own" --tmpfs "/app/.gev-cache:$own" --tmpfs "/app/.gev-logs:$own" \
  --tmpfs "/app/node_modules/.vite:$own" --tmpfs "/app/node_modules/.vite-temp:$own" \
  -e "GEV_ALLOWED_HOSTS=$host" -e GEV_KEY_SETUP_TRUSTED_PEERS=none -e OPENSKY_AUTH_MODE=anon \
  -p 127.0.0.1:4173:4173 "$image")
trap 'docker logs "$id" 2>&1 | tail -n 40; docker rm -f "$id" > /dev/null' EXIT
url=http://127.0.0.1:4173
for _ in $(seq 1 60); do curl -fs -o /dev/null "$url/" && break; sleep 2; done

expect() { # expect <status> <path> [curl args...]
  local want=$1 path=$2 got; shift 2
  got=$(curl -s -m 60 -o /tmp/gev-body -w '%{http_code}' "$@" "$url$path")
  [[ "$got" == "$want" ]] || { echo "$path: got $got, want $want"; exit 1; }
  echo "ok $want $path $*"
}
proxied=(-H "Host: $host" -H 'X-Forwarded-For: 192.0.2.10' -H 'X-Forwarded-Proto: https' -H 'Sec-Fetch-Site: same-origin')
expect 200 / "${proxied[@]}"
grep -q '/src/main.js' /tmp/gev-body
expect 200 /src/main.js "${proxied[@]}"
expect 200 /api/rail/feeds "${proxied[@]}"
expect 403 /api/setup/status "${proxied[@]}"
expect 403 / -H 'Host: other.example.test'
[[ "$(docker inspect -f '{{.State.Running}} {{.RestartCount}}' "$id")" == 'true 0' ]]
