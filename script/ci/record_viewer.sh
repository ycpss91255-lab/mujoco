#!/usr/bin/env bash
set -euo pipefail

record_viewer() {
  local url="$1" output="$2" directory
  directory="$(dirname "$output")"
  "${MJ_PYTHON:-python3}" script/ci/record_viewer.py "$url" "$directory"
  "${FFMPEG:-ffmpeg}" -hide_banner -loglevel error -y -sseof -10 -i "$directory/demo.webm" \
    -an -vf 'scale=640:-2,fps=24' -c:v libx264 -crf 23 -pix_fmt yuv420p -movflags +faststart "$output"
}

if [[ -n "${RUNNING_VIEWER_URL:-}" ]]; then
  record_viewer "$RUNNING_VIEWER_URL" "$1"
  exit 0
fi

root="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
source "$root/script/ci/docker_opts.sh"
suffix="$(python3 -c 'import secrets; print(secrets.token_hex(6))')"
read -r sim_port view_port < <(python3 - <<'PY'
import socket
with socket.socket() as sim, socket.socket() as viewer:
    sim.bind(("", 0))
    viewer.bind(("", 0))
    print(sim.getsockname()[1], viewer.getsockname()[1])
PY
)
name="mujoco-demo-$suffix"
image="${VIEWER_IMAGE:-mujoco-viewer-demo:$suffix}"
own_image=0
cleanup() {
  if [[ -n "${sim_pid:-}" ]]; then kill "$sim_pid" 2>/dev/null || true; wait "$sim_pid" || true; fi
  docker rm -f "$name" >/dev/null 2>&1 || true
  if [[ "$own_image" == 1 ]]; then docker image rm "$image" >/dev/null 2>&1 || true; fi
}
trap cleanup EXIT
if [[ -z "${VIEWER_IMAGE:-}" ]]; then
  docker_build --label owner=mujoco-codex "${docker_labels[@]}" --target runtime --tag "$image" "$VIEWER_SRC"
  own_image=1
fi
MJ_WS_PORT="$sim_port" MJ_WS_AUTH_KEY='' MJ_IO_PLUGIN= script/mj-up stream &
sim_pid=$!
docker run -d --name "$name" --label owner=mujoco-codex "${docker_labels[@]}" --network host \
  -e MJ_WS_HOST=127.0.0.1 -e "MJ_WS_PORT=$sim_port" -e MJ_WS_AUTH_KEY= \
  -e "SERVE_PORT=tcp://127.0.0.1:$view_port" "$image"
for ((attempt=0; attempt<60; attempt++)); do
  if curl -fsS "http://127.0.0.1:$sim_port/healthz" >/dev/null 2>&1 \
    && curl -fsS "http://127.0.0.1:$view_port/" >/dev/null 2>&1; then break; fi
  sleep .5
done
curl -fsS "http://127.0.0.1:$sim_port/healthz" >/dev/null
curl -fsS "http://127.0.0.1:$view_port/" >/dev/null
url="${VIEWER_DEMO_URL:-http://127.0.0.1:$view_port/}"
url="${url//\{viewer_port\}/$view_port}"
url="${url//\{sim_port\}/$sim_port}"
record_viewer "$url" "$1"
