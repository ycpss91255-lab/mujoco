#!/usr/bin/env bash
# shellcheck disable=SC2034 # The hooks consume target and detach.
# The base run wrapper passes its original argv to both hooks.
run_options() {
  target=devel
  detach=0
  while (( $# )); do
    case "$1" in
      -t|--target) target="$2"; shift 2 ;;
      --target=*) target="${1#*=}"; shift ;;
      -d|--detach) detach=1; shift ;;
      -C|--chdir|--gui|--lang) shift 2 ;;
      -s|--setup|--gui=*|--no-x11-cookie|--build|--no-rm|--dry-run|-v|--verbose|-vv|--very-verbose)
        shift ;;
      *) break ;;
    esac
  done
}
