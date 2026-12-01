# BNMOpenDataMCP

<!-- mcp-name: io.github.dzaffren/bnm-open-data-mcp -->

<!-- zuko:start — generated from OVERVIEW.md; edit that file, not this block -->

## What it does

An MCP server for Bank Negara Malaysia open data (data.bnm.gov.my).
It lets an LLM client read BNM statistics.

## Install and run

| Task    | Command                                                                                                                                      |
| ------- | -------------------------------------------------------------------------------------------------------------------------------------------- |
| install | `uv sync`                                                                                                                                    |
| run     | `uv run bnm-open-data-mcp` (users: `uvx --from https://github.com/dzaffren/bnm-open-data-mcp/archive/refs/heads/main.zip bnm-open-data-mcp`) |
| test    | `uv run pytest`                                                                                                                              |
| lint    | not set up                                                                                                                                   |

## Features

- An LLM client reads the latest rows of any data.bnm.gov.my dataset by its slug, with the source attached.
- An LLM finds the right data.bnm.gov.my dataset from the words in a plain question, then reads it with `read_dataset`.
- Each release lists the server in the official MCP Registry as "BNM Open Data (unofficial)", and a check confirms it installs and answers.
- `read_dataset` takes a date range and column filters, so the LLM reads only the rows a question needs.
- A new tool, `explain_dataset`, tells the LLM what each column of a dataset means, its unit and its codes, and how BNM compiles the data.
- The README gives one command that installs the server from the GitHub zip of main, with only uv on the machine.

## Docs

- [Overview](OVERVIEW.md)
- [Architecture](docs/ARCHITECTURE.md)
- [Decisions](DECISIONS.md)
- [Changelog](CHANGELOG.md)

<!-- zuko:end -->

## Install

```sh
claude mcp add bnm-open-data -- uvx --from https://github.com/dzaffren/bnm-open-data-mcp/archive/refs/heads/main.zip bnm-open-data-mcp
```

You need only uv: no API key and no git. The first start downloads about 50 MB, mostly `pyarrow`. On a slow line, install it ahead of time with `uv tool install https://github.com/dzaffren/bnm-open-data-mcp/archive/refs/heads/main.zip`.

To get the newest code from main, run this once. It starts the server, so press Ctrl+C to stop it.

```sh
uvx --refresh --from https://github.com/dzaffren/bnm-open-data-mcp/archive/refs/heads/main.zip bnm-open-data-mcp
```

If you installed it ahead of time with `uv tool install`, `--refresh` keeps the installed copy. Run this instead:

```sh
uv tool install --reinstall https://github.com/dzaffren/bnm-open-data-mcp/archive/refs/heads/main.zip
```

## Tools

- `find_dataset`: datasets that match your words, such as `international reserves`, with each slug, title, frequency and dates. With no words, it lists the 35 catalogue sections.
- `read_dataset`: the newest rows of one dataset by its slug, such as `fx_turnover_daily`, with its name, URL and latest data date. Give `start_date` and `end_date` (`YYYY`, `YYYY-MM` or `YYYY-MM-DD`) and `filters`, such as `{"weight": "one_oz"}`, to read only the rows you need.
- `explain_dataset`: what each column of one dataset means, its unit and its codes, with BNM's methodology, status, update times and citation.

## Source

Source: Bank Negara Malaysia. Data from [data.bnm.gov.my](https://data.bnm.gov.my), under its [terms of use](https://data.bnm.gov.my/terms-of-use).

This project is not affiliated with or endorsed by Bank Negara Malaysia.
