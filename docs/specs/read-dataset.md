# read-dataset

**Version:** v1 · **Status:** Built · **Type:** Skeleton · **Project type:** API

**Shape doc:** docs/specs/bnm-open-data/shape.md
**Depends on:** None

An LLM client reads the latest rows of any data.bnm.gov.my dataset by its slug, with the source attached, after a one-command install. It is the thinnest working version, so it also sets the stack, the package and CI for the next four slices.

## Brief

_Updated 2026-11-30 by /review read-dataset._

**Where we are**

- Reviewed: 4 raw findings, 2 survived, both fixed. 11 tests pass on Python 3.10 and 3.14.
- A slug with a trailing newline now gets the "No dataset named" error.
- `httpx2` and `pyarrow` now have version ranges.
- One lead needs a fact from you: whether the GitHub repo will be private.

**Your call**

- The note for a read that is not cut says "Showing all 24 rows." (O14). Undo: change the note text in `bnm.py`.
- A bad slug gives the "No dataset named" error (O15). Undo: add its own message in `bnm.check_slug()`.
- Live tests check "at least" and "on or after", not the exact counts and dates in the scenarios (O16). Undo: pin exact values, and update them as BNM adds rows.
- `pyarrow` is held below 27 until a test runs it (O17). Undo: drop the upper bounds in `pyproject.toml`.

**Next:** `/ship read-dataset`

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
| Fits (≤5 scenarios, ≤2 areas) | yes: 6 scenarios, 2 areas. The 6th is one line in the note (O13).                       |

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

Scenario: Read a dataset that stores each period as its first day
  Given external_reserves_monthly stores October 2026 as 2026-10-01
  When the caller reads external_reserves_monthly
  Then the latest data date is 2026-10-01
  And the note says "Each row is dated the first day of its period, so 2026-10-01 is the period that starts on 1 October 2026."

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

## Interface

The server has one MCP tool. The tool only reads, so it is marked read-only.

```mermaid
flowchart LR
    C[Claude] -- "slug, limit" --> T["read_dataset"]
    T -- "dataset, latest_data_date, rows, source" --> C
    T -- "is_error + message" --> C
```

Claude sends a slug and an optional limit, and it gets one structured result back, or an error message.

On 30 November 2026, Nadia asks Claude for the latest daily FX turnover.

1. Claude calls `read_dataset` with `slug: "fx_turnover_daily"` and no limit.
2. The tool returns the newest 100 of 2,913 rows, the name "Daily Foreign Exchange Market Turnover", and the date 2026-11-27.
3. The result carries "Source: Bank Negara Malaysia" and the terms link.
4. Claude tells Nadia the figure for 2026-11-27 and cites BNM.

**Like:** asking a librarian for the last page of a named record book, with a stamp that says where it came from.

**Where it stops:** a librarian can read the whole book to you. This tool stops at 1,000 rows and says that more exist.

### Tool: `read_dataset`

**Annotations:** `readOnlyHint: true`, `openWorldHint: true`

**Description** (the text the LLM reads):

> Read the newest rows of one Bank Negara Malaysia dataset from data.bnm.gov.my. Give its slug, the last part of its data catalogue URL, such as fx_turnover_daily. Returns up to 1,000 rows, newest last, with the dataset name, URL, latest data date and total row count. When you use these figures, say "Source: Bank Negara Malaysia".

**Input:**

| Field | Type | Required | Rule |
| --- | --- | --- | --- |
| `slug` | string | yes | The dataset slug, such as `fx_turnover_daily`. |
| `limit` | integer | no | Default 100. A whole number of at least 1, or the call is rejected. A value over 1,000 becomes 1,000, and the note says so. |

**Result** (structured content, with the same JSON as text for clients that read only text):

