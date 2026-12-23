#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")/../.."
source script/ci/docker_opts.sh

image=""
fixture=""
container=""
output=""

cleanup() {
  if [[ -n "$container" ]]; then
    docker rm -f "$container" >/dev/null 2>&1 || true
  fi
  if [[ -n "$image" ]]; then
    docker image rm "$image" >/dev/null 2>&1 || true
  fi
  if [[ -n "$fixture" ]]; then
    docker image rm "$fixture" >/dev/null 2>&1 || true
  fi
  if [[ -n "$output" ]]; then
    rm -rf -- "$output"
  fi
}
trap cleanup EXIT
trap 'exit 130' INT
trap 'exit 143' TERM

check_case() {
  local case_name="$1" uid="$2" gid="$3" base_uid="$4" base_gid="$5" old_home="$6"
  shift 6

  docker_build --label owner=mujoco-52 "${docker_labels[@]}" --target devel-base \
    --build-arg TEST_TOOLS_IMAGE=scratch --tag "$image" "$@" .
  docker run --rm -i --label owner=mujoco-52 "${docker_labels[@]}" --name "$container" --user user \
    --entrypoint /bin/bash "$image" -eu -s -- \
    "$case_name" "$uid" "$gid" "$base_uid" "$base_gid" "$old_home" <<'PROBE'
assert_equal() {
  if [[ "$1" != "$2" ]]; then
    printf '%s: %s: expected %s, got %s\n' "$case_name" "$3" "$2" "$1" >&2
    exit 1
  fi
}

case_name="$1"
assert_equal "$(id -un)" user username
assert_equal "$(id -u)" "$2" UID
assert_equal "$(id -g)" "$3" GID
case " $(id -G) " in
  *' 0 '*) printf '%s: unexpected root group\n' "$case_name" >&2; exit 1 ;;
esac
if [[ "$5" != 0 ]] && ! grep -qw "$5" <<< "$(id -G)"; then
  printf '%s: missing upstream GID %s in %s\n' "$case_name" "$5" "$(id -G)" >&2
  exit 1
fi
assert_equal "$(cat /etc/mujoco/base-uid)" "$4" 'probed UID'
assert_equal "$(cat /etc/mujoco/base-gid)" "$5" 'probed GID'
assert_equal "$HOME" /home/user HOME
assert_equal "$(stat -c %u:%g "$HOME")" "$2:$3" 'home ownership'
for file in .bashrc .profile .bash_logout; do
  if ! cmp -s "/etc/skel/$file" "$HOME/$file"; then
    printf '%s: expected /home/user/%s to match /etc/skel/%s\n' "$case_name" "$file" "$file" >&2
    exit 1
  fi
  assert_equal "$(stat -c %u:%g "$HOME/$file")" "$2:$3" "$file ownership"
done
if [[ -n "$6" ]]; then
  assert_equal "$(sudo -n test ! -e "$6" && echo absent)" absent "$6"
fi
if [[ "$case_name" == collision ]]; then
  assert_equal "$(cat "$HOME/inherited-file")" preserved 'upstream home content'
fi
assert_equal "$(sudo -n id -u)" 0 'passwordless sudo'
printf '%s passed (UID=%s GID=%s groups=%s upstream=%s:%s)\n' "$case_name" "$2" "$3" "$(id -G)" "$4" "$5"
PROBE
  docker image rm "$image"
}

identity_cases() {
  local run_id="$$-${RANDOM}"
  image="mujoco-52:uid-matrix-${run_id}"
  fixture="${image}-upstream"
  container="mujoco-52-uid-matrix-${run_id}"

  check_case default 1000 1000 0 0 /home/ubuntu
  check_case custom 23453 23454 0 0 '' \
    --build-arg USER_UID=23453 --build-arg USER_GID=23454

  docker_build --label owner=mujoco-52 "${docker_labels[@]}" --tag "$fixture" - <<'FIXTURE'
FROM osrf/ros:jazzy-desktop-full
RUN groupadd -g 23452 upstream && \
    useradd -m -s /bin/bash -u 23451 -g upstream upstream
USER upstream
RUN printf 'preserved\n' > /home/upstream/inherited-file
FIXTURE

  check_case collision 23451 1000 23451 23452 /home/upstream \
    --build-arg "BASE_IMAGE=${fixture}" --build-arg USER_UID=23451 --build-arg USER_GID=1000
}

workload_case() {
  local uid="$1" gid="$2" suffix owner
  output="$(mktemp -d)"
  suffix="${output##*.}"
  container="mujoco-uid-${uid}-${gid}-${suffix,,}"
  image="mujoco-uid-test:$container"
  chmod 1777 "$output"

  local tools_image="${TEST_TOOLS_IMAGE:-ghcr.io/ycpss91255-lab/test-tools:v0.43.0-rc9}"
  docker_build --target devel-test --tag "$image" --label owner=mujoco-51 "${docker_labels[@]}" \
    --build-arg "TEST_TOOLS_IMAGE=$tools_image" --build-arg USER_NAME=demo \
    --build-arg "USER_UID=$uid" --build-arg "USER_GID=$gid" .

  docker run --rm --init --name "$container" --label owner=mujoco-51 "${docker_labels[@]}" \
    --mount "type=bind,source=$PWD,target=/checkout,readonly" \
    --mount "type=bind,source=$output,target=/output" \
    --env GIT_CONFIG_COUNT=1 --env GIT_CONFIG_KEY_0=safe.directory --env GIT_CONFIG_VALUE_0=/checkout \
    --workdir /checkout --env PYTHONDONTWRITEBYTECODE=1 --env PYTEST_ADDOPTS='-p no:cacheprovider' \
    "$image" bash -euxo pipefail -c '
      [[ "$(id -un)" == demo && "$(id -u):$(id -g)" == "$1:$2" ]]
      [[ "$HOME" == /home/demo && -w "$HOME" ]]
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
}

if [[ "$#" == 0 ]]; then
  identity_cases
elif [[ "$#" == 2 && "$1" =~ ^[1-9][0-9]*$ && "$2" =~ ^[1-9][0-9]*$ ]]; then
  workload_case "$1" "$2"
else
  printf 'Usage: %s [UID GID]\n' "$0" >&2
  exit 2
fi
