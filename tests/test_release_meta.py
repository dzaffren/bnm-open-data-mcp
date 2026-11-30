import importlib.util
import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).parent.parent
SCRIPT = ROOT / "scripts" / "check_versions.py"

_spec = importlib.util.spec_from_file_location("check_versions", SCRIPT)
check_versions = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(check_versions)

PYPROJECT = '[project]\nname = "bnm-open-data-mcp"\nversion = "{}"\n'
SERVER_JSON = '{{"version": "{}", "packages": [{{"version": "{}"}}]}}'


def test_version_mismatch_message():
    message = check_versions.check("v0.2.0", PYPROJECT.format("0.2.0"), SERVER_JSON.format("0.1.0", "0.1.0"))

    assert message == "Version mismatch: tag 0.2.0, pyproject.toml 0.2.0, server.json 0.1.0"


def test_version_mismatch_in_package():
    message = check_versions.check("v0.2.0", PYPROJECT.format("0.2.0"), SERVER_JSON.format("0.2.0", "0.1.0"))

    assert message == "Version mismatch: tag 0.2.0, pyproject.toml 0.2.0, server.json 0.2.0, server.json package 0.1.0"


def test_versions_agree():
    assert check_versions.check("v0.2.0", PYPROJECT.format("0.2.0"), SERVER_JSON.format("0.2.0", "0.2.0")) is None


def test_repo_versions_agree():
    version = re.search(r'^version = "(.+)"$', (ROOT / "pyproject.toml").read_text(), re.M)[1]

    ok = subprocess.run([sys.executable, SCRIPT, f"v{version}"], capture_output=True, text=True)
    bad = subprocess.run([sys.executable, SCRIPT, "v9.9.9"], capture_output=True, text=True)

    assert ok.returncode == 0, ok.stderr
    assert bad.returncode == 1
    assert bad.stderr.strip() == f"Version mismatch: tag 9.9.9, pyproject.toml {version}, server.json {version}"


def test_mcp_name_matches():
    name = json.loads((ROOT / "server.json").read_text())["name"]
    match = re.search(r"^<!-- mcp-name: (\S+) -->$", (ROOT / "README.md").read_text(), re.M)
    readme_name = match[1] if match else None

    assert readme_name == name, f"README mcp-name is {readme_name}, but server.json name is {name}."
