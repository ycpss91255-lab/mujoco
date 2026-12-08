from pathlib import Path
import re
import subprocess
import sys

FAKE_ACCOUNTS = {"alice", "bob", "example", "root", "runner", "user", "ubuntu", "nobody"}
IMAGE_NAMESPACES = {
    "local", "ycpss91255-lab", "library", "ros", "osrf", "nvidia", "my",
    "claude-r4verify", "claude-verify", "codex-r5", "codex-r5sim-679669",
    "parity-codex-679669", "parity-rv-codex",
}
RESOURCE_OWNERS = {
    "claude-r14-mujoco", "claude-r4verify", "codex-r5sim-679669", "mujoco-checkout-smoke",
    "mujoco-codex", "mujoco-parity", "mujoco-viewer", "verify-r11-claude",
}
REGISTRIES = {"docker.io", "ghcr.io", "nvcr.io"}
ACCOUNT = r"[a-zA-Z0-9_][a-zA-Z0-9_.-]*"
SCRATCH = re.compile(re.escape("/tmp/" + "claude-"))
HOME = re.compile(r"/home/(" + ACCOUNT + r")(?![\w.-])")
IDENTITY = re.compile(
    r"""(?ix)(?:\b(user|username|group|docker_hub_user|hub|owner)=\s*["']?|
    "user"\s*:\s*"|\b(?:uid|gid)=\d+\(|
    \]\s+user\s*:\s+|\$\{USER_(?:NAME|GROUP)\}\s*=\s*)
    (""" + ACCOUNT + r""")(?=$|[\s"'\x60,;)\]])"""
)
OWNERS = re.compile(r"^\s*[-dlcbps][rwxstST-]{9}[.+@]?\s+\d+\s+(\S+)\s+(\S+)")
PROCESS_OWNER = re.compile(
    r"^\s*(" + ACCOUNT + r")\s+\d+\s+(?:"
    r"\d+\s+\d+\s+\d{2}:\d{2}\s+\S+\s+\d{2}:\d{2}:\d{2}\s|"
    r"\d+(?:\.\d+)?\s+\d+(?:\.\d+)?\s+\d+\s+\d+\s+\S+\s+\S+\s+\S+\s+\d+:\d{2}\s)"
)
IMAGE = re.compile(
    r"(?<![\w./:@-])((?:[a-z0-9][a-z0-9._-]*(?::\d+)?/)+)"
    r"([a-z0-9][a-z0-9._-]*):([\w][\w.-]*)"
)
SOURCE_LOCATION = re.compile(r"(?:\d+(?:-\d+)?|L\d+(?:-L\d+)?)\.?$")
SOURCE_SUFFIXES = {".sh", ".bash", ".py", ".mjs", ".js", ".ts", ".yaml", ".yml", ".md", ".run", ".toml", ".cpp", ".xml", ".example"}


def unexpected_images(line):
    for match in IMAGE.finditer(line):
        prefix, image, tag = match.groups()
        namespaces = prefix.rstrip("/").split("/")
        if namespaces[0] in REGISTRIES:
            if len(namespaces) == 1:
                continue
            namespaces = namespaces[1:]
        if namespaces[0] in IMAGE_NAMESPACES:
            continue
        if Path(image).suffix in SOURCE_SUFFIXES and SOURCE_LOCATION.fullmatch(tag):
            continue
        if match.group() == "no/always/unless-stopped/on-failure/on-failure:N":
            continue
        yield match


def violations(line):
    if SCRATCH.search(line):
        yield "scratch path"
    if any(name not in FAKE_ACCOUNTS for name in HOME.findall(line)):
        yield "home path"
    if any(unexpected_images(line)):
        yield "image namespace"
    for field, name in IDENTITY.findall(line):
        allowed = FAKE_ACCOUNTS
        if field.lower() in {"docker_hub_user", "hub"}:
            allowed = allowed | IMAGE_NAMESPACES
        elif field.lower() == "owner":
            allowed = allowed | RESOURCE_OWNERS
        if name.lower() not in allowed:
            yield "user identity"
            break
    owners = OWNERS.match(line) or PROCESS_OWNER.match(line)
    if owners and any(name not in FAKE_ACCOUNTS and not name.isdecimal() for name in owners.groups()):
        yield "file ownership"


def main():
    root = Path(subprocess.check_output(["git", "rev-parse", "--show-toplevel"], text=True).rstrip("\n"))
    tracked = subprocess.check_output(
        ["git", "ls-files", "-z", "--", ".", ":(exclude,top).base"], cwd=root,
    )
    matches = 0
    scanned = 0
    for name in tracked.decode(errors="surrogateescape").split("\0"):
        if not name:
            continue
        path = root / name
        if path.is_symlink():
            content = str(path.readlink()).encode(errors="surrogateescape")
        elif path.is_file():
            content = path.read_bytes()
        else:
            continue
        if b"\0" in content:
            continue
        scanned += 1
        for number, line in enumerate(content.decode(errors="replace").splitlines(), 1):
            for category in violations(line):
                print(f"{name}:{number}: {category}", file=sys.stderr)
                matches += 1
    print(f"Privacy check scanned {scanned} tracked text files and found {matches} violations.")
    return int(bool(matches))


if __name__ == "__main__":
    sys.exit(main())
