# bnmopendata

**Status:** Active · **Updated:** 2026-12-01 by the repo rename

Exploring Bank Negara Malaysia open data (data.bnm.gov.my).
Its first part is an MCP server that lets an LLM client read BNM statistics.

## Run it

| Task    | Command                                                      |
| ------- | ------------------------------------------------------------ |
| install | `uv sync`                                                    |
| run     | `uv run bnm-open-data-mcp` (users: `uvx --from https://github.com/dzaffren/bnmopendata/archive/refs/heads/main.zip bnm-open-data-mcp`) |
| test    | `uv run pytest`                                              |
| lint    | not set up                                                   |

## Where things are

- `src/bnm_open_data_mcp/server.py`: the MCP server and its tools, over stdio.
- `src/bnm_open_data_mcp/bnm.py`: fetches and reads datasets from data.bnm.gov.my.
- `src/bnm_open_data_mcp/catalogue.py`: reads the catalogue page and searches it.
- `src/bnm_open_data_mcp/metadata.py`: reads a dataset page's metadata: columns, units and methodology.
- `tests/`: live tests against data.bnm.gov.my, and the e2e test that runs the built wheel.
- `.github/workflows/`: CI on each push, the weekly full-catalogue and listing checks, and the release on a `v*` tag: PyPI, then the MCP Registry.
- `server.json` and `scripts/check_versions.py`: the MCP Registry entry, and the check that the tag, `pyproject.toml` and `server.json` agree.

## Slices

| Slice        | Status  | What it does                                                                                       |
| ------------ | ------- | -------------------------------------------------------------------------------------------------- |
| read-dataset | Shipped | An LLM client reads the latest rows of any data.bnm.gov.my dataset by its slug, with the source attached. |
| find-dataset | Shipped | An LLM finds the right data.bnm.gov.my dataset from the words in a plain question, then reads it with `read_dataset`. |
| registry-listing | Shipped | Each release lists the server in the official MCP Registry as "BNM Open Data (unofficial)", and a check confirms it installs and answers. |
| filter-rows | Shipped | `read_dataset` takes a date range and column filters, so the LLM reads only the rows a question needs. |
| explain-dataset | Shipped | A new tool, `explain_dataset`, tells the LLM what each column of a dataset means, its unit and its codes, and how BNM compiles the data. |
| local-install | Shipped | The README gives one command that installs the server from the GitHub zip of main, with only uv on the machine. |

## More

README.md · docs/ARCHITECTURE.md · DECISIONS.md · CHANGELOG.md