```json
{
  "dataset": {
    "slug": "fx_turnover_daily",
    "name": "Daily Foreign Exchange Market Turnover",
    "description": "Daily total turnover in the onshore ringgit foreign exchange market, in US dollars.",
    "url": "https://data.bnm.gov.my/data-catalogue/fx_turnover_daily"
  },
  "latest_data_date": "2026-11-27",
  "total_rows": 2913,
  "returned_rows": 100,
  "truncated": true,
  "note": "Showing the newest 100 of 2,913 rows.",
  "columns": ["date", "value"],
  "rows": [["2026-07-07", 19290000000], ["2026-11-27", 20500000000]],
  "source": "Source: Bank Negara Malaysia",
  "terms_url": "https://data.bnm.gov.my/terms-of-use"
}
```

- `rows` is shown here with 2 of the 100 rows. Rows are oldest first, so the newest row is last.
- `dataset.description` is the one-sentence description from the dataset page.
- A date is an ISO string. A number stays a number. An empty cell is `null`.
- `latest_data_date` is the newest value in the `date` column, or `"not dated"` when there is no `date` column.
- `truncated` is `true` when `total_rows` is more than `returned_rows`.
- When each date in the file is the 1st of a month, `note` adds: "Each row is dated the first day of its period, so 2026-10-01 is the period that starts on 1 October 2026." The date in it is the file's `latest_data_date`. 172 of 212 dated datasets get this line.
- `note` is a plain sentence for the LLM. With a limit of 5,000 on `indicative_yields_contributor_daily`, it says: "Asked for 5,000 rows; the cap is 1,000. Showing the newest 1,000 of 2,468,993 rows."

**Errors** (a tool result with `is_error: true` and one line of text, so the LLM reads it):

| When | Text |
| --- | --- |
| data.bnm.gov.my has no dataset with that slug | `No dataset named fx_turnover_weekly on data.bnm.gov.my.` |
| data.bnm.gov.my gives no answer in 30 s, or answers with a 5xx | `data.bnm.gov.my did not answer.` |

## Technical plan

### Approach

The tool gets two files from data.bnm.gov.my at the same time: the dataset page, for the name and description, and the Parquet file, for the rows. It reads the row count from the Parquet metadata, then decodes only the last row groups that hold the newest rows. The server runs over stdio, and `uvx bnm-open-data-mcp` starts it.

Relies on: Python and the MCP SDK v2 (D1); Parquet, not CSV (D2); fresh fetch, no cache (D3); a live e2e test (D4); PyPI as `bnm-open-data-mcp` (D5); rows as lists (D6).

```mermaid
flowchart TB
    subgraph client["user's machine"]
        CC[Claude Code] -- "stdio: tools/call read_dataset" --> S["server.py: MCPServer"]
        S -- "slug, limit" --> B["bnm.py: read_dataset()"]
    end
    subgraph bnm["data.bnm.gov.my (Cloudflare)"]
        PG["/data-catalogue/{slug}"]
        PQ["/dataset/{slug}.parquet"]
    end
    B -- "GET page" --> PG
    B -- "GET file" --> PQ
    PG -- "title, meta description" --> B
    PQ -- "Parquet bytes" --> B
```

```mermaid
sequenceDiagram
    participant C as Claude Code
    participant S as server.py
    participant B as bnm.py
    participant W as data.bnm.gov.my
    C->>S: tools/call read_dataset(fx_turnover_daily)
    S->>B: read_dataset("fx_turnover_daily", 100)
    par same time
        B->>W: GET /data-catalogue/fx_turnover_daily
        W-->>B: 200, HTML
    and
        B->>W: GET /dataset/fx_turnover_daily.parquet
        W-->>B: 200, 30 KB
    end
    B->>B: num_rows 2,913, read last row group, slice 100
    B-->>S: dict
    S-->>C: structured content + JSON text
```

The call for `fx_turnover_daily` makes two requests and one small decode.

