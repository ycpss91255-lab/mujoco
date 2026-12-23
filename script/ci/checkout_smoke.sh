#!/usr/bin/env bash
# Exercise Compose and the sidecar lifecycle without relying on a viewer release.
set -euo pipefail
root="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
source "$root/script/ci/docker_opts.sh"
image="${1:?stream image required}"
work="$(mktemp -d)"
suffix="${work##*.}"
viewer="mujoco-checkout-viewer:${suffix,,}"
checkouts=()
tags=()
cleanup() {
  local checkout tag
  for checkout in "${checkouts[@]}"; do
    (cd "$checkout" && bash script/stop.sh) || true
  done
  for tag in "${tags[@]}" "$viewer"; do
    docker image rm "$tag" >/dev/null 2>&1 || true
  done
  rm -rf -- "$work"
}
trap cleanup EXIT

docker_build --label owner=mujoco-checkout-smoke "${docker_labels[@]}" --build-arg "STREAM_IMAGE=$image" --tag "$viewer" - <<'DOCKER'
ARG STREAM_IMAGE
FROM ${STREAM_IMAGE}
ENTRYPOINT []
CMD ["bash", "-ec", "exec python3 -m http.server \"$SERVE_PORT\" --bind 127.0.0.1 --directory /opt/mujoco"]
DOCKER
read -r ws_a serve_a ws_b serve_b < <(python3 - <<'PY'
import socket
from contextlib import ExitStack

with ExitStack() as stack:
    sockets = [stack.enter_context(socket.socket()) for _ in range(4)]
    for sock in sockets:
        sock.bind(("127.0.0.1", 0))
    print(*(sock.getsockname()[1] for sock in sockets))
PY
)
export MJ_VIEWER_IMAGE="$viewer"
prepare_checkout() {
  local name="$1" ws="$2" serve="$3" checkout="$work/$1/mujoco"
  git clone --quiet --shared "$root" "$checkout"
  checkouts+=("$checkout")
  (
    cd "$checkout"
    cp setup.mujoco_sample.toml setup.local.toml
    ./script/checkout_identity.sh isolate
    ./script/setup.sh apply
    printf 'MJ_MODEL=pendulum/pendulum.xml\n' >> .env.local
    printf 'stream:\n  ports:\n    ws: %s\n    serve: %s\n' "$ws" "$serve" > config/host.yaml
  )
  local hub image_name
  hub="$(sed -n 's/^DOCKER_HUB_USER=//p' "$checkout/.env.generated")"
  image_name="$(sed -n 's/^IMAGE_NAME=//p' "$checkout/.env.generated")"
  tags+=("$hub/$image_name:stream")
  docker tag "$image" "${tags[-1]}"

  if [[ "$name" == first ]]; then
    if (cd "$checkout" && bash script/run.sh -t stream -d) > "$work/missing-bind.log" 2>&1; then
      printf 'Stream started with a missing model bind\n' >&2
      return 1
    fi
    grep -F "mkdir -p $checkout/sim_asset" "$work/missing-bind.log"
    [[ "$(stat -c %u "$checkout/ros/log")" == "$(id -u)" ]]
  fi
  mkdir "$checkout/sim_asset"
  cp -R "$checkout/example/models/pendulum" "$checkout/sim_asset/"
  (cd "$checkout" && bash script/run.sh -t stream -d)
}

wait_for_url() {
  local url="$1"
  for ((attempt=0; attempt<60; attempt++)); do
    if curl -fsS "$url" >/dev/null 2>&1; then return 0; fi
    sleep .25
  done
  curl -fsS "$url"
}

stream_id() {
  (cd "$1" && docker compose --env-file .env.generated ps -q stream)
}

prepare_checkout first "$ws_a" "$serve_a"
prepare_checkout second "$ws_b" "$serve_b"
[[ "${tags[0]}" != "${tags[1]}" ]]
first="$(stream_id "${checkouts[0]}")"
second="$(stream_id "${checkouts[1]}")"
[[ -n "$first" && -n "$second" && "$first" != "$second" ]]
[[ "$(docker exec "$first" pgrep -c -f mjviz || [[ "$?" == 1 ]])" == 0 ]]
docker exec -d "$first" mj-up stream
wait_for_url "http://127.0.0.1:$ws_a/healthz"
wait_for_url "http://127.0.0.1:$serve_a/"
wait_for_url "http://127.0.0.1:$serve_b/"

(cd "${checkouts[0]}" && bash script/stop.sh)
[[ -z "$(stream_id "${checkouts[0]}")" ]]
if curl -fsS "http://127.0.0.1:$serve_a/" >/dev/null 2>&1; then
  printf 'First checkout viewer survived stop\n' >&2
  exit 1
fi
[[ "$(stream_id "${checkouts[1]}")" == "$second" ]]
wait_for_url "http://127.0.0.1:$serve_b/"
printf 'Stopping one checkout removed its viewer and left the second checkout running\n'
