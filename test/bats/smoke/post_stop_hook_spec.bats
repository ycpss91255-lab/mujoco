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