1. Claude Code sends `tools/call` for `read_dataset` over stdio.
2. `server.py` passes the slug and the limit to `bnm.read_dataset()`.
3. `bnm.py` gets the dataset page and the 30 KB Parquet file at the same time.
4. It reads 2,913 rows from the metadata, decodes the last row group, and keeps the newest 100.
5. It takes the name and the description from the page's `<title>` and `<meta name="description">`.
6. `server.py` returns the dict as structured content, and as JSON text.

**Like:** asking for a book's back pages and its cover at the same desk, at the same time.

**Where it stops:** a desk clerk hands over the whole book. Here only the last row groups are decoded, so a 2.47M-row dataset still answers in 0.08 s.

### Changes

| File | What changes | Why |
| --- | --- | --- |
| `pyproject.toml` | New. Name `bnm-open-data-mcp`, version 0.1.0, Python >=3.10, `uv_build` backend, script `bnm-open-data-mcp = "bnm_open_data_mcp.server:main"`. Dependencies: `mcp>=2.3,<3`, `pyarrow`, `httpx2`. Dev group: `pytest`. | Scenario 5: `uvx bnm-open-data-mcp` runs the script. |
| `uv.lock` | New, from `uv lock`. | Exact versions in CI. |
| `src/bnm_open_data_mcp/__init__.py` | New, empty. | Package root. |
| `src/bnm_open_data_mcp/bnm.py` | New. `read_dataset(slug, limit)`: gets the page and the Parquet file at the same time, with a 30 s timeout. 404 on the page gives `DatasetNotFound`. A timeout or 5xx gives `SiteDown`. It reads the newest rows from the last row groups, works out `latest_data_date`, `truncated` and `note`, and adds the source line and terms URL. | Scenarios 1 to 4. |
| `src/bnm_open_data_mcp/server.py` | New. One `MCPServer`, one tool `read_dataset` with the description, input schema (`limit` whole number, at least 1) and annotations from the Interface. It maps `DatasetNotFound` and `SiteDown` to an `is_error` result with the two error lines. `main()` runs stdio. | Scenarios 1 to 5, and the Interface contract. |
| `tests/test_bnm.py` | New. Tests of `bnm.py` against the live site for scenarios 1 to 3 and the unknown slug. One test with a mock transport that times out, for the site-down error. | Scenarios 1 to 4. |
| `tests/test_e2e.py` | New. Builds the wheel with `uv build`, starts it with `uvx --from dist/<wheel> bnm-open-data-mcp` over stdio through the SDK client, lists tools, and calls `read_dataset` for `fx_turnover_daily`. | The e2e test. Scenario 5 up to the install. |
| `.github/workflows/ci.yml` | New. On each push: set up uv, `uv sync --locked`, `uv run pytest`, on Python 3.10 and 3.13. | CI. |
| `.github/workflows/publish.yml` | New. On a tag `v*`: `uv build`, then publish to PyPI with trusted publishing. It does nothing until you set up the PyPI publisher (O11). | Scenario 5 after /ship. |
| `README.md` | Add, outside the zuko block: the install command, "Source: Bank Negara Malaysia" with the terms link, a line that the project is not affiliated with or endorsed by BNM, and a note that the first start downloads about 50 MB (O12). | The terms of use (O3), and the first-run download (O12). |
| `.gitignore` | New. `.venv/`, `dist/`, `__pycache__/`, `.pytest_cache/`. | Keep build output out of git. |

Reusing: nothing yet, since the repo is empty. `httpx2` and `anyio` come with the MCP SDK. The async tests use anyio's pytest plugin, which the SDK installs (`anyio>=4.9`).

### Earn-it

| Added | Triggered by |
| --- | --- |
| `pyarrow` | Scenario 2. The largest CSV is 225 MB and takes 23 s to download. Its Parquet file is 2.8 MB and takes 0.4 s. |
| `httpx2` as a direct dependency | Each scenario fetches over HTTP. The SDK already installs it, so it costs no extra download. |
| The page fetch | Done when 2 needs the dataset name. Only the page has it. |
| `publish.yml` | Scenario 5 needs the package on PyPI. |
| The mock-transport test | Scenario 4's timeout can't be made to happen on the live site. |

