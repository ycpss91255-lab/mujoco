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
  cat > "$BATS_TEST_TMPDIR/toml-bridge" <<STUB
#!/usr/bin/env bash
exec python3 "$repo/.base/dockerfile/toml_bridge.py" "\$@"
STUB
  export TOML_BRIDGE_FORCE_DOCKER=0
  chmod +x "$BATS_TEST_TMPDIR/docker" "$BATS_TEST_TMPDIR/toml-bridge"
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

@test "pre-run warns about repo mounts dropped by setup.local.toml" {
  cat > "$FILE_PATH/setup.toml" <<'TOML'
[[volumes]]
source = '${WS_PATH}'
target = '/work'

[[volumes]]
source = '${WS_PATH}/ros/log'
target = '/logs'
TOML
  cat > "$FILE_PATH/setup.local.toml" <<'TOML'
[[volumes]]
source = '${WS_PATH}'
target = '/work'
mode = 'ro'
TOML

  run bash "$repo/script/hooks/pre/run.sh"
  [ "$status" -eq 0 ]
  [[ "$output" == *'setup.local.toml is missing these mounts from setup.toml'* ]]
  [[ "$output" == *'${WS_PATH}/ros/log:/logs'* ]]
  [[ "$output" != *'${WS_PATH}:/work'* ]]
}

@test "pre-run accepts inherited volume lists and warns when explicitly cleared" {
  printf '[[volumes]]\nsource = "data"\ntarget = "/data"\n' > "$FILE_PATH/setup.toml"
  printf '[environment]\nenv_10 = "MODEL_PATH=/models"\n' > "$FILE_PATH/setup.local.toml"

  run bash "$repo/script/hooks/pre/run.sh"
  [ "$status" -eq 0 ]
  [ -z "$output" ]

  printf 'volumes = []\n' > "$FILE_PATH/setup.local.toml"
  run bash "$repo/script/hooks/pre/run.sh"
  [ "$status" -eq 0 ]
  [[ "$output" == *'data:/data'* ]]
}
