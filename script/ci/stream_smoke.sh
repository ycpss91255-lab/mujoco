#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/../.."
source script/ci/docker_opts.sh
port="$(python3 -c 'import socket; s=socket.socket(); s.bind(("",0)); print(s.getsockname()[1])')"
suffix="$(python3 -c 'import secrets; print(secrets.token_hex(6))')"
container="mujoco-smoke-$suffix"
image="${STREAM_IMAGE:-mujoco-smoke:$suffix}"
export MJ_WS_AUTH_KEY="smoke-$suffix"
owned_image=0
cleanup() {
  docker logs "$container" 2>/dev/null || true
  docker rm -f "$container" >/dev/null 2>&1 || true
  if [[ "$owned_image" == 1 ]]; then docker image rm "$image" >/dev/null 2>&1 || true; fi
}
trap cleanup EXIT
if [[ -z "${STREAM_IMAGE:-}" ]]; then
  docker_build --label owner=mujoco-codex "${docker_labels[@]}" --build-arg "MUJOCO_REVISION=$(git rev-parse HEAD)" \
    --build-arg TEST_TOOLS_IMAGE=test-tools:v0.43.0-rc9 \
    --target stream --tag "$image" .
  owned_image=1
  bash script/ci/image_revision.sh "$image"
fi
docker run -d --init --name "$container" --label owner=mujoco-codex "${docker_labels[@]}" --network host \
  -e "MJ_WS_PORT=$port" -e MJ_WS_AUTH_KEY "$image"
bash script/ci/wait_idle.sh "$container"
[[ "$(docker exec "$container" pgrep -c -f mjviz || [[ "$?" == 1 ]])" == 0 ]]
docker exec "$container" mj-up stream &
workload=$!
base="http://127.0.0.1:$port"
for ((attempt=0; attempt<60; attempt++)); do
  if ! kill -0 "$workload" 2>/dev/null; then wait "$workload"; exit 1; fi
  if curl -fsS "$base/healthz" >/dev/null 2>&1; then break; fi
  sleep .5
done
curl -fsS "$base/healthz"
docker exec -i "$container" /opt/mujoco-venv/bin/python - "$base" < script/ci/stream_probe.py

bash script/ci/checkout_smoke.sh "$image"
