"""Stop a release when the tag, pyproject.toml and server.json disagree on the version.

Usage: python scripts/check_versions.py v0.2.0
"""

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).parent.parent


def check(tag: str, pyproject: str, server_json: str) -> str | None:
    """Return the mismatch message, or None when every version agrees."""
    tag_version = tag.removeprefix("v")
    pyproject_version = re.search(r'^version = "(.+)"$', pyproject, re.M)[1]
    server = json.loads(server_json)
    package_versions = {package["version"] for package in server["packages"]}

    if {tag_version, server["version"], *package_versions} == {pyproject_version}:
        return None
    message = f"Version mismatch: tag {tag_version}, pyproject.toml {pyproject_version}, server.json {server['version']}"
    if package_versions != {server["version"]}:
        message += f", server.json package {', '.join(sorted(package_versions))}"
    return message


if __name__ == "__main__":
    message = check(sys.argv[1], (ROOT / "pyproject.toml").read_text(), (ROOT / "server.json").read_text())
    if message:
        sys.exit(message)
