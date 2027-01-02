from collections import Counter
import csv
import re
from pathlib import Path
from urllib.parse import unquote, urlsplit

import pytest

ROOT = Path(__file__).resolve().parents[1]
LANGUAGES = ("English", "繁體中文", "简体中文", "日本語")


def heading_ids(text):
    return re.findall(r'^<a id="([^"]+)"></a>\s*\n## ', text, re.M)


def test_readme_heading_parity():
    groups = [
        ([ROOT / "README.md", *sorted((ROOT / "doc").glob("README.*.md"))],
         ["prerequisites", "release-image", "run", "scenes-and-drivers", "python-output", "stream-configuration",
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
            assert heading_ids(text) == expected, file
            assert len(re.findall(r"^## ", text, re.M)) == len(expected), file
            for language in LANGUAGES:
                link = re.search(rf"\[{language}\]\(([^)]+)\)", text)
                assert link and (file.parent / link[1]).is_file(), (file, language)


@pytest.mark.parametrize("path", ("CONTRIBUTING.md", ".github/pull_request_template.md"))
def test_contribution_file_exists(path):
    assert (ROOT / path).is_file(), path


def test_contributing_guide():
    guide = ROOT / "CONTRIBUTING.md"
    text = guide.read_text()
    rule = re.search(r"^## No code comments\n(.*?)(?=^## |\Z)", text, re.M | re.S)
    assert rule
    assert "free of comments" in rule[1]
    assert "why the change is needed in the commit message" in rule[1]
    for exception in (
        "# managed by template (do not remove)",
        ".gitignore",
        ".dockerignore",
        ".gitattributes",
        "Dockerfile",
        ".github/workflows/base-version-monitor.yaml",
        ".base/",
    ):
        assert f"`{exception}`" in rule[1], exception
    assert "rebase on or merge the latest `origin/main`" in text
    assert "`dry_run`" in text
    assert "Allow GitHub Actions to create and approve pull requests" in text
    links = re.findall(r"\[[^\]]+\]\(([^)]+)\)", text)
    for link in links:
        url = urlsplit(link)
        if url.scheme or url.netloc or url.path.startswith("/"):
            continue
        target = guide.parent / unquote(url.path) if url.path else guide
        assert target.exists(), link
        if url.fragment:
            text = target.read_text()
            anchors = set(heading_ids(text))
            anchors.update(
                re.sub(r"[^\w -]", "", heading.lower()).replace(" ", "-")
                for heading in re.findall(r"^#{1,6} (.+)$", text, re.M)
            )
            assert unquote(url.fragment) in anchors, link

    assert {
        "doc/test/TEST.md",
        "doc/test/TEST.md#measure-browser-frame-and-stream-rates",
        ".github/workflows/base-version-monitor.yaml",
        ".github/workflows/bot-mujoco-version.yaml",
    } <= set(links)


@pytest.mark.parametrize("script", ("script/checkout_identity.sh", "script/ci/unit.sh"))
def test_contributing_command_scripts(script):
    guide = (ROOT / "CONTRIBUTING.md").read_text()
    assert re.search(rf"(?:^|\s)(?:\./)?{re.escape(script)}(?:\s|$)", guide), script
    assert (ROOT / script).is_file(), script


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


def test_rc1_changelog():
    changelog = (ROOT / "doc/changelog/CHANGELOG.md").read_text()
    assert changelog.count("## Unreleased") == 1
    assert changelog.index("## Unreleased") < changelog.index("## v0.1.0-rc1")
    release = changelog.split("## v0.1.0-rc1", 1)[1].split("\n## ", 1)[0]
    assert "GHCR" in release
    assert "scoped local checks" in release
    assert "pendulum with a mesh" in release


@pytest.mark.parametrize("readme", sorted((ROOT / "example").glob("README*.md")), ids=lambda p: p.name)
def test_warehouse_rate_measurements(readme):
    text = readme.read_text()
    section = text.split('id="warehouse-sensors"', 1)[1].split("```", 1)[0]
    context = section.split("|", 1)[0]
    for condition in ("cr-server-002", "llvmpipe", "v0.1.0-rc4"):
        assert condition in context
    loop = text.split("for topic in ", 1)[1].split(";", 1)[0].split()
    evidence = ROOT / "doc/verification/evidence/ros-rc4/receipts.csv"
    with evidence.open() as stream:
        counts = Counter((row["topic"], row["run"]) for row in csv.DictReader(stream))
    for topic in ("/robot_camera_color/image_raw", "/robot_camera_depth/image_raw",
                  "/robot_chassis/scan", "/robot_imu/data"):
        assert topic in loop
        rates = [counts[topic, run] / 10 for run in ("1", "2", "3")]
        independent = counts[topic, "independent"] / 10
        assert min(*rates, independent) > 0
        assert f"| `{topic}` | {min(rates):.1f}–{max(rates):.1f} | {independent:.1f} |" in section
    assert "orientation_covariance[0] = -1" in section
    assert "warehouse-preview.mp4" in section


@pytest.mark.parametrize(("name", "scope", "firewall", "loopback", "static", "interfaces"), [
    ("README.md", "protects only", "firewall", "loopback", "only static viewer files", "all interfaces"),
    ("doc/README.ja.md", "のみを保護", "ファイアウォール", "ループバック", "静的ファイルのみ", "全インターフェース"),
    ("doc/README.zh-CN.md", "只保护", "防火墙", "回环", "只提供查看器的静态文件", "所有网络接口"),
    ("doc/README.zh-TW.md", "僅保護", "防火牆", "回送", "僅提供檢視器的靜態檔案", "所有網路介面"),
], ids=["en", "ja", "zh-CN", "zh-TW"])
def test_stream_security(name, scope, firewall, loopback, static, interfaces):
    text = (ROOT / name).read_text()
    stream = text.split('id="stream-configuration"')[1].split('id="upstream-distribution"')[0]
    paragraphs = [" ".join(p.split()) for p in stream.split("\n\n")]
    for terms in (
        ("MJ_WS_AUTH_KEY", "/ws", scope, "/model/manifest.json", "/model/{path}"),
        ("MJ_WS_BIND=all", "network.public_ip", firewall),
        ("MJ_WS_HOST", "MJ_WS_BIND", "network.public_ip", loopback),
        ("SERVE_PORT", "5174", static, interfaces),
    ):
        assert any(all(term in p for term in terms) for p in paragraphs), terms


def test_readme_lidar_parent_body_frame():
    text = (ROOT / "README.md").read_text()
    assert "azimuths in the parent body's XY plane" in text
    assert "hit positions in the parent body frame" in text


@pytest.mark.parametrize(("row_id", "phrases"), [
    ("1.6", ('gpu_mode = "off"', "CPU physics", "NVIDIA GPU")),
    ("1.11", ('shm_size = ""', "16 GiB", "Kit media pipeline")),
    ("2.5", ("SERVE_PORT", "5174", "5173", "Gazebo")),
    ("2.6", ("5174", "Gazebo", "same host")),
    ("2.9", ("no admin key", "no admin channel", "server-to-client", "no connection cap",
             "latest frame per peer")),
    ("2.10", ("MJ_WS_AUTH_KEY", "/ws", "/model/*", "without authentication", "mjviz.v1", "v0.1.0",
              "mjviz.v2", "v0.2", "[#117](https://github.com/ycpss91255-lab/mujoco/issues/117)")),
    ("3.5", ("only `visible`", "Replicator", "ground `usd_path`", "portable subset",
             "`variant`", "sibling MJCF")),
    ("3.7", ("simulator owns the `OutputHub`", "`self.output`", "`setup_output`", "`Output.step`")),
    ("4.6", ("ROS_DOMAIN_ID", ".env.local", "neither simulator", "per checkout")),
    ("6.6", ("GPU runners", "pinned wheel", "mujoco==3.12.0", "no in-image upstream suite")),
])
def test_parity_reason(row_id, phrases):
    lines = (ROOT / "doc/PARITY.md").read_text().splitlines()
    rows = [line for line in lines if line.startswith(f"| {row_id} |")]
    assert len(rows) == 1
    evidence = rows[0].split("|", 3)[3]
    for phrase in phrases:
        assert phrase in evidence


@pytest.mark.parametrize("readme", sorted((ROOT / "example/ros2").glob("README*.md")))
def test_camera_topic_override(readme):
    text = readme.read_text()
    assert "/<namespace>/<camera>_color/image_raw" in text
    assert "/jetbot/" not in text
