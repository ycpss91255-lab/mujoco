#!/usr/bin/env bash
set -euo pipefail

version='(0|[1-9][0-9]*)'
if [[ $# != 1 || ! $1 =~ ^v$version\.$version\.$version(-rc[0-9]+)?$ ]]; then
  printf 'unsupported release tag: %s; expected vX.Y.Z or vX.Y.Z-rcN\n' "${1:-missing}" >&2
  exit 2
fi

final=$1
if [[ ${BASH_REMATCH[3]} != 0 || -n ${BASH_REMATCH[4]} ]]; then
  printf '%s uses regular CI\n' "$final"
  exit 0
fi

final_tree=$(git rev-parse --verify "refs/tags/${final}^{tree}")
tags=$(git tag --list --sort=-version:refname "${final}-rc[0-9]*")
rc=
while IFS= read -r tag; do
  if [[ ${tag#"${final}-rc"} =~ ^[0-9]+$ ]]; then
    rc=$tag
    break
  fi
done <<< "$tags"
if [[ -z $rc ]]; then
  echo "No RC tag found for ${final}" >&2
  exit 1
fi

rc_commit=$(git rev-parse --verify "refs/tags/${rc}^{commit}")
rc_tree=$(git rev-parse --verify "${rc_commit}^{tree}")
if [[ $final_tree != "$rc_tree" ]]; then
  echo "${final} tree ${final_tree} differs from ${rc} tree ${rc_tree}" >&2
  exit 1
fi

if ! conclusion=$(gh run list --all --workflow main.yaml --event push --branch "$rc" \
  --commit "$rc_commit" --limit 1 --json conclusion --jq '.[0].conclusion'); then
  echo "Could not query main.yaml pushes for ${rc} at ${rc_commit}" >&2
  exit 1
fi
if [[ $conclusion != success ]]; then
  echo "No successful latest main.yaml push for ${rc} at ${rc_commit} (${conclusion:-missing})" >&2
  exit 1
fi
echo "${final} matches validated ${rc} (tree ${final_tree})"