No cache, no retry, no config file and no lint tool. No scenario asks for them.

### Non-functionals

|                      |                                                                               |
| -------------------- | ----------------------------------------------------------------------------- |
| **Load**             | One user's LLM calls, a few times a minute at most. Each call makes 2 requests to data.bnm.gov.my. |
| **Breaks first**     | Memory on the widest files. The newest 1,000 rows of `bond_trades_daily` peak at 257 MB and 0.16 s. At 10 times the rows, decode the last row group in batches. |
| **Security surface** | Local process only, called by the user's own client. It trusts nothing from the caller: the slug must match `^[a-z0-9_]+$` before it goes into a URL. No secrets. It stores nothing. |
| **Proof it works**   | CI's e2e test passes against the live site. On each call, one line to stderr: `read_dataset slug=fx_turnover_daily rows=100 total=2913 ms=410`. |
| **Rollout**          | No flag: a new package with no users yet. Rollback: yank the release on PyPI, and users pin the earlier version. |

### Test plan

| Scenario | Test | Command | Point |
| -------- | ---- | ------- | ----- |
| Read the latest rows of a small dataset | `tests/test_bnm.py::test_small_dataset` | `uv run pytest tests/test_bnm.py -k small` | 2 |
| Read a large dataset that has more rows than the cap | `tests/test_bnm.py::test_cap` | `uv run pytest tests/test_bnm.py -k cap` | 2 |
| Read a dataset that stores each period as its first day | `tests/test_bnm.py::test_period_note` | `uv run pytest tests/test_bnm.py -k period` | 2 |
| Read a dataset with no date column | `tests/test_bnm.py::test_undated` | `uv run pytest tests/test_bnm.py -k undated` | 2 |
| A read that fails: unknown slug | `tests/test_bnm.py::test_unknown_slug` | `uv run pytest tests/test_bnm.py -k unknown` | — |
| A read that fails: no answer in 30 s | `tests/test_bnm.py::test_site_down` | `uv run pytest tests/test_bnm.py -k site_down` | — |
| Install with one command and read | `tests/test_e2e.py::test_stdio_read`, then by hand after the release | `uv run pytest tests/test_e2e.py` | 3 |

**E2E:** `tests/test_e2e.py::test_stdio_read`. It builds the wheel, starts it through `uvx` over stdio, and reads `fx_turnover_daily`. It checks the name, the URL, a date in 2026 or later, and the source line.

### Chunks

One part of the build (chunk) holds all 11 small new files, in one package.

### Risks

| Risk | Mitigation |
| --- | --- |
| BNM changes the page's `<title>` format, and the name comes back wrong. | The e2e test checks the exact name of `fx_turnover_daily`. CI fails on the next push. |
| The live tests fail when data.bnm.gov.my is down, not when the code is wrong. | Accepted at pause 1 (D4). The failure message names the site, so a rerun tells the two apart. |
| A future file is not sorted oldest first, so the newest rows are wrong. | All 212 dated files are sorted today. `latest_data_date` uses the column maximum, not the last row, so the date stays right. |
| The first `uvx` start is slow on a slow line. | Accepted (O12). The README gives the size and a command to install it ahead of time. |

### Decisions to record

Recorded as D1, D2, D3, D4, D5, D6.

## Review

2026-11-30 · 4 raw findings, 2 survived, 2 fixed, 1 lead needs validation.

