"""Capture Chromium output after a viewer canvas starts visibly updating."""

import io
import sys
from pathlib import Path

import numpy as np
from PIL import Image
from playwright.sync_api import sync_playwright

from record_native import require_visible_motion

url, output = sys.argv[1:]
check_only = output == '--check-only'
with sync_playwright() as playwright:
    browser = playwright.chromium.launch(args=["--use-angle=swiftshader", "--enable-unsafe-swiftshader"])
    context = browser.new_context(viewport={"width": 640, "height": 480}, record_video_dir=None if check_only else output)
    page = context.new_page()
    page.goto(url)
    page.locator('[data-status="scene-ready"]').wait_for(state="attached", timeout=20_000)
    canvas = page.locator("canvas").first
    canvas.wait_for(state="visible")

    def pixels():
        return np.asarray(Image.open(io.BytesIO(canvas.screenshot())).convert("RGB"))

    first = pixels()
    for _ in range(40):
        page.wait_for_timeout(250)
        try:
            require_visible_motion(first, pixels())
        except ValueError:
            continue
        break
    else:
        raise ValueError("viewer canvas did not show visible motion")
    print("Viewer canvas changed across streamed frames", flush=True)
    if not check_only:
        page.wait_for_timeout(10_500)
    context.close()
    if not check_only:
        page.video.save_as(Path(output) / "demo.webm")
    browser.close()
