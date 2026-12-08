#!/usr/bin/env bash
# Resolve scalar values from the block mappings documented in host.yaml.example.

_host_scalar() {
  local file="$1" path="$2"
  [[ -e "$file" ]] || return 0
  awk -v wanted="$path" '
    /^[[:space:]]*[a-z_]+:/ {
      match($0, /^[ ]*/)
      indent = RLENGTH
      line = substr($0, indent + 1)
      key = substr(line, 1, index(line, ":") - 1)
      for (i = indent; i <= deepest; i++) delete keys[i]
      keys[indent] = key
      deepest = indent
      path = ""
      for (i = 0; i <= indent; i++)
        if (i in keys) path = path (path == "" ? "" : ".") keys[i]
      if (path == "public_ip" && wanted == "network.public_ip") {
        print "[host.yaml] place public_ip under network" > "/dev/stderr"
        invalid = 1
      }
      if (path == wanted) {
        value = substr(line, index(line, ":") + 1)
        sub(/[[:space:]]+#.*$/, "", value)
        gsub(/^[[:space:]]+|[[:space:]]+$/, "", value)
        quote = substr(value, 1, 1)
        if ((quote == "\"" || quote == sprintf("%c", 39)) &&
            length(value) >= 2 && substr(value, length(value)) == quote)
          value = substr(value, 2, length(value) - 2)
        count++
      }
    }
    END {
      if (invalid) exit 1
      if (count > 1) {
        print "[host.yaml] duplicate " wanted > "/dev/stderr"
        exit 1
      }
      if (count) print value
    }
  ' "$file"
}

_host_validated() {
  local file="$1" path="$2" pattern="$3" max="${4:-}" value
  value="$(_host_scalar "$file" "$path")" || return
  [[ -n "$value" ]] || return 0
  if [[ ! "$value" =~ $pattern ]] || { [[ -n "$max" ]] && (( 10#$value < 1 || 10#$value > max )); }; then
    printf '[host.yaml] invalid %s in %s\n' "$path" "$file" >&2
    return 1
  fi
  printf '%s\n' "$value"
}

resolve_public_ip() { _host_validated "$1" network.public_ip '^[A-Za-z0-9.-]+$'; }

resolve_port() {
  case "$2" in
    ws|serve) _host_validated "$1" "stream.ports.$2" '^[0-9]{1,5}$' 65535 ;;
    *) printf '[host.yaml] unknown port %s\n' "$2" >&2; return 2 ;;
  esac
}

resolve_rate_hz() { _host_validated "$1" stream.rate_hz '^[0-9]{1,5}$' 1000; }
resolve_auth_key() {
  local value
  value="$(_host_validated "$1" stream.auth_key '^[A-Za-z0-9._~-]+$')" || return
  if (( ${#value} > 256 )); then
    printf '[host.yaml] invalid stream.auth_key in %s\n' "$1" >&2
    return 1
  fi
  printf '%s' "$value"
}
