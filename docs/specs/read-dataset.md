# read-dataset

**Version:** v1 · **Status:** Draft · **Type:** Skeleton · **Project type:** API

**Shape doc:** docs/specs/bnm-open-data/shape.md
**Depends on:** None

An LLM client reads the latest rows of any data.bnm.gov.my dataset by its slug, with the source attached, after a one-command install. It is the thinnest working version, so it also sets the stack, the package and CI for the next four slices.

## Brief

_Updated 2026-11-30 by /spec read-dataset pause 1._

**Where we are**

- Pause 1 is written: scope and acceptance.
- The stack is chosen: Python 3.10+, the official MCP SDK, uv, PyPI as `bnm-open-data-mcp`, GitHub Actions and pytest.
- 5 scenarios. The slice test passes.
- 7 open items: 6 resolved, 1 open: what the BNM terms of use require (O3).

**Your call**

- Confirm what the BNM terms of use require (O3). `fits Done when 2`
- Approve pause 1. `detail only`

**Next:** Answer the terms question (O3), then approve pause 1.

## Goal

**Locked:** 2026-11-30, by the user after the read-back. Copied from the shape.

Anyone can ask an LLM about any data.bnm.gov.my dataset and get an answer that cites its source.

Done when:

1. **Full catalogue.** Every dataset in the data.bnm.gov.my catalogue can be read through the MCP.
2. **Cites the source.** Each tool result carries the dataset name, its data.bnm.gov.my URL and its latest data date. _This slice completes it._
3. **One-line install.** A new user adds it to Claude Code with one command and no API key, and the first question works.
4. **In the registry.** It is listed in the official MCP Registry and installs from there.

## Problem

data.bnm.gov.my has 215 datasets, and an LLM client can read none of them. A person who wants the latest daily FX turnover downloads a file from the portal and reads it. The files range from 338 bytes to 225 MB, so a person can't paste most of them into a chat either.

## Slice test

| Check                         | Result                                                                                 |
| ----------------------------- | -------------------------------------------------------------------------------------- |
| Cuts every layer it needs     | yes: MCP tool, fetch from data.bnm.gov.my, PyPI package, CI                            |
| One e2e test walks it         | yes: start the built package over stdio, call `read_dataset` for `fx_turnover_daily`   |
| Worth shipping alone          | yes: a person who knows a slug gets sourced rows in Claude, for 215 datasets           |
| Fits (≤5 scenarios, ≤2 areas) | yes: 5 scenarios, 2 areas (the tool, and packaging with CI)                            |

**Path:** full. This is the first slice, and it adds the stack, the package and CI.

## Stack

Chosen at pause 1 by the user. This is the record for the whole project.

| Choice | Answer |
| --- | --- |
| Language and framework | Python, with the official MCP SDK |
| Lowest Python version | 3.10 |
| Package manager | uv |
| Database or cache | None. Each call fetches fresh from data.bnm.gov.my. |
| Publish target | PyPI, as `bnm-open-data-mcp`. Install: `uvx bnm-open-data-mcp`. |
| CI | GitHub Actions, on each push |
| Test runner | pytest |
| e2e | pytest starts the built package over stdio with the MCP SDK client, and calls the live data.bnm.gov.my |

## User story

As an analyst who knows a dataset's slug, I want Claude to read its latest rows so that I get the figures with their source, and download no file.

## Flow

```mermaid
flowchart LR
    U((Nadia)) -- asks for latest FX turnover --> C[Claude]
    C -- "read_dataset(fx_turnover_daily)" --> M[bnm-open-data-mcp]
    M -- gets title and file --> P[data.bnm.gov.my]
    P -- 2,913 rows --> M
    M -- latest 100 rows + source --> C
    C -- figures, cites BNM --> U
```

Claude calls the tool with a slug, the server gets that dataset from data.bnm.gov.my, and it gives back the latest rows with their source.

## Acceptance criteria

