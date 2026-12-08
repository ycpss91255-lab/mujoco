#!/usr/bin/env bats

setup() {
  repo="${MUJOCO_TEST_ROOT:-$(cd "$BATS_TEST_DIRNAME/../../.." && pwd)}"
  identity="$repo/script/checkout_identity.sh"
}

@test "same-basename checkouts generate distinct image and project names" {
  first="$BATS_TEST_TMPDIR/a/mujoco"
  second="$BATS_TEST_TMPDIR/b/mujoco"
  mkdir -p "$first" "$second"
  a="$(bash "$identity" slug "$first")"
  b="$(bash "$identity" slug "$second")"
  [[ "$a" == mujoco-* && "$b" == mujoco-* && "$a" != "$b" ]]
  for root in "$first" "$second"; do
    slug="$(bash "$identity" slug "$root")"
    bash "$identity" isolate "$root"
    bash "$identity" isolate "$root"
    [ "$(grep -Fc "rule = \"string:$slug\"" "$root/setup.local.toml")" -eq 1 ]
    grep -Fx "name = \"$slug\"" "$root/setup.local.toml"
  done
}

@test "build run and stop reject a shared identity and support explicit opt-out" {
  export FILE_PATH="$BATS_TEST_TMPDIR"
  printf 'DOCKER_HUB_USER=local\nIMAGE_NAME=mujoco\nPROJECT_NAME=local-mujoco\n' > "$FILE_PATH/.env.generated"
  for verb in build run stop; do
    run bash "$repo/script/hooks/pre/$verb.sh"
    [ "$status" -eq 3 ]
    [[ "$output" == *'checkout_identity.sh isolate'* ]]
  done
  run env MJ_ALLOW_SHARED_IDENTITY=1 bash "$identity" guard run "$FILE_PATH"
  [ "$status" -eq 0 ]
}