- correctness · `src/bnm_open_data_mcp/bnm.py:47` · `check_slug` uses `fullmatch`, so a slug with a trailing newline gets the "No dataset named" error · `e4e604c`
- A03 Software Supply Chain Failures · `pyproject.toml:8` · version ranges on `httpx2` and `pyarrow` · `4e3cf02`
- needs validation · `.github/workflows/publish.yml:11` · whether the GitHub repo will be private, since the job gives `actions/checkout` no `contents: read` · after the repo exists, run `gh repo view --json visibility`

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
| O8 | Send rows as column names plus value lists, or as one object per row? Lists are 36% smaller for 100 rows of `fx_turnover_daily`, and 41% smaller on a wide dataset. | question | spec p2 | user | Resolved | Column names plus value lists. 2026-11-30 |
| O9 | Put the dataset page's one-sentence description in each result? For `fx_turnover_daily` it gives the unit: "in US dollars". | question | spec p2 | user | Resolved | Yes, as `dataset.description`. 2026-11-30 |
| O10 | A limit below 1, or not a whole number: reject it, or raise it to 1? | question | spec p2 | user | Resolved | Reject it. The schema sets a whole number of at least 1. 2026-11-30 |
| O11 | Publishing needs a GitHub repo and a PyPI trusted publisher that only the user can set up | flag | spec p3 | user | Accepted risk | /build adds the publish workflow, and the e2e test runs the built wheel. At /ship the user creates both, we tag v0.1.0, and scenario 5 is checked by hand. 2026-11-30 |
| O12 | On first run, uvx downloads pyarrow (29 to 55 MB). That took 3.8 s here, but a slow line could pass a client's start timeout. | flag | spec p3 | user | Accepted risk | The README gives the size and a command to install it ahead of time. Later starts use the uv cache. 2026-11-30 |
| O13 | 172 of 212 dated datasets store each month, quarter or year as its first day, so `latest_data_date` shows 2025-01-01 for 2025 annual data. An LLM may read that as "data as of 1 January 2025". | flag | spec filter-rows p1 | user | Resolved | When each date in a file is the 1st of a month, the note says each row is dated the first day of its period. A 6th scenario covers it. 2026-11-30 |
| O14 | No note text was set for a read that returns every row, such as the 24 rows of `bond_ratings`. | flag | build | user | Decided alone | Chose: "Showing all 24 rows." Other: no note, or the "Showing the newest" text. Undo: change the note in `bnm.read_dataset()`. 2026-11-30 |
| O15 | No error text was set for a slug that fails `^[a-z0-9_]+$`. | flag | build | user | Decided alone | Chose: the unknown-slug error, "No dataset named ../x on data.bnm.gov.my." Other: its own message, such as "A slug is lowercase letters, digits and underscores." Undo: raise a new error in `bnm.check_slug()`. 2026-11-30 |
| O16 | Scenario 1 said "the last row is dated 2026-11-27", and the plan said 2,913 rows. On build day the file had 2,914 rows, up to 2026-11-30. | flag | build | user | Decided alone | Chose: the tests check the last row equals `latest_data_date`, a date on or after 2026-11-27, and at least 2,913 rows. The same for the 2,468,993 rows in scenario 2. Other: exact values, which break each working day. Undo: pin exact values in `tests/test_bnm.py`. 2026-11-30 |
| O17 | The review found `httpx2` and `pyarrow` with no version range, and `uvx` does not read `uv.lock`. | flag | review | user | Decided alone | Chose: `httpx2>=2.14,<3` and `pyarrow>=25,<27`, the versions CI tests. Other: a lower bound only, so a new pyarrow major installs before a test runs it. Undo: drop the upper bounds in `pyproject.toml`, and run `uv lock`. 2026-11-30 |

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
- **Parquet** — a compact file format that stores a table by column. A reader can decode only the part it needs.
- **Row group** — one block of rows inside a Parquet file. Each file here has 1 to 3.
- **pyarrow** — the standard Python library for reading Parquet files.
- **Trusted publishing** — PyPI accepts a release from a named GitHub workflow, so no PyPI token is stored.
- **Wheel** — the built, ready-to-install form of a Python package.
- **e2e** — end-to-end: one test that walks the whole slice as a user would.
