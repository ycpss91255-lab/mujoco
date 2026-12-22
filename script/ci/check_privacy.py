from pathlib import Path
import re
import subprocess
import sys

FAKE_ACCOUNTS = {
    "alice", "bob", "demo", "demo.user", "example", "root", "runner", "user", "ubuntu", "nobody", "upstream",
}
SYSTEM_GROUPS = {"adm", "audio", "dialout", "dip", "cdrom", "floppy", "plugdev", "sudo", "video"}
IMAGE_NAMESPACES = {
    "local", "ycpss91255-lab", "library", "ros", "osrf", "nvidia", "my",
    "claude-r4verify", "claude-verify", "codex-r5", "codex-r5sim-679669",
    "parity-codex-679669", "parity-rv-codex",
}
RESOURCE_OWNERS = {
    "claude-r14-mujoco", "claude-r4verify", "codex-r5sim-679669", "mujoco-checkout-smoke",
    "mujoco-51", "mujoco-52", "mujoco-codex", "mujoco-parity", "mujoco-viewer", "verify-r11-claude",
}
REGISTRIES = {"docker.io", "ghcr.io", "nvcr.io"}
ACCOUNT = r"[a-zA-Z0-9_][a-zA-Z0-9_.-]*"
PUBLIC_EMAIL = "54975526+ycpss91255@users.noreply.github.com"
EXAMPLE_DOMAINS = {"example.com", "example.net", "example.org"}
EMAIL = re.compile(r"(?<![\w.+%-])[\w.+%-]+@(?:[\w-]+\.)+[a-zA-Z]{2,}\b(?!@|\.[\w-])")
EXAMPLE_IDENTITY = re.compile(
    r"(?i)(?:\bcopyright\s+(?:(?:©|\(c\))\s*)?\d{4}(?:\s*[-–]\s*\d{4})?,?\s+"
    r"""|\b(?:maintainer|author)\s*=\s*["']"""
    r"|<(?:maintainer|author)\b[^>]*>\s*)"
    + "(" + ACCOUNT + ")"
)
SCRATCH = re.compile(re.escape("/tmp/" + "claude-"))
HOME = re.compile(r"/home/(" + ACCOUNT + r")(?![\w.-])")
IDENTITY = re.compile(
    r"""(?ix)(?:\b(user|username|user_name|user_group|group|docker_hub_user|hub|owner)=\s*["']?|
    "user"\s*:\s*"|\b(?:uid|gid)=\d+\(|
    \]\s+user\s*:\s+|\$\{USER_(?:NAME|GROUP)\}\s*=\s*)
    (""" + ACCOUNT + r""")(?=$|[\s"'\x60,;)\]])"""
)
ACCOUNT_VALUE = r"(?:\$\{USER_(?:NAME|GROUP)\}|" + ACCOUNT + r")"
QUOTED_ACCOUNT = r"""["']?(""" + ACCOUNT_VALUE + r""")["']?"""
PROMPT = re.compile(r"(?<![\w.@-])(" + ACCOUNT + r")@[\w.-]+:[^\s`]*[#$](?=\s|$)")
CHOWN = re.compile(
    r"(?:\bCOPY\b[^\n]*?\s--chown=|\bchown\s+(?:-R\s+)?)"
    + QUOTED_ACCOUNT + ":" + QUOTED_ACCOUNT + r"(?=\s|$)"
)
ACCOUNT_COMMANDS = (
    re.compile(r"\b(?:groupmod\s+-n|usermod\s+-l)\s+" + QUOTED_ACCOUNT + r"(?=\s|$)"),
    re.compile(r"\b(?:groupadd|useradd)\s+(?:[^;&|]*?\s)?" + QUOTED_ACCOUNT + r"(?=\s*(?:[;&|]|$))"),
    re.compile(r"\becho\s+" + QUOTED_ACCOUNT + r"\s+ALL=\(ALL\)"),
)
GROUP_ENTRY = re.compile(r"\d+\((" + ACCOUNT + r")\)")
GROUP_ITEM = r"\d+\(" + ACCOUNT + r"\)"
GROUP_LIST = re.compile(r"\bgroups=(" + GROUP_ITEM + r"(?:," + GROUP_ITEM + r")*)")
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
BUILD_IMAGE = re.compile(
    r"(?:\bimage\s*/\s*tag\s*:\s*|\b(?:Image|naming to|unpacking to)\s+)"
    r"((?:[a-z0-9][a-z0-9._-]*(?::\d+)?/)+)[a-z0-9][a-z0-9._-]*(?=\s|$)"
)
SOURCE_LOCATION = re.compile(r"(?:\d+(?:-\d+)?|L\d+(?:-L\d+)?)\.?$")
SOURCE_SUFFIXES = {".sh", ".bash", ".py", ".mjs", ".js", ".ts", ".yaml", ".yml", ".md", ".run", ".toml", ".cpp", ".xml", ".example"}


