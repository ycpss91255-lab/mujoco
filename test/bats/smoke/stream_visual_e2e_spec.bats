#!/usr/bin/env bats

setup() {
  REPO="$(cd "$BATS_TEST_DIRNAME/../../.." && pwd)"
  export PATH="$BATS_TEST_TMPDIR:$PATH"
  export MISSING_IMAGE=ghcr.io/ycpss91255-lab/mujoco_web_viewer:999.999.999
  export DEFAULT_IMAGE=ghcr.io/ycpss91255-lab/mujoco_web_viewer:0.1.0-rc3@sha256:7ab6b1b863ecccc97e6f3695c753064ae93136b2c20997b7438e2b4f376e92ea
  cat > "$BATS_TEST_TMPDIR/docker" <<'STUB'
#!/usr/bin/env bash
case "$*" in
  "manifest inspect $DEFAULT_IMAGE") exit 0 ;;
  "manifest inspect $MISSING_IMAGE"|"pull $DEFAULT_IMAGE")
    echo 'stub: manifest unknown' >&2
    exit 42
    ;;
  *)
    printf 'unexpected Docker command: %s\n' "$*" >&2
    exit 99
    ;;
esac
STUB
  cat > "$BATS_TEST_TMPDIR/git" <<'STUB'
#!/usr/bin/env bash
echo 'unexpected viewer source checkout' >&2
exit 99
STUB
  chmod +x "$BATS_TEST_TMPDIR/docker" "$BATS_TEST_TMPDIR/git"
}

@test "registry check resolves the default and fails for an unpublished tag" {
  run env -u VIEWER_IMAGE bash "$REPO/script/ci/stream_visual_e2e.sh" --check-viewer-image
  [ "$status" -eq 0 ]

  run env VIEWER_IMAGE="$MISSING_IMAGE" bash "$REPO/script/ci/stream_visual_e2e.sh" --check-viewer-image
  [ "$status" -eq 42 ]
  [[ "$output" == *"Could not resolve viewer image $MISSING_IMAGE on GHCR"* ]]
}

@test "visual CI fails before building or cloning when the default pull fails" {
  run env -u VIEWER_IMAGE -u STREAM_IMAGE bash "$REPO/script/ci/stream_visual_e2e.sh"
  [ "$status" -eq 42 ]
  [[ "$output" == *"Could not pull pinned viewer image $DEFAULT_IMAGE"* ]]
  [[ "$output" != *'unexpected viewer source checkout'* ]]
  [[ "$output" != *'unexpected Docker command: build'* ]]
}
