import argparse
import json
import os
from pathlib import Path
import subprocess

WIDTH, HEIGHT = 640, 480
DURATION = 10

INSTRUMENT = """
(() => {
    const Socket = window.WebSocket;
    const requestFrame = window.requestAnimationFrame.bind(window);
    let lastRender = -1;
    let frames = 0;
    let messages = 0;
    window.requestAnimationFrame = callback => requestFrame(now => {
        if (now !== lastRender) {
            frames += 1;
            lastRender = now;
        }
        callback(now);
    });
    window.WebSocket = class extends Socket {
        constructor(...args) {
            super(...args);
            this.addEventListener("message", () => { messages += 1; });
        }
    };
    window.measureViewer = duration => new Promise(resolve => {
        requestFrame(start => {
            const initialMessages = messages;
            const initialFrames = frames;
            function count(now) {
                const elapsed = now - start;
                if (elapsed >= duration) {
                    resolve({elapsed_ms: elapsed, raf: frames - initialFrames,
                             messages: messages - initialMessages});
                } else {
                    requestFrame(count);
                }
            }
            requestFrame(count);
        });
    });
})();
"""


def rates(sample):
    if not sample["messages"]:
        raise ValueError("No WebSocket messages during measurement")
    if not sample["raf"]:
        raise ValueError("No render callbacks during measurement")
    elapsed = sample["elapsed_ms"]
    return {
        "elapsed_ms": elapsed,
        "render_fps": sample["raf"] * 1000 / elapsed,
        "websocket_messages_per_second": sample["messages"] * 1000 / elapsed,
    }


def browser_args(hardware):
    args = [f"--window-size={WIDTH},{HEIGHT}", "--kiosk"]
    if hardware:
        return [*args, "--use-gl=angle", "--use-angle=gl-egl", "--enable-gpu", "--ignore-gpu-blocklist"]
    return [*args, "--use-angle=swiftshader", "--enable-unsafe-swiftshader"]


def measure(url, output, hardware, ffmpeg):
    from playwright.sync_api import sync_playwright

    display = os.environ["DISPLAY"]
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(headless=False, args=browser_args(hardware))
        page = browser.new_page(no_viewport=True)
        gpu_page = browser.new_page()
        gpu_page.goto("chrome://gpu")
        gpu_page.get_by_text("Graphics Feature Status", exact=True).wait_for(timeout=10000)
        gpu_report = gpu_page.evaluate(r"""() => {
            function collect(node) {
                if (node.nodeType === Node.TEXT_NODE) return node.textContent.trim();
                if (node.matches?.('style, script')) return '';
                return [...(node.shadowRoot ?? node).childNodes].map(collect).filter(Boolean).join('\n');
            }
            return collect(document.body);
        }""")
        output.with_suffix(".gpu.txt").write_text(gpu_report)
        gpu_page.close()
        page.bring_to_front()
        page.add_init_script(INSTRUMENT)
        page.goto(url)
        page.locator('[data-status="scene-ready"]').wait_for(state="attached", timeout=20000)
        page.locator("canvas").first.wait_for(state="visible")
        capture = subprocess.Popen([
            ffmpeg, "-nostdin", "-hide_banner", "-loglevel", "error", "-y",
            "-f", "x11grab", "-draw_mouse", "0", "-framerate", "60",
            "-video_size", f"{WIDTH}x{HEIGHT}", "-i", display,
            "-frames:v", str(60 * DURATION), "-r", "60",
            "-an", "-c:v", "libx264", "-preset", "ultrafast",
            "-crf", "21", "-threads", "2", "-pix_fmt", "yuv420p",
            "-movflags", "+faststart", str(output),
        ])
        try:
            sample = page.evaluate("duration => window.measureViewer(duration)", DURATION * 1000)
            if capture.wait(timeout=15):
                raise RuntimeError("ffmpeg screen capture failed")
        finally:
            if capture.poll() is None:
                capture.terminate()
                capture.wait()
        return rates(sample)


def main():
    parser = argparse.ArgumentParser(description="Measure and capture a running MuJoCo viewer under X11")
    parser.add_argument("url")
    parser.add_argument("output", type=Path)
    parser.add_argument("--gpu", action="store_true")
    parser.add_argument("--ffmpeg", default="ffmpeg")
    args = parser.parse_args()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    print(json.dumps(measure(args.url, args.output, args.gpu, args.ffmpeg), indent=2))


if __name__ == "__main__":
    main()
