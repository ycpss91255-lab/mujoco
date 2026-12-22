import contextlib
import io
import shutil
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from script.ci import track_mujoco


ROOT = Path(__file__).resolve().parents[1]
PIN_FILES = {
    "requirements.txt",
    "mjviz/__init__.py",
    "script/ci/stream_probe.py",
    "test/test_stream.py",
    "test/bats/smoke/shared/mujoco_env.bats",
    "README.md",
    "doc/README.ja.md",
    "doc/README.zh-CN.md",
    "doc/README.zh-TW.md",
    "doc/PROTOCOL.md",
}
PYPI = "https://pypi.org/pypi/mujoco/json"
RELEASES = "https://api.github.com/repos/google-deepmind/mujoco/releases/tags/"


class TrackMujocoTest(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        for name in PIN_FILES:
            target = self.root / name
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(ROOT / name, target)
        self.current = track_mujoco.read_pin((self.root / "requirements.txt").read_text())
        major, minor, _ = track_mujoco.version_key(self.current)
        self.next_version = f"{major}.{minor + 1}.0"
        self.wheel = {"packagetype": "bdist_wheel", "yanked": False}

    def versions(self, releases, github):
        return {
            PYPI: {"releases": releases},
            **{
                RELEASES + version: {"tag_name": version, "draft": False, "prerelease": False, **flags}
                for version, flags in github.items()
            },
        }

    def test_selects_highest_shared_stable_wheel(self):
        sources = self.versions(
            {
                "3.9.9": [self.wheel],
                "3.13.0": [self.wheel],
                "3.14.0": [self.wheel],
                "3.15.0": [self.wheel],
                "3.16.0": [{**self.wheel, "yanked": True}],
                "3.17.0": [{"packagetype": "sdist", "yanked": False}],
                "3.18.0rc1": [self.wheel],
            },
            {
                "3.9.9": {},
                "3.13.0": {},
                "3.15.0": {"prerelease": True},
                "3.16.0": {},
                "3.17.0": {},
            },
        )
        self.assertEqual(track_mujoco.latest_release("3.12.0", sources.get), "3.13.0")

    def test_updates_all_pins_and_preserves_other_versions(self):
        requirements = self.root / "requirements.txt"
        with requirements.open("a") as stream:
            stream.write(f"other-package=={self.current}\n")
        changes = track_mujoco.plan_changes(self.root, self.next_version)
        self.assertEqual({str(path.relative_to(self.root)) for path in changes}, PIN_FILES)
        for path, updated in changes.items():
            self.assertIn(self.next_version, updated)
            if path != requirements:
                self.assertNotIn(self.current, updated)
        self.assertIn(f"other-package=={self.current}\n", changes[requirements])

    def test_dry_run_reports_the_plan_without_writing_or_publishing(self):
        sources = self.versions({self.next_version: [self.wheel]}, {self.next_version: {}})
        before = {name: (self.root / name).read_bytes() for name in PIN_FILES}
        output = io.StringIO()
        with patch.object(track_mujoco, "publish") as publish, contextlib.redirect_stdout(output):
            track_mujoco.run(self.root, "", True, sources.get)
        self.assertIn(f"{self.current} → {self.next_version}", output.getvalue())
        self.assertIn("mjviz/__init__.py", output.getvalue())
        self.assertEqual({name: (self.root / name).read_bytes() for name in PIN_FILES}, before)
        publish.assert_not_called()

    def test_plans_another_update_after_applying_a_bump(self):
        for path, content in track_mujoco.plan_changes(self.root, self.next_version).items():
            path.write_text(content)
        major, minor, _ = track_mujoco.version_key(self.next_version)
        following_version = f"{major}.{minor + 1}.0"
        sources = self.versions({following_version: [self.wheel]}, {following_version: {}})
        with patch.object(track_mujoco, "publish") as publish:
            track_mujoco.run(self.root, "", False, sources.get)
        publish.assert_called_once()
        _, latest, _, body, changes = publish.call_args.args
        self.assertEqual(latest, following_version)
        self.assertIn(f"{self.next_version} → {following_version}", body)
        self.assertIn("doc/PROTOCOL.md", body)
        self.assertIn("ros-jazzy-mujoco-vendor", body)
        self.assertIn("@mujoco/mujoco", body)
        self.assertEqual({str(path.relative_to(self.root)) for path in changes}, PIN_FILES)
        self.assertEqual(track_mujoco.read_pin(changes[self.root / "requirements.txt"]), following_version)

    def test_override_cannot_publish_a_downgrade(self):
        sources = self.versions({self.current: [self.wheel]}, {self.current: {}})
        output = io.StringIO()
        with patch.object(track_mujoco, "publish") as publish, contextlib.redirect_stdout(output):
            track_mujoco.run(self.root, "0.0.0", False, sources.get)
        self.assertIn("No newer shared release", output.getvalue())
        publish.assert_not_called()

    def test_invalid_pin_stops_before_any_files_are_written(self):
        probe = self.root / "script/ci/stream_probe.py"
        probe.write_text(probe.read_text().replace(self.current, self.next_version))
        with self.assertRaisesRegex(ValueError, "script/ci/stream_probe.py"):
            track_mujoco.plan_changes(self.root, self.next_version)
        self.assertIn(f"mujoco=={self.current}", (self.root / "requirements.txt").read_text())
