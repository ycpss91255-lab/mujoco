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
  for command in just python3; do
    cat > "$BATS_TEST_TMPDIR/bin/$command" <<'MOCK'
#!/usr/bin/env bash
printf '%s %s\n' "${0##*/}" "$*" >> "$CHECK_LOG"
MOCK
    chmod +x "$BATS_TEST_TMPDIR/bin/$command"
  done
  cat > script/checkout_identity.sh <<'MOCK'
#!/usr/bin/env bash
printf '%s\n' "$*" >> "$CHECK_LOG"
MOCK
  chmod +x script/checkout_identity.sh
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
  touch 'notes with spaces.md'
  run bash script/test --changed
  [ "$status" -eq 0 ]
  [ "$(cat "$CHECK_LOG")" = 'python3 -m pytest -q test/test_docs.py' ]
  : > "$CHECK_LOG"
  touch requirements.txt
  run bash script/test --changed
  [ "$status" -eq 0 ]
  [ "$(cat "$CHECK_LOG")" = $'isolate\njust docker build --no-prune -t test\njust docker run -t test -- bash script/ci/unit.sh' ]
}

@test "all scope runs the build and pytest even for a clean checkout" {
  run bash script/test --all
  [ "$status" -eq 0 ]
  [ "$(cat "$CHECK_LOG")" = $'isolate\njust docker build --no-prune -t test\njust docker run -t test -- bash script/ci/unit.sh' ]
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
  [ "$(cat "$CHECK_LOG")" = 'python3 -m pytest -q test/test_docs.py' ]
  : > "$CHECK_LOG"
  git tag test-tag topic
  run git push origin :topic test-tag
  [ "$status" -eq 0 ]
  [ ! -s "$CHECK_LOG" ]
}
