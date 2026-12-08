"""Check bind mounts for one service using resolved Compose config on stdin."""

import json
import shlex
import sys
from pathlib import Path


def main():
    volumes = json.load(sys.stdin)["services"][sys.argv[1]].get("volumes", [])
    missing = [
        mount["source"]
        for mount in volumes
        if mount["type"] == "bind" and not Path(mount["source"]).exists()
    ]
    if not missing:
        return 0
    print("[run] Bind-mount sources do not exist:", *missing, sep="\n  ", file=sys.stderr)
    print("  mkdir -p", shlex.join(missing), file=sys.stderr)
    return 1


if __name__ == "__main__":
    sys.exit(main())
