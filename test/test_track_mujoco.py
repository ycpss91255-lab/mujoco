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
CURRENT = "3.12.0"
NEXT = "3.13.0"


class TrackMujocoTest(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        for name in PIN_FILES:
            target = self.root / name
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(ROOT / name, target)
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
                NEXT: [self.wheel],
                "3.14.0": [self.wheel],
                "3.15.0": [self.wheel],
                "3.16.0": [{**self.wheel, "yanked": True}],
                "3.17.0": [{"packagetype": "sdist", "yanked": False}],
                "3.18.0rc1": [self.wheel],
            },
            {
                "3.9.9": {},
                NEXT: {},
                "3.15.0": {"prerelease": True},
                "3.16.0": {},
                "3.17.0": {},
            },
        )
        self.assertEqual(track_mujoco.latest_release(CURRENT, sources.get), NEXT)

    def test_updates_all_pins_and_preserves_other_versions(self):
        requirements = self.root / "requirements.txt"
        with requirements.open("a") as stream:
            stream.write(f"other-package=={CURRENT}\n")
        changes = track_mujoco.plan_changes(self.root, NEXT)
        self.assertEqual({str(path.relative_to(self.root)) for path in changes}, PIN_FILES)
        for path, updated in changes.items():
            self.assertIn(NEXT, updated)
            if path != requirements:
                self.assertNotIn(CURRENT, updated)
        self.assertIn(f"other-package=={CURRENT}\n", changes[requirements])

    def test_dry_run_reports_the_plan_without_writing_or_publishing(self):
        sources = self.versions({NEXT: [self.wheel]}, {NEXT: {}})
        before = {name: (self.root / name).read_bytes() for name in PIN_FILES}
        output = io.StringIO()
        with patch.object(track_mujoco, "publish") as publish, contextlib.redirect_stdout(output):
            track_mujoco.run(self.root, "", True, sources.get)
        self.assertIn(f"{CURRENT} → {NEXT}", output.getvalue())
        self.assertIn("mjviz/__init__.py", output.getvalue())
        self.assertEqual({name: (self.root / name).read_bytes() for name in PIN_FILES}, before)
        publish.assert_not_called()

    def test_override_cannot_publish_a_downgrade(self):
        older = "3.11.0"
        sources = self.versions({older: [self.wheel]}, {older: {}})
        output = io.StringIO()
        with patch.object(track_mujoco, "publish") as publish, contextlib.redirect_stdout(output):
            track_mujoco.run(self.root, "3.10.0", False, sources.get)
        self.assertIn("No newer shared release", output.getvalue())
        publish.assert_not_called()

    def test_invalid_pin_stops_before_any_files_are_written(self):
        probe = self.root / "script/ci/stream_probe.py"
        probe.write_text(probe.read_text().replace(CURRENT, "3.11.0"))
        with self.assertRaisesRegex(ValueError, "script/ci/stream_probe.py"):
            track_mujoco.plan_changes(self.root, NEXT)
        self.assertIn(f"mujoco=={CURRENT}", (self.root / "requirements.txt").read_text())