```gherkin
Scenario: Read the latest rows of a small dataset
  Given fx_turnover_daily on data.bnm.gov.my has daily rows from 2015-01-02 to 2026-11-27
  When the caller reads fx_turnover_daily with no limit
  Then the result has the 100 latest rows, and the last row is dated 2026-11-27
  And the result names the dataset "Daily Foreign Exchange Market Turnover"
  And it gives the URL https://data.bnm.gov.my/data-catalogue/fx_turnover_daily
  And it gives the latest data date 2026-11-27
  And it says "Source: Bank Negara Malaysia" with a link to https://data.bnm.gov.my/terms-of-use

Scenario: Read a large dataset that has more rows than the cap
  Given indicative_yields_contributor_daily has 2,468,993 rows, about 465 for each day
  When the caller reads it with a limit of 5,000
  Then the result has the 1,000 latest rows
  And it says the cap is 1,000, the dataset has 2,468,993 rows, and more rows exist

Scenario: Read a dataset with no date column
  Given bond_ratings has 24 rows and no date column
  When the caller reads bond_ratings
  Then the result has all 24 rows
  And the latest data date says "not dated"

Scenario Outline: A read that fails
  Given <state>
  When the caller reads <slug>
  Then the result is the error "<message>"
  And no retry is made

  Examples:
    | state                                       | slug              | message                                              |
    | data.bnm.gov.my has no dataset by that name | fx_turnover_weekly | No dataset named fx_turnover_weekly on data.bnm.gov.my. |
    | data.bnm.gov.my gives no answer in 30 s     | fx_turnover_daily  | data.bnm.gov.my did not answer.                      |

Scenario: Install with one command and read
  Given a new Claude Code with no API key set
  When Nadia runs "claude mcp add bnm-open-data -- uvx bnm-open-data-mcp"
  And she asks Claude for the latest rows of fx_turnover_daily
  Then Claude calls read_dataset and shows rows dated up to 2026-11-27, with "Source: Bank Negara Malaysia"
```

## Scope

**In:** one MCP tool that reads one dataset by slug; the latest 100 rows by default, up to 1,000; the dataset name, URL, latest data date, row count and source line in each result; the two errors above; the PyPI package; CI that runs the tests on each push.

**Out:**

- Search for a dataset by keyword: find-dataset.
- Rows for a date range: filter-rows.
- Variables, units and methodology: explain-dataset.
- The MCP Registry listing: registry-listing.
- A hosted remote URL: not doing (shape O4).
- A cache of downloaded files: not doing for now (O7).

## Open items

| ID | What | Type | Raised at | Owner | Status | Answer |
| -- | ---- | ---- | --------- | ----- | ------ | ------ |
| O1 | Language, package registry, CI and test tools for the first slice (from shape O1) | question | shape | user | Resolved | Python 3.10+, official MCP SDK, uv, PyPI as `bnm-open-data-mcp`, GitHub Actions, pytest with a live stdio e2e test. 2026-11-30 |
| O2 | Some datasets may be too big to send whole to an LLM (from shape O3) | flag | shape | user | Resolved | Measured all 215: 27 are over 1 MB, the largest is 225 MB with 2,468,993 rows. Default 100 latest rows, `limit` up to 1,000, with the total row count and a truncated flag. 2026-11-30 |
| O3 | BNM terms of use and rate limits for data.bnm.gov.my (from shape O5) | question | shape | user | Resolved | The terms (updated Nov 2023) allow reuse in apps. Each result carries "Source: Bank Negara Malaysia" and the terms link. The README says the project is not affiliated with or endorsed by BNM, and uses no BNM logo. No rate limit is stated, and 430 test downloads got no throttling. 2026-11-30 |
| O4 | What is the latest data date for the 3 datasets with no date column? | question | spec p1 | user | Resolved | Return rows as usual. The date field says "not dated". 2026-11-30 |
| O5 | What happens on an unknown slug, or when data.bnm.gov.my is down or slow? | question | spec p1 | user | Resolved | A clear error and no retry. No answer in 30 s counts as down. 2026-11-30 |
| O6 | A wide dataset has many rows per date, so 100 rows can show part of one day | question | spec p1 | user | Resolved | Return the last N rows in file order, the total row count and a truncated flag. filter-rows adds dates. 2026-11-30 |
| O7 | Keep a local copy of downloaded files? | question | spec p1 | user | Resolved | No storage. Fetch fresh on each call. Add a cache only if it hurts. 2026-11-30 |

_Never delete this section or its rows. See references/ledger.md._

## Glossary

- **MCP** — Model Context Protocol, the standard that lets an LLM client such as Claude call tools from a separate server.
- **Slug** — the short ID of a dataset in its URL, such as `fx_turnover_daily`.
- **stdio** — the client starts the server as a child process and talks to it through standard input and output.
- **uv / uvx** — a Python package manager. `uvx` downloads and runs a published tool in one command.
- **PyPI** — the public Python package index, where `uvx` installs packages from.
- **CI** — continuous integration, which runs the tests on each push.
- **GitHub Actions** — GitHub's built-in CI service.
- **pytest** — the standard Python test runner.
- **e2e** — end-to-end: one test that walks the whole slice as a user would.
