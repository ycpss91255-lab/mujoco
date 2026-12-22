#!/usr/bin/env bats

setup() {
  REPO="${MUJOCO_TEST_ROOT:-$(cd "$BATS_TEST_DIRNAME/../../.." && pwd)}"
  export FILE_PATH="$BATS_TEST_TMPDIR"
  export USER_NAME=demo IMAGE_NAME=mujoco DOCKER_HUB_USER=local PROJECT_NAME=local-mujoco-side
  export POST_RUN_DRYRUN=1
  mkdir "$FILE_PATH/config"
}

@test "detached stream launches pinned viewer with defaults and project suffix" {
  run bash "$REPO/script/hooks/post/run.sh" -t stream -d
  [ "$status" -eq 0 ]
  [[ "$output" == *'docker pull ghcr.io/ycpss91255-lab/mujoco_web_viewer:0.1.0-rc2'$'\n'* ]]
  [[ "$output" == *'docker run --rm -d --name demo-mujoco-mjv-side --network=host'* ]]
  [[ "$output" == *"com.docker.compose.project=local-mujoco-side"* ]]
  [[ "$output" == *'-e MJ_WS_HOST=127.0.0.1 -e MJ_WS_PORT=9010 -e SERVE_PORT=5174'* ]]
}

@test "viewer skips foreground, headless, command arguments and opt out" {
  for args in '-t stream' '-t headless -d' '-t headless -- -t stream -d'; do
    read -ra argv <<< "$args"
    run bash "$REPO/script/hooks/post/run.sh" "${argv[@]}"
    [ "$status" -eq 0 ]
    [ -z "$output" ]
  done
  export MJ_SKIP_STREAM_POST_RUN=1
  run bash "$REPO/script/hooks/post/run.sh" -t stream -d
  [ "$status" -eq 0 ]
  [ -z "$output" ]
}

@test "docker receives host settings, read-only mount and viewer override" {
  unset POST_RUN_DRYRUN
  export MJ_VIEWER_IMAGE=mujoco-viewer:test PATH="$BATS_TEST_TMPDIR:$PATH"
  export DOCKER_LOG="$BATS_TEST_TMPDIR/docker.log" STREAM_ENV="$BATS_TEST_TMPDIR/copied"
  export MJ_WS_PORT=19011
  cat > "$BATS_TEST_TMPDIR/docker" <<'STUB'
#!/usr/bin/env bash
printf '%s ' "$@" >> "$DOCKER_LOG"
printf '\n' >> "$DOCKER_LOG"
case "$1 $2" in
  "ps --quiet") echo compose-stream-id ;;
  "exec compose-stream-id") test "${*:3}" = "printenv MJ_WS_PORT" && echo "$MJ_WS_PORT" ;;
  "image inspect") exit 1 ;;
  cp*) [[ "$3" != */stream.env ]] || cp "$2" "$STREAM_ENV" ;;
esac
STUB
  chmod +x "$BATS_TEST_TMPDIR/docker"
  cat > "$FILE_PATH/config/host.yaml" <<'YAML'
network:
  public_ip: "demo.example.org"
stream:
  ports:
    ws: 19010
    serve: 15174
  rate_hz: 42
  auth_key: demo-key
YAML
  run bash "$REPO/script/hooks/post/run.sh" --target stream --detach
  [ "$status" -eq 0 ]
  grep -Fx 'MJ_WS_PORT=19010' "$STREAM_ENV"
  grep -Fx 'MJ_WS_RATE_HZ=42' "$STREAM_ENV"
  grep -F "cp $FILE_PATH/config/host.yaml compose-stream-id:/etc/host.yaml" "$DOCKER_LOG"
  grep -F "$FILE_PATH/config/host.yaml:/etc/host.yaml:ro" "$DOCKER_LOG"
  grep -F 'MJ_WS_HOST=demo.example.org -e MJ_WS_PORT=19011 -e SERVE_PORT=15174 -e MJ_WS_AUTH_KEY=demo-key mujoco-viewer:test' "$DOCKER_LOG"
}

@test "equals-form stream target launches the detached viewer" {
  run bash "$REPO/script/hooks/post/run.sh" --target=stream --detach
  [ "$status" -eq 0 ]
  [[ "$output" == *'docker run --rm -d --name demo-mujoco-mjv-side'* ]]
}

@test "viewer pull failure removes only the stream and names both images" {
  unset POST_RUN_DRYRUN
  export PATH="$BATS_TEST_TMPDIR:$PATH"
  export DOCKER_CALLS="$BATS_TEST_TMPDIR/docker-calls"
  cat > "$BATS_TEST_TMPDIR/docker" <<'STUB'
#!/usr/bin/env bash
printf '%s\n' "$*" >> "$DOCKER_CALLS"
case "$1 $2" in
  'ps --quiet') echo compose-stream-id ;;
  cp*) exit 0 ;;
  'exec compose-stream-id'|'image inspect') exit 1 ;;
  'pull mujoco-viewer:test') echo 'stub: registry unavailable' >&2; exit 42 ;;
  'rm -f') [[ "$#" -eq 3 && "$3" == compose-stream-id ]] ;;
  *) echo "unexpected Docker command: $*" >&2; exit 99 ;;
esac
STUB
  chmod +x "$BATS_TEST_TMPDIR/docker"

  run env MJ_VIEWER_IMAGE=mujoco-viewer:test bash "$REPO/script/hooks/post/run.sh" -t stream -d
  [ "$status" -eq 42 ]
  [[ "$output" == *'stub: registry unavailable'* ]]
  [[ "$output" == *'mujoco-viewer:test'* ]]
  [[ "$output" == *'ghcr.io/ycpss91255-lab/mujoco_web_viewer:0.1.0-rc2'* ]]
  [[ "$output" == *'MJ_VIEWER_IMAGE'* ]]
  grep -Fx 'rm -f compose-stream-id' "$DOCKER_CALLS"
  [[ "$output" != *'unexpected Docker command'* ]]
}

@test "detached legacy ROS stream launches the viewer" {
  run bash "$REPO/script/hooks/post/run.sh" -t stream-ros-legacy -d
  [ "$status" -eq 0 ]
  [[ "$output" == *'docker run --rm -d --name demo-mujoco-mjv-side'* ]]
}
