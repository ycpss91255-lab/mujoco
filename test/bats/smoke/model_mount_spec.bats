#!/usr/bin/env bats

setup() {
  repo="${MUJOCO_TEST_ROOT:-$(cd "$BATS_TEST_DIRNAME/../../.." && pwd)}"
  export FILE_PATH="$BATS_TEST_TMPDIR"
  export PATH="$BATS_TEST_TMPDIR:$PATH"
  export COMPOSE_FIXTURE="$BATS_TEST_TMPDIR/compose.json"
  printf 'WS_PATH=%s\nIMAGE_NAME=mujoco-test\nPROJECT_NAME=mujoco-test\n' "$FILE_PATH" > "$FILE_PATH/.env.generated"
  cat > "$BATS_TEST_TMPDIR/docker" <<'STUB'
#!/usr/bin/env bash
[[ " $* " == *" --profile * "* ]] || exit 21
cat "$COMPOSE_FIXTURE"
STUB
  chmod +x "$BATS_TEST_TMPDIR/docker"
  printf '{"services":{"stream":{"volumes":[{"type":"volume","source":"named"},{"type":"bind","source":"%s/sim_asset"}]},"devel":{}}}\n' "$FILE_PATH" > "$COMPOSE_FIXTURE"
}

@test "pre-run reports missing bind and pre-creates user-owned ROS logs" {
  run bash "$repo/script/hooks/pre/run.sh" -t stream -d
  [ "$status" -ne 0 ]
  [[ "$output" == *"mkdir -p $FILE_PATH/sim_asset"* ]]
  [ -d "$FILE_PATH/ros/log" ]
  [ "$(stat -c %u "$FILE_PATH/ros/log")" -eq "$(id -u)" ]
  mkdir "$FILE_PATH/sim_asset"
  run bash "$repo/script/hooks/pre/run.sh" -t stream -d
  [ "$status" -eq 0 ]
}

@test "pre-run considers the selected service only" {
  run bash "$repo/script/hooks/pre/run.sh"
  [ "$status" -eq 0 ]
}
