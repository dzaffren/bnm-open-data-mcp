import json
import re
from pathlib import Path

ROOT = Path(__file__).parent.parent


def test_mcp_name_matches():
    name = json.loads((ROOT / "server.json").read_text())["name"]
    match = re.search(r"^<!-- mcp-name: (\S+) -->$", (ROOT / "README.md").read_text(), re.M)
    readme_name = match[1] if match else None

    assert readme_name == name, f"README mcp-name is {readme_name}, but server.json name is {name}."
