import os
from pathlib import Path
import subprocess
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]
VIEWER = "ghcr.io/ycpss91255-lab/mujoco_web_viewer"


class TagFormatTest(unittest.TestCase):
    def test_release_tags_accept_final_and_rc(self):
        for tag in ("v0.0.0", "v12.3.45", "v1.2.3-rc0", "v1.2.3-rc02"):
            with self.subTest(tag=tag):
                result = subprocess.run(
                    ["bash", "script/ci/check_release_tag.sh", tag],
                    cwd=ROOT, capture_output=True, text=True,
                )
                self.assertEqual(result.returncode, 0, result.stderr)

    def test_release_tags_reject_unsupported_shapes(self):
        for tag in ("1.2.3", "v01.2.3", "v1.02.3", "v1.2.03", "v1.2",
                    "v1.2.3-rc", "v1.2.3-beta1", "v1.2.3+build"):
            with self.subTest(tag=tag):
                result = subprocess.run(
                    ["bash", "script/ci/check_release_tag.sh", tag],
                    cwd=ROOT, capture_output=True, text=True,
                )
                self.assertEqual(result.returncode, 2, result.stderr)
                self.assertIn(f"unsupported release tag {tag}", result.stderr)

    def check_viewer_image(self, image):
        with tempfile.TemporaryDirectory() as directory:
            docker = Path(directory) / "docker"
            docker.write_text('#!/bin/sh\nprintf "%s\\n" "$*"\nexit 42\n')
            docker.chmod(0o755)
            return subprocess.run(
                ["bash", "script/ci/stream_visual_e2e.sh", "--check-viewer-image"],
                cwd=ROOT, capture_output=True, text=True,
                env={**os.environ, "VIEWER_IMAGE": image,
                     "PATH": f"{directory}:{os.environ['PATH']}"},
            )

    def test_versioned_viewer_tags_reach_registry_check(self):
        for image in (f"{VIEWER}:0.1.0", f"{VIEWER}:0.1.0-rc3", f"{VIEWER}:1.2.3@sha256:{'a' * 64}",
                      "localhost:5000/viewer:12.3.45"):
            with self.subTest(image=image):
                result = self.check_viewer_image(image)
                self.assertEqual(result.returncode, 42, result.stderr)
                self.assertIn(f"Could not resolve viewer image {image}", result.stderr)

    def test_invalid_viewer_tags_fail_before_registry_check(self):
        for image in (VIEWER, f"{VIEWER}:latest", f"{VIEWER}:runtime",
                      f"{VIEWER}:v1.2.3", f"{VIEWER}:01.2.3",
                      f"{VIEWER}:1.2.3-rc", f"{VIEWER}:1.2.3@sha256:{'a' * 63}"):
            with self.subTest(image=image):
                result = self.check_viewer_image(image)
                self.assertEqual(result.returncode, 2, result.stderr)
                self.assertIn(f"unsupported viewer image tag in {image}", result.stderr)
