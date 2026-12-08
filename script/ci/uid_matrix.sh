#!/usr/bin/env bash
set -euo pipefail
if [[ "$#" != 2 || ! "$1" =~ ^[1-9][0-9]*$ || ! "$2" =~ ^[1-9][0-9]*$ ]]; then
  printf 'Usage: %s UID GID\n' "$0" >&2
  exit 2
fi
uid="$1"
gid="$2"
cd "$(dirname "${BASH_SOURCE[0]}")/../.."
output="$(mktemp -d)"
suffix="${output##*.}"
container="mujoco-uid-${uid}-${gid}-${suffix,,}"
image="mujoco-uid-test:$container"
cleanup() {
  docker rm -f "$container" >/dev/null 2>&1 || true
  docker image rm "$image" >/dev/null 2>&1 || true
  rm -rf -- "$output"
}
trap cleanup EXIT
trap 'exit 130' INT
trap 'exit 143' TERM
chmod 1777 "$output"

tools_image="${TEST_TOOLS_IMAGE:-ghcr.io/ycpss91255-lab/test-tools:v0.43.0-rc9}"
docker build --target devel-test --tag "$image" --label owner=mujoco-73 \
  --build-arg "TEST_TOOLS_IMAGE=$tools_image" --build-arg USER_NAME=uidcheck \
  --build-arg "USER_UID=$uid" --build-arg "USER_GID=$gid" .

docker run --rm --init --name "$container" --label owner=mujoco-73 \
  --mount "type=bind,source=$PWD,target=/checkout,readonly" \
  --mount "type=bind,source=$output,target=/output" \
  --workdir /checkout --env PYTHONDONTWRITEBYTECODE=1 --env PYTEST_ADDOPTS='-p no:cacheprovider' \
  "$image" bash -euxo pipefail -c '
    [[ "$(id -un)" == uidcheck && "$(id -u):$(id -g)" == "$1:$2" ]]
    [[ "$HOME" == /home/uidcheck && -w "$HOME" ]]
    sudo -n true
    workspace="$(mktemp -d)"
    trap "rm -rf -- \"\$workspace\"" EXIT
    printf "WS_PATH=%s\n" "$workspace" > "$workspace/.env.generated"
    FILE_PATH="$workspace" bash script/init_mujoco_dirs.sh --quiet
    for directory in /etc/mujoco "$workspace/ros/log"; do
      probe="$(mktemp "$directory/.uid-matrix.XXXXXXXX")"
      printf "%s:%s\n" "$1" "$2" > "$probe"
      rm -- "$probe"
    done
    mj-up headless --steps 10
    bash script/ci/unit.sh
    printf "directory writes, headless simulation, and unit tests passed\n" > /output/result
  ' uid-matrix "$uid" "$gid"

owner="$(stat -c '%u:%g' "$output/result")"
printf 'UID:GID %s:%s, bind-mounted result owned by %s: ' "$uid" "$gid" "$owner"
cat "$output/result"
[[ "$owner" == "$uid:$gid" ]]
