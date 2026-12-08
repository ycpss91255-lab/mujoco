import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LANGUAGES = ("English", "繁體中文", "简体中文", "日本語")


def test_readme_heading_parity():
    groups = [
        ([ROOT / "README.md", *sorted((ROOT / "doc").glob("README.*.md"))],
         ["prerequisites", "run", "scenes-and-drivers", "python-output", "stream-configuration",
          "upstream-distribution", "stopping-a-workload", "caches", "physics", "related-repositories",
          "container-permissions", "smoke-tests", "testing-toolkit", "pr-checklist"]),
        ([ROOT / "example/README.md", *sorted((ROOT / "example").glob("README.*.md"))],
         ["camera-bot", "pendulum", "warehouse-pushback"]),
        ([ROOT / "example/ros2/README.md", *sorted((ROOT / "example/ros2").glob("README.*.md"))],
         ["topics", "prerequisites", "build", "lint-and-test", "run-with-mujoco",
          "make-it-yours", "license", "translations"]),
    ]
    for files, expected in groups:
        assert len(files) == 4
        for file in files:
            text = file.read_text()
            assert re.findall(r'^<a id="([^"]+)"></a>\s*\n## ', text, re.M) == expected, file
            assert len(re.findall(r"^## ", text, re.M)) == len(expected), file
            for language in LANGUAGES:
                link = re.search(rf"\[{language}\]\(([^)]+)\)", text)
                assert link and (file.parent / link[1]).is_file(), (file, language)


def test_physics_documentation():
    for suffix in ("", ".zh-TW", ".zh-CN", ".ja"):
        readme = ROOT / (f"doc/README{suffix}.md" if suffix else "README.md")
        context = ROOT / f"doc/CONTEXT{suffix}.md"
        decisions = {
            ROOT / f"doc/adr/0005-mjcf-physics-options{suffix}.md",
            ROOT / f"doc/adr/0006-physics-and-stream-timing{suffix}.md",
        }
        for source, targets in ((readme, {context}), (context, decisions)):
            links = {
                (source.parent / path).resolve()
                for path in re.findall(r"\]\(([^)]+\.md)\)", source.read_text())
            }
            for target in sorted(targets):
                assert target in links and target.is_file(), (source, target)

        for file in (context, *sorted(decisions)):
            for language in LANGUAGES:
                link = re.search(rf"\[{language}\]\(([^)]+)\)", file.read_text())
                assert link and (file.parent / link[1]).is_file(), (file, language)
