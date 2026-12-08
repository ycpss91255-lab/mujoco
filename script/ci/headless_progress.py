"""Require two distinct positive simulation times from a headless workload."""

import re
import sys
from pathlib import Path


def has_progress(log):
    times = re.findall(r"^MuJoCo stepping: time=([0-9.]+)$", log, re.MULTILINE)
    return len(times) >= 2 and float(times[-1]) > float(times[0]) > 0


if __name__ == "__main__":
    sys.exit(0 if has_progress(Path(sys.argv[1]).read_text()) else 1)
