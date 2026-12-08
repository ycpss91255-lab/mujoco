#!/usr/bin/env bats

setup() {
  export REPO="${MUJOCO_TEST_ROOT:-$(cd "$BATS_TEST_DIRNAME/../../.." && pwd)}"
  export YAML="$BATS_TEST_TMPDIR/host.yaml"
  source "$REPO/script/host_yaml.sh"
}

@test "missing host.yaml uses defaults" {
  run resolve_port "$YAML" ws
  [ "$status" -eq 0 ]
  [ -z "$output" ]
}

@test "quoted public address and nested stream settings resolve" {
  cat > "$YAML" <<'YAML'
network:
  public_ip: "192.0.2.7" # browser host
stream:
  ports:
    ws: 19010
    serve: 15174
  rate_hz: 45
  auth_key: 'key-foo'
YAML
  [ "$(resolve_public_ip "$YAML")" = 192.0.2.7 ]
  [ "$(resolve_port "$YAML" ws)" = 19010 ]
  [ "$(resolve_port "$YAML" serve)" = 15174 ]
  [ "$(resolve_rate_hz "$YAML")" = 45 ]
  [ "$(resolve_auth_key "$YAML")" = key-foo ]
}

@test "invalid ports and misplaced public_ip fail" {
  printf 'stream:\n  ports:\n    ws: 65536\n' > "$YAML"
  run resolve_port "$YAML" ws
  [ "$status" -ne 0 ]
  [[ "$output" == *stream.ports.ws* ]]
  printf 'public_ip: localhost\n' > "$YAML"
  run resolve_public_ip "$YAML"
  [ "$status" -ne 0 ]
}
