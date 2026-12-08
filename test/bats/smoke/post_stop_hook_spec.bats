#!/usr/bin/env bats

@test "stop removes only the viewer for the selected project" {
  repo="${MUJOCO_TEST_ROOT:-$(cd "$BATS_TEST_DIRNAME/../../.." && pwd)}"
  export FILE_PATH="$BATS_TEST_TMPDIR" POST_RUN_DRYRUN=1
  unset USER_NAME IMAGE_NAME DOCKER_HUB_USER PROJECT_NAME
  printf 'USER_NAME=demo\nIMAGE_NAME=mujoco\nDOCKER_HUB_USER=local\nPROJECT_NAME=local-mujoco-side\n' > "$FILE_PATH/.env.generated"
  run bash "$repo/script/hooks/post/stop.sh"
  [ "$status" -eq 0 ]
  [ "$output" = 'docker rm -f demo-mujoco-mjv-side' ]
}

@test "viewer cleanup checks project and exact name and reports Docker failures" {
  export POST_RUN_DRYRUN=0 FILE_PATH="$BATS_TEST_TMPDIR"
  export USER_NAME=demo.user IMAGE_NAME=mujoco DOCKER_HUB_USER=local PROJECT_NAME=local-mujoco-side
  export PATH="$BATS_TEST_TMPDIR:$PATH"
  cat > "$BATS_TEST_TMPDIR/docker" <<'STUB'
#!/usr/bin/env bash
case "$*" in
  'ps -aq --filter label=com.docker.compose.project=local-mujoco-side --filter name=^/demo[.]user-mujoco-mjv-side$')
    [[ "$SCENARIO" != lookup ]] || exit 43
    if [[ "$SCENARIO" != missing ]]; then echo owned-id; fi
    ;;
  'rm -f owned-id') exit 42 ;;
  *) exit 99 ;;
esac
STUB
  chmod +x "$BATS_TEST_TMPDIR/docker"
  for scenario in removal lookup missing; do
    export SCENARIO="$scenario"
    run bash "$BATS_TEST_DIRNAME/../../../script/hooks/post/stop.sh"
    case "$scenario" in
      removal) [ "$status" -eq 42 ]; [[ "$output" == *'Failed to remove viewer'* ]] ;;
      lookup) [ "$status" -eq 43 ]; [[ "$output" == *'Failed to look up viewer'* ]] ;;
      missing) [ "$status" -eq 0 ] ;;
    esac
  done
}
