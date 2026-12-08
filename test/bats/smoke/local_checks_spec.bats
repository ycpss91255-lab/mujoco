#!/usr/bin/env bats

setup() {
  source_root="${MUJOCO_TEST_ROOT:-$(cd "$BATS_TEST_DIRNAME/../../.." && pwd)}"
  repo="$BATS_TEST_TMPDIR/repo"
  git init -q -b main "$repo"
  cd "$repo"
  git config user.name Fixture
  git config user.email 54975526+ycpss91255@users.noreply.github.com
  mkdir -p script .githooks "$BATS_TEST_TMPDIR/bin"
  cp "$source_root/script/test" script/
  cp "$source_root/.githooks/pre-push" .githooks/
  export PATH="$BATS_TEST_TMPDIR/bin:$PATH"
  export CHECK_LOG="$BATS_TEST_TMPDIR/checks"
  for command in just python3 docker; do
    cat > "$BATS_TEST_TMPDIR/bin/$command" <<'MOCK'
#!/usr/bin/env bash
printf '%s %s\n' "${0##*/}" "$*" >> "$CHECK_LOG"
if [[ ${0##*/} == docker && ${FAIL_DOCS:-0} == 1 ]]; then
  printf 'documentation check failed\n' >&2
  exit 1
fi
MOCK
    chmod +x "$BATS_TEST_TMPDIR/bin/$command"
  done
  cat > script/checkout_identity.sh <<'MOCK'
#!/usr/bin/env bash
printf '%s\n' "$*" >> "$CHECK_LOG"
MOCK
  chmod +x script/checkout_identity.sh
  mkdir -p script/ci
  for suite in headless_smoke stream_smoke stream_visual_e2e ros_example; do
    cat > "script/ci/$suite.sh" <<'MOCK'
printf '%s %s\n' "${0##*/}" "$*" >> "$CHECK_LOG"
MOCK
  done
  git add .
  git commit -qm baseline
  git init -q --bare -b main "$BATS_TEST_TMPDIR/remote.git"
  git remote add origin "$BATS_TEST_TMPDIR/remote.git"
  git push -q -u origin main
}

@test "test entrypoint rejects missing unknown and extra arguments" {
  run bash script/test
  [ "$status" -eq 2 ]
  [[ "$output" == *'usage: script/test --changed | --all'* ]]
  run bash script/test --unknown
  [ "$status" -eq 2 ]
  run bash script/test --all --changed
  [ "$status" -eq 2 ]
  [ ! -e "$CHECK_LOG" ]
}

@test "changed scope includes untracked paths and checks docs on their own" {
  mkdir -p example/doc
  touch 'notes with spaces.md' example/doc/diagram.png
  run bash script/test --changed
  [ "$status" -eq 0 ]
  grep -Eq '^docker run .*python:3[.]12 .*python -m pytest -q .*test/test_docs[.]py' "$CHECK_LOG"
  : > "$CHECK_LOG"
  mkdir -p test
  touch test/test_unit.py
  run bash script/test --changed
  [ "$status" -eq 0 ]
  [ "$(cat "$CHECK_LOG")" = $'isolate\njust docker build --no-prune -t test\njust docker run -t test -- bash script/ci/unit.sh' ]
}

@test "all scope runs the build, pytest and runtime checks on a clean checkout" {
  run bash script/test --all
  [ "$status" -eq 0 ]
  [ "$(cat "$CHECK_LOG")" = $'isolate\njust docker build --no-prune -t test\njust docker run -t test -- bash script/ci/unit.sh\nheadless_smoke.sh --check-frozen\nstream_smoke.sh \nstream_visual_e2e.sh --check-viewer-image\nstream_visual_e2e.sh --check-frozen\nros_example.sh ' ]
}

@test "installed hook rejects a failing outgoing commit and supports git no-verify" {
  git switch -qc topic
  printf 'trailing whitespace  \n' > notes.md
  git add notes.md
  git commit -qm topic
  git switch -q main
  git config --local core.hooksPath .githooks
  run git push origin topic
  [ "$status" -ne 0 ]
  [[ "$output" == *'trailing whitespace.'* ]]
  [ -z "$(git ls-remote origin refs/heads/topic)" ]
  [ "$(git worktree list --porcelain)" = "$(git worktree list --porcelain | head -n 3)" ]
  run git push --no-verify origin topic
  [ "$status" -eq 0 ]
}

@test "hook checks an existing branch against its remote tip and ignores tags and deletions" {
  git switch -qc topic
  printf 'old whitespace  \n' > notes.md
  git add notes.md
  git commit -qm first
  git push -q origin topic
  printf 'new line\n' >> notes.md
  git commit -qam update
  git switch -q main
  git config --local core.hooksPath .githooks
  run git push origin topic
  [ "$status" -eq 0 ]
  grep -Eq '^docker run .*python:3[.]12 .*python -m pytest -q .*test/test_docs[.]py' "$CHECK_LOG"
  : > "$CHECK_LOG"
  git tag test-tag topic
  run git push origin :topic test-tag
  [ "$status" -eq 0 ]
  [ ! -s "$CHECK_LOG" ]
}

@test "a failing selected suite blocks the push and leaves the branch off the remote" {
  git switch -qc topic
  touch notes.md
  git add notes.md
  git commit -qm topic
  git switch -q main
  git config --local core.hooksPath .githooks
  export FAIL_DOCS=1
  run git push origin topic
  [ "$status" -ne 0 ]
  [[ "$output" == *'documentation check failed'* ]]
  [ -z "$(git ls-remote origin refs/heads/topic)" ]
}

@test "changed runtime scopes compose without running unrelated runtime checks" {
  touch script/ci/headless_progress.py script/ci/ros_motion_probe.py
  run bash script/test --changed
  [ "$status" -eq 0 ]
  grep -Fx 'headless_smoke.sh --check-frozen' "$CHECK_LOG"
  grep -Fx 'ros_example.sh ' "$CHECK_LOG"
  ! grep -Eq '^(just|stream_smoke.sh|stream_visual_e2e.sh) ' "$CHECK_LOG"
}
