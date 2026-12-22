import argparse
import os
import re
import subprocess
import sys
from pathlib import Path


def main():
    parser = argparse.ArgumentParser(
        description="Check tracked text outside .base for names configured in FORBIDDEN_NAMES."
    )
    parser.add_argument("root", nargs="?", type=Path, default=Path(__file__).resolve().parents[2])
    parser.add_argument("--allow-unset", action="store_true")
    args = parser.parse_args()

    names = [item.strip() for item in os.environ.get("FORBIDDEN_NAMES", "").split(",")]
    patterns = [re.compile(re.escape(name), re.IGNORECASE) for name in names if name]
    if not patterns:
        if args.allow_unset:
            print("SKIPPED: FORBIDDEN_NAMES secret not provided "
                  "(for example a fork pull request); name scan not run")
            return 0
        parser.error("FORBIDDEN_NAMES must contain at least one name")

    failed = False
    try:
        files = subprocess.run(
            ["git", "grep", "-Ilz", "-e", "", "--", ".", ":!.base"],
            cwd=args.root, capture_output=True,
        )
        if files.returncode not in (0, 1):
            raise OSError
        for raw_path in files.stdout.split(b"\0")[:-1]:
            path = os.fsdecode(raw_path)
            label = path
            for pattern in patterns:
                label = pattern.sub("[redacted]", label)
            with (args.root / path).open(encoding="utf-8", errors="surrogateescape") as source:
                for number, line in enumerate(source, 1):
                    for index, pattern in enumerate(patterns, 1):
                        if pattern.search(line):
                            print(f"{label}:{number} (pattern {index})")
                            failed = True
    except OSError:
        print("Could not scan Git working tree", file=sys.stderr)
        return 2
    return int(failed)


if __name__ == "__main__":
    sys.exit(main())
