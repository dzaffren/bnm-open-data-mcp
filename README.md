# BNMOpenDataMCP

<!-- zuko:start — generated from OVERVIEW.md; edit that file, not this block -->

## What it does

An MCP server for Bank Negara Malaysia open data (data.bnm.gov.my).
It lets an LLM client read BNM statistics.

## Features

Nothing shipped yet

## Docs

- [Overview](OVERVIEW.md)
- [Architecture](docs/ARCHITECTURE.md)
- [Decisions](DECISIONS.md)
- [Changelog](CHANGELOG.md)

<!-- zuko:end -->

## Install

```sh
claude mcp add bnm-open-data -- uvx bnm-open-data-mcp
```

No API key is needed. The first start downloads about 50 MB, mostly `pyarrow`. On a slow line, install it ahead of time with `uv tool install bnm-open-data-mcp`.

## Tools

- `read_dataset`: the newest rows of one dataset by its slug, such as `fx_turnover_daily`, with its name, URL and latest data date.

## Source

Source: Bank Negara Malaysia. Data from [data.bnm.gov.my](https://data.bnm.gov.my), under its [terms of use](https://data.bnm.gov.my/terms-of-use).

This project is not affiliated with or endorsed by Bank Negara Malaysia.