def allowed_image_namespace(prefix, allowed):
    namespace, *rest = prefix.rstrip("/").split("/")
    if namespace in REGISTRIES or namespace.partition(":")[0] == "localhost":
        return not rest or rest[0] in allowed
    return namespace in allowed


def unexpected_images(line):
    for match in IMAGE.finditer(line):
        prefix, image, tag = match.groups()
        if allowed_image_namespace(prefix, IMAGE_NAMESPACES):
            continue
        if Path(image).suffix in SOURCE_SUFFIXES and SOURCE_LOCATION.fullmatch(tag):
            continue
        if match.group() == "no/always/unless-stopped/on-failure/on-failure:N":
            continue
        yield match


def build_accounts(line):
    yield from PROMPT.findall(line)
    for owners in CHOWN.findall(line):
        yield from owners
    for pattern in ACCOUNT_COMMANDS:
        yield from pattern.findall(line)


def violations(line, example=False):
    for address in EMAIL.findall(line):
        if address != PUBLIC_EMAIL and address.split("@")[1].lower() not in EXAMPLE_DOMAINS:
            yield "email"
    if example and any(name not in FAKE_ACCOUNTS | {"ycpss91255"} for name in EXAMPLE_IDENTITY.findall(line)):
        yield "user identity"
    if SCRATCH.search(line):
        yield "scratch path"
    if any(name not in FAKE_ACCOUNTS for name in HOME.findall(line)):
        yield "home path"
    if any(unexpected_images(line)):
        yield "image namespace"
    elif any(not allowed_image_namespace(prefix, IMAGE_NAMESPACES | FAKE_ACCOUNTS)
             for prefix in BUILD_IMAGE.findall(line)):
        yield "image namespace"
    if unexpected_identity(line):
        yield "user identity"
    owners = OWNERS.match(line) or PROCESS_OWNER.match(line)
    if owners and any(name not in FAKE_ACCOUNTS and not name.isdecimal() for name in owners.groups()):
        yield "file ownership"


def unexpected_identity(line):
    for field, name in IDENTITY.findall(line):
        allowed = FAKE_ACCOUNTS
        if field.lower() in {"docker_hub_user", "hub"}:
            allowed = allowed | IMAGE_NAMESPACES
        elif field.lower() == "owner":
            allowed = allowed | RESOURCE_OWNERS
        if name.lower() not in allowed:
            return True
    allowed_build_accounts = FAKE_ACCOUNTS | {"${USER_NAME}", "${USER_GROUP}"}
    if any(name not in allowed_build_accounts and not name.isdecimal() for name in build_accounts(line)):
        return True
    return any(name not in FAKE_ACCOUNTS | SYSTEM_GROUPS
               for groups in GROUP_LIST.findall(line) for name in GROUP_ENTRY.findall(groups))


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
            for category in violations(line, name.startswith("example/")):
                print(f"{name}:{number}: {category}", file=sys.stderr)
                matches += 1
    print(f"Privacy check scanned {scanned} tracked text files and found {matches} violations.")
    return int(bool(matches))


if __name__ == "__main__":
    sys.exit(main())
