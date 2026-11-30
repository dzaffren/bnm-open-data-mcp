# BNMOpenDataMCP

**Status:** Active · **Updated:** 2026-11-30 by /ship find-dataset

An MCP server for Bank Negara Malaysia open data (data.bnm.gov.my).
It lets an LLM client read BNM statistics.

## Run it

| Task    | Command                                                      |
| ------- | ------------------------------------------------------------ |
| install | `uv sync`                                                    |
| run     | `uv run bnm-open-data-mcp` (users: `uvx bnm-open-data-mcp`) |
| test    | `uv run pytest`                                              |
| lint    | not set up                                                   |

## Where things are

- `src/bnm_open_data_mcp/server.py`: the MCP server and its tools, over stdio.
- `src/bnm_open_data_mcp/bnm.py`: fetches and reads datasets from data.bnm.gov.my.
- `src/bnm_open_data_mcp/catalogue.py`: reads the catalogue page and searches it.
- `tests/`: live tests against data.bnm.gov.my, and the e2e test that runs the built wheel.
- `.github/workflows/`: CI on each push, the weekly full-catalogue test, and the PyPI publish on a `v*` tag.

## Slices

| Slice        | Status  | What it does                                                                                       |
| ------------ | ------- | -------------------------------------------------------------------------------------------------- |
| read-dataset | Shipped | An LLM client reads the latest rows of any data.bnm.gov.my dataset by its slug, with the source attached. |
| find-dataset | Shipped | An LLM finds the right data.bnm.gov.my dataset from the words in a plain question, then reads it with `read_dataset`. |

## More

README.md · docs/ARCHITECTURE.md · DECISIONS.md · CHANGELOG.md
