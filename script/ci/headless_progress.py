"""Require two distinct positive simulation times from a headless workload."""

import re
import sys
from pathlib import Path


if __name__ == "__main__":
    times = re.findall(r"^MuJoCo stepping: time=([0-9.]+)$",
                       Path(sys.argv[1]).read_text(), re.MULTILINE)
    sys.exit(0 if len(times) >= 2 and float(times[-1]) > float(times[0]) > 0 else 1)
