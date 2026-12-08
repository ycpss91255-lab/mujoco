#!/usr/bin/env bats

setup() {
  export QUIET=1
  local repo="${MUJOCO_TEST_ROOT:-$(cd "$BATS_TEST_DIRNAME/../../.." && pwd)}"
  fixture="$BATS_TEST_TMPDIR/checkout"
  mkdir -p "$fixture/script" "$fixture/.base/dist/script/docker/wrapper"
  cp -P "$repo/script/run.sh" "$fixture/script/run.sh"
  cp -R "$repo/.base/dist/script/docker/lib" "$fixture/.base/dist/script/docker/"
  local wrapper="$repo/.base/dist/script/docker/wrapper/run.sh"
  if [[ ! -f "$wrapper" ]]; then
    wrapper="/lint/wrapper/run.sh"
  fi
  cp "$wrapper" "$fixture/.base/dist/script/docker/wrapper/run.sh"

  # Supply generated artifacts so the dry run never needs setup or Docker.
  printf 'USER_NAME=%s\nIMAGE_NAME=mujoco\nPROJECT_NAME=local-mujoco-wrapper-test\n' "$(id -un)" > "$fixture/.env.generated"
  touch "$fixture/setup.toml" "$fixture/compose.yaml"
  printf '#!/usr/bin/env bash\nexit 0\n' > "$fixture/.base/dist/script/docker/wrapper/setup.sh"
  chmod +x "$fixture/.base/dist/script/docker/wrapper/setup.sh"
}

@test "run wrapper selects the detached stream service with equals-form target" {
  run "$fixture/script/run.sh" --dry-run --target=stream -d
  [ "$status" -eq 0 ]
  [[ "$output" == *' up -d stream'* ]]
}

@test "run wrapper preserves split targets and workload arguments" {
  run "$fixture/script/run.sh" --dry-run -d --target stream
  [ "$status" -eq 0 ]
  [[ "$output" == *' up -d stream'* ]]

  run "$fixture/script/run.sh" --dry-run -t stream -- echo --target=devel
  [ "$status" -eq 0 ]
  [[ "$output" == *' run --rm stream echo --target=devel'* ]]
}
