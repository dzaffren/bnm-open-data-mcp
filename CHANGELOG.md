# Changelog

All notable changes to this project are documented in this file. The format is based
on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and this project adheres
to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Added

- Read the newest rows of any data.bnm.gov.my dataset by its slug, with the dataset name, its URL, the latest data date and "Source: Bank Negara Malaysia".
- Add it to Claude Code with one command from GitHub, `claude mcp add bnm-open-data -- uvx --from https://github.com/dzaffren/bnm-open-data-mcp/archive/refs/heads/main.zip bnm-open-data-mcp`, with no API key and no git.
- Find a dataset from the words of a question, such as "international reserves", or list the 35 catalogue sections, with `find_dataset`.
- Find and install the server from the official MCP Registry, as `io.github.dzaffren/bnm-open-data-mcp`.
- Read only the rows a question needs: give `read_dataset` a date range, such as `2026-11`, and column values, such as `{"weight": "one_oz"}`.
- Learn what each column of a dataset means, its unit and its codes, and how BNM compiles it, with `explain_dataset`.
