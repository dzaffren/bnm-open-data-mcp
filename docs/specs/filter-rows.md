# filter-rows

**Version:** v1 · **Status:** Refined · **Type:** Enhancement · **Project type:** API

**Shape doc:** docs/specs/bnm-open-data/shape.md
**Depends on:** read-dataset

`read_dataset` takes a date range and column filters, so the LLM reads only the rows a question needs. 200 of the 212 dated datasets hold several rows for each date, so the newest 1,000 rows often cover only a few days.

## Brief

_Updated 2026-11-30 by /spec filter-rows pause 3._

**Where we are**

- Pause 2 is approved: 3 new inputs, 2 new result fields, 5 notes and 4 errors.
- Pause 3 is written: the technical plan, in one part of the build (chunk).
- A two-pass decode reads the widest filtered files in 0.13 s and about 340 MB, half a full decode.
- 6 open items: 6 resolved, 0 open.
- 7 decisions are drafted for `DECISIONS.md`.

**Your call**

- None. Running `/build filter-rows` approves the plan and the 7 decisions.

**Next:** `/build read-dataset` first, then `/build filter-rows`.

## Goal

**Locked:** 2026-11-30, by the user after the read-back. Copied from the shape.

Anyone can ask an LLM about any data.bnm.gov.my dataset and get an answer that cites its source.

Done when:

1. **Full catalogue.** Every dataset in the data.bnm.gov.my catalogue can be read through the MCP.
2. **Cites the source.** Each tool result carries the dataset name, its data.bnm.gov.my URL and its latest data date.
3. **One-line install.** A new user adds it to Claude Code with one command and no API key, and the first question works.
4. **In the registry.** It is listed in the official MCP Registry and installs from there.

## Problem

`read_dataset` returns only the newest rows. A question such as "what was the one-ounce Kijang Emas price through November 2026?" needs 20 rows out of 18,783, and Claude can't ask for them. On `indicative_yields_contributor_daily`, with 525 rows each day, the newest 1,000 rows cover less than two days.

## Slice test

| Check                         | Result                                                                                         |
| ----------------------------- | ---------------------------------------------------------------------------------------------- |
| Cuts every layer it needs     | yes: the `read_dataset` input, the row selection, and the result note                          |
| One e2e test walks it         | yes: through the built package, read `kijang_emas_daily` for November 2026 with `weight` one_oz |
| Worth shipping alone          | yes: questions about a period or one series get exact rows, not the newest 1,000               |
| Fits (≤5 scenarios, ≤2 areas) | yes: 5 scenarios, 1 area (`read_dataset`)                                                      |

**Path:** full. It changes the interface of an existing tool.

## User story

As a person who asks Claude about one series over a period, I want Claude to read just those rows so that the answer covers the whole period and not only the last few days.

## Flow

```mermaid
flowchart LR
    U((Nadia)) -- "gold price, November 2026?" --> C[Claude]
    C -- "read_dataset(kijang_emas_daily, 2026-11, weight one_oz)" --> M[bnm-open-data-mcp]
    M -- gets file --> P[data.bnm.gov.my]
    M -- "20 of 18,783 rows + source" --> C
    C -- "prices from 2 to 30 Nov, cites BNM" --> U
```

Claude adds a date range and a column filter to the read, and the server keeps only the matching rows.

## Acceptance criteria

```gherkin
Scenario: Read one series over a period
  Given kijang_emas_daily has 18,783 rows, 3 for each date, split by weight
  When the caller reads it with start_date "2026-11" and filter weight "one_oz"
  Then the result has 20 rows, from 2026-11-02 to 2026-11-30
  And the last row has selling 16116 and buying 15489
  And the note says 20 rows match the filters

Scenario: Month and year dates cover the whole period
  Given external_reserves_monthly stores each month as the 1st, such as 2026-10-01
  When the caller reads it with start_date "2026-01", end_date "2026-10" and filter item "net_international_reserves"
  Then the result has 10 rows, one for each month from January to October 2026

Scenario: A range with more rows than the cap
  Given indicative_yields_contributor_daily has 77,312 rows dated in 2026
  When the caller reads it with start_date "2026" and a limit of 1,000
  Then the result has the newest 1,000 of those rows
  And it says 77,312 rows match and more exist

Scenario: A filter value that matches nothing
  Given kijang_emas_daily has the weights one_oz, half_oz and quarter_oz
  When the caller reads it with filter weight "1oz"
  Then the result has no rows
  And the note says no row has weight 1oz, and lists one_oz, half_oz and quarter_oz

Scenario Outline: A filter that can't be used
  When the caller reads <slug> with <input>
  Then the result is the error "<message>"

  Examples:
    | slug              | input                               | message                                                                           |
    | bond_ratings      | start_date "2024"                   | bond_ratings has no date column, so it can't be filtered by date.                 |
    | kijang_emas_daily | filter metal "gold"                 | kijang_emas_daily has no column named metal. Its columns are date, weight, selling, buying. |
    | kijang_emas_daily | start_date "2026-13"                | start_date must be YYYY, YYYY-MM or YYYY-MM-DD.                                   |
    | kijang_emas_daily | start_date "2026-10", end_date "2026-01" | start_date 2026-10 is after end_date 2026-01.                                |
```

## Scope

**In:** `start_date` and `end_date` on `read_dataset`, as `YYYY`, `YYYY-MM` or `YYYY-MM-DD`, both inclusive; a `filters` object of column to value, or to a list of values; case-insensitive match for text; all filters must match; the newest rows in the range up to the limit; a note that lists a column's values when a filter value matches nothing; the four errors above.

**Out:**

- Explain each column and its unit: explain-dataset.
- Greater-than or less-than filters on numbers: not doing. No question in this slice needs them.
- Choosing which columns come back: not doing. Rows are narrow enough today.
- Sums, averages or other totals across rows: not doing. The LLM does the arithmetic.

## Interface

`read_dataset` gets three optional inputs and one new result field. A call with none of them works exactly as in read-dataset.

```mermaid
flowchart LR
    C[Claude] -- "slug, limit, start_date, end_date, filters" --> T["read_dataset"]
    T -- "rows in range + matched_rows + range + note" --> C
    T -- "no match: note lists the column's values" --> C
    T -- "is_error + message" --> C
```

Claude adds a period and column values to the read, and it gets back only the rows that match, with a count of all matches.

On 30 November 2026, Nadia asks Claude for the one-ounce Kijang Emas price through November.

1. Claude calls `read_dataset` with `kijang_emas_daily`, `start_date: "2026-11"` and `filters: {"weight": "one_oz"}`.
2. The tool turns "2026-11" into 2026-11-01, and keeps the one_oz rows from that date on.
3. It returns 20 rows, from 2026-11-02 to 2026-11-30, and `matched_rows: 20`.
4. Claude gives Nadia the prices for November, and cites BNM.

**Like:** asking a clerk for one account's statements for November, not the whole filing cabinet.

**Where it stops:** a clerk knows that "gold coin" means the one-ounce coin. This tool matches only the values that BNM wrote, and lists them when a value misses.

### New input fields

| Field | Type | Required | Rule |
| --- | --- | --- | --- |
| `start_date` | string | no | `YYYY`, `YYYY-MM` or `YYYY-MM-DD`. A year starts on 1 January. A month starts on its 1st. Inclusive. |
| `end_date` | string | no | The same forms. A year ends on 31 December. A month ends on its last day. Inclusive. |
| `filters` | object | no | Each key is a column name. Each value is text, a number, or a list of them. A list matches any of its values. All keys must match. Text matches without regard to case. |

`slug` and `limit` stay as in read-dataset. The limit applies after the filters.

### Description (the text the LLM reads)

> Read rows of one Bank Negara Malaysia dataset from data.bnm.gov.my. Give its slug, such as kijang_emas_daily. To narrow the rows, give start_date and end_date as YYYY, YYYY-MM or YYYY-MM-DD, and filters as column names and values, such as {"weight": "one_oz"}. Returns up to 1,000 of the newest matching rows, newest last, with the dataset name, URL, latest data date and counts. When you use these figures, say "Source: Bank Negara Malaysia".

### Result changes

```json
{
  "dataset": { "slug": "kijang_emas_daily", "name": "Daily Kijang Emas Prices", "...": "as in read-dataset" },
  "latest_data_date": "2026-11-30",
  "total_rows": 18783,
  "matched_rows": 20,
  "returned_rows": 20,
  "truncated": false,
  "range": { "start": "2026-11-01", "end": null },
  "filters": { "weight": "one_oz" },
  "note": "20 rows match the filters. Showing all 20.",
  "columns": ["date", "weight", "selling", "buying"],
  "rows": [["2026-11-30", "one_oz", 16116.0, 15489.0]],
  "source": "Source: Bank Negara Malaysia",
  "terms_url": "https://data.bnm.gov.my/terms-of-use"
}
```

- `rows` is shown with 1 of the 20 rows.
- `matched_rows` counts the rows that pass the range and the filters. With no range and no filters, it equals `total_rows`.
- `truncated` is `true` when `matched_rows` is more than `returned_rows`.
- `range` gives the dates the tool used, as full dates. `null` means no limit on that side.
- `filters` repeats the filters the tool used. It is left out when there are none.
- The period note from read-dataset still follows, when it applies.

### Notes

| When | `note` |
| --- | --- |
| All matching rows fit | `20 rows match the filters. Showing all 20.` |
| More rows match than the limit | `77,312 rows match the filters. Showing the newest 1,000.` |
| A filter value matches nothing, and the column has 50 values or fewer | `No row has weight 1oz. weight has these values: one_oz, half_oz, quarter_oz.` |
| A filter value matches nothing, and the column has more than 50 values | `No row has sector crypto. sector has 61 values. Read without this filter to see some.` |
| The range holds no rows | `No rows from 2030-01-01 to 2030-12-31. The dataset runs from 2001-07-23 to 2026-11-30.` |

### Errors (a tool result with `is_error: true` and one line of text)

| When | Text |
| --- | --- |
| A date range on a dataset with no date column | `bond_ratings has no date column, so it can't be filtered by date.` |
| A filter on a column that does not exist | `kijang_emas_daily has no column named metal. Its columns are date, weight, selling, buying.` |
| A date in another form | `start_date must be YYYY, YYYY-MM or YYYY-MM-DD.` |
| `start_date` after `end_date` | `start_date 2026-10 is after end_date 2026-01.` |

The errors from read-dataset stay as they are.

## Technical plan

### Approach

`bnm.read_dataset()` gets the three new inputs. With none of them, it keeps the read-dataset path: decode only the last row groups. With a range or filters, it decodes only the date column and the filtered columns first, to find the matching rows. Then it decodes all columns of just the row groups that hold the newest matches. On the widest files that takes 0.13 s and about 340 MB, where a full decode takes about 0.5 s and up to about 700 MB.

Nothing in the repo is built yet. This plan changes `bnm.py`, `server.py` and the tests that the read-dataset plan creates, so `/build read-dataset` must run first.

Relies on: Parquet, not CSV (D2); fresh fetch, no cache (D3); a live e2e test (D4); rows as lists (D6); date range and column filters (D15); the newest matches first (D16); whole-period dates (D17); case-insensitive match (D18); values listed on a miss (D19); the period note (D20); the two-pass decode (D21).

```mermaid
flowchart TB
    subgraph server["bnm-open-data-mcp"]
        S["server.py: read_dataset tool"] -- "slug, limit, start_date, end_date, filters" --> B["bnm.py: read_dataset()"]
        B -- "text dates" --> PP["bnm.py: parse_period()"]
        B -- "Parquet file, range, filters" --> SEL["bnm.py: select_rows()"]
        SEL -- "pass 1: date + filter columns" --> PQ[(Parquet in memory)]
        SEL -- "pass 2: all columns, needed row groups" --> PQ
    end
    B -- "GET page and file, as in read-dataset" --> W[data.bnm.gov.my]
```

```mermaid
sequenceDiagram
    participant S as server.py
    participant B as bnm.py
    participant W as data.bnm.gov.my
    S->>B: read_dataset(kijang_emas_daily, 100, "2026-11", None, {weight: one_oz})
    B->>B: parse_period("2026-11") gives 2026-11-01
    B->>W: GET page and Parquet file, at the same time
    W-->>B: HTML, 18,783 rows
    B->>B: pass 1: date and weight columns, 20 matches
    B->>B: pass 2: all columns of the last row group, take 20 rows
    B-->>S: dict with matched_rows 20, range, filters, note
```

A filtered read decodes two columns of the whole file, then every column of only the row groups that it needs.

1. `server.py` passes the slug, the limit, the dates and the filters to `bnm.read_dataset()`.
2. `parse_period()` turns "2026-11" into 2026-11-01 for a start, or 2026-11-30 for an end.
3. `bnm.py` gets the page and the Parquet file, as in read-dataset.
4. `select_rows()` decodes `date` and `weight` for all 18,783 rows, and finds 20 matches.
5. It decodes every column of only the row group that holds them, and takes the 20 rows.
6. `server.py` returns them with `matched_rows`, `range`, `filters` and the note.

**Like:** reading the index of an account book to find the pages, then opening only those pages.

**Where it stops:** a book index lists each page. Here a Parquet file has only 1 to 3 row groups, so pass 2 can still decode up to 1,048,576 rows, the largest row group today.

### Changes

| File | What changes | Why |
| --- | --- | --- |
| `src/bnm_open_data_mcp/bnm.py` | `read_dataset()` takes `start_date`, `end_date` and `filters`, and keeps its old path when all are empty. New `parse_period(text, side)` for the three date forms, with `calendar.monthrange` for month ends. New `select_rows()` for the two passes: `pyarrow.compute` `utf8_lower` and `is_in` for text, `is_in` for numbers, `and_` across filters, `indices_nonzero`, then `read_row_groups` and `take`. New `BadInput` error for the 4 errors. The result gets `matched_rows`, `range`, `filters` and the 5 notes. | Scenarios 1 to 5. |
| `src/bnm_open_data_mcp/server.py` | Add `start_date`, `end_date` and `filters` to the tool's input schema, and the new description. Map `BadInput` to an `is_error` result. | Scenario 5, and the Interface contract. |
| `tests/test_bnm.py` | Add live tests for scenarios 1 to 4, and for the 4 errors. Add unit tests for `parse_period()`: `2024`, `2026-02` as an end (2026-02-28), `2024-02` as an end (2024-02-29), and `2026-13`. | Scenarios 1 to 5. |
| `tests/test_e2e.py` | Add `test_stdio_filtered_read`: through the built wheel, read `kijang_emas_daily` with `start_date` 2026-11 and `weight` one_oz. | The e2e test. |
| `README.md` | Say in the tool list that `read_dataset` takes a date range and filters, outside the zuko block. | Users see the new inputs. |

Reusing: the page and file fetch, the 30 s timeout, `SiteDown`, `DatasetNotFound`, the slug check, the period note and the result shape from `bnm.py`; the stdio set-up in `tests/test_e2e.py`. No new dependency: `pyarrow.compute` comes with `pyarrow`, and `calendar` is in the standard library.

### Earn-it

| Added | Triggered by |
| --- | --- |
| `parse_period()` | Scenario 2, and whole-period dates (O3). |
| `select_rows()` with two passes | Scenarios 1 and 3, and the memory risk. A full decode peaks at about 700 MB on `bond_trades_daily`. |
| `BadInput` | Scenario 5. Bad input must reach the LLM as one clear line, not as a crash. |
| The column values in the miss note | Scenario 4, and the values listed on a miss (O4). |

No query language, no greater-than filter and no column choice. No scenario needs them.

### Non-functionals

|                      |                                                                               |
| -------------------- | ----------------------------------------------------------------------------- |
| **Load**             | The same 2 requests for each call as in read-dataset. The filter work runs on the user's machine. |
| **Breaks first**     | Memory on pass 2, about 340 MB on the widest files today. At 10 times the rows, read pass 2 in record batches and stop at the limit. |
| **Security surface** | Filter keys are checked against the file's own columns before use. Values are compared as data, never run. Dates must parse, or the call is rejected. Nothing from the caller goes into a URL except the slug, which read-dataset already checks. |
| **Proof it works**   | The e2e test passes in CI. The stderr line gains the filters: `read_dataset slug=kijang_emas_daily rows=20 matched=20 total=18783 filters=weight ms=420`. |
| **Rollout**          | No flag: the new inputs are optional, so old calls work unchanged. Rollback: yank the release on PyPI. |

### Test plan

| Scenario | Test | Command | Point |
| -------- | ---- | ------- | ----- |
| Read one series over a period | `tests/test_bnm.py::test_series_over_period` | `uv run pytest tests/test_bnm.py -k series_over_period` | 2 |
| Month and year dates cover the whole period | `tests/test_bnm.py::test_month_dates`, and the `parse_period` unit tests | `uv run pytest tests/test_bnm.py -k "month_dates or parse_period"` | — |
| A range with more rows than the cap | `tests/test_bnm.py::test_range_over_cap` | `uv run pytest tests/test_bnm.py -k range_over_cap` | — |
| A filter value that matches nothing | `tests/test_bnm.py::test_filter_miss_lists_values` | `uv run pytest tests/test_bnm.py -k filter_miss` | — |
| A filter that can't be used | `tests/test_bnm.py::test_bad_filters` (4 cases) | `uv run pytest tests/test_bnm.py -k bad_filters` | — |

**E2E:** `tests/test_e2e.py::test_stdio_filtered_read`. It starts the built wheel through `uvx`, reads `kijang_emas_daily` for November 2026 with `weight` one_oz, and checks the 20 rows and the source line.

### Chunks

One part of the build (chunk) holds all 5 file changes. They all serve one tool.

### Risks

| Risk | Mitigation |
| --- | --- |
| Live counts change as BNM adds rows, for example the rows dated in 2026. | Tests for a closed period, such as January to October 2026, check exact counts. Tests for an open period check "at least". |
| BNM changes a value, such as `one_oz`, and the scenario's filter misses. | The miss note lists the new values, and the test failure shows them. |
| Pass 2 still decodes a whole row group, up to 1,048,576 rows. | Measured at about 340 MB and 0.13 s today. Breaks first says what to do at 10 times the rows. |
| These 7 drafted decisions come after the 4 in registry-listing (D15 to D21, after D11 to D14). | If the build order changes, `/build` numbers each entry one more than the highest in the file. |

### Decisions to record

## D15 · 2026-11-30 · Filter rows by date range and by column values

Why: 200 of the 212 dated datasets hold several rows for each date, split by a column such as `item` or `weight`. A date range alone leaves most of them hard to read.
Rejected: a date range only (on `indicative_yields_contributor_daily`, 1,000 rows still cover less than two days).
Source: specs/filter-rows.md
Status: active

## D16 · 2026-11-30 · Return the newest matching rows when more match than the limit

Why: it is the same rule as a read with no filters, and questions most often want recent figures. The note gives the total, so the LLM can narrow the range.
Rejected: the oldest rows in the range (a second rule for the LLM to learn).
Source: specs/filter-rows.md
Status: active

## D17 · 2026-11-30 · Take dates as YYYY, YYYY-MM or YYYY-MM-DD, each as a whole period

Why: 172 of the 212 dated datasets store a period as its first day. With full dates only, the LLM must know that October is 2026-10-01. "2026-10" says what the user means.
Rejected: full dates only (the LLM must know which day BNM stores).
Source: specs/filter-rows.md
Status: active

## D18 · 2026-11-30 · Match filter text without regard to case

Why: the LLM often changes case, as in "ONE_OZ" or "One_Oz". BNM's values differ by more than case.
Rejected: exact, case-sensitive match (fails on a change of case only).
Source: specs/filter-rows.md
Status: active

## D19 · 2026-11-30 · List a column's values only when a filter value misses

Why: 355 of 408 text columns have 50 values or fewer, so one miss gives the LLM the right value for its next call. Results stay small when the filter matches.
Rejected: the values in each result (bigger results each time), no values until explain-dataset (the LLM guesses).
Source: specs/filter-rows.md
Status: active

## D20 · 2026-11-30 · Add a period note when each date in a file is the 1st

Why: 172 of the 212 dated datasets store a month, quarter or year as its first day. Without a note, an LLM may read 2025-01-01 as "data as of 1 January 2025".
Rejected: the catalogue's period-end date (one more request for each read), no change (a wrong reading of the date).
Source: specs/filter-rows.md
Status: active

## D21 · 2026-11-30 · Decode filtered reads in two passes

Why: pass 1 decodes only the date and filter columns, and pass 2 decodes all columns of the row groups it needs. On `bond_trades_daily` this takes 0.13 s and about 340 MB.
Rejected: a full decode, then filter (0.47 s and about 635 MB on `bond_trades_daily`).
Source: specs/filter-rows.md
Status: active

## Open items

| ID | What | Type | Raised at | Owner | Status | Answer |
| -- | ---- | ---- | --------- | ----- | ------ | ------ |
| O1 | The shape named a date range only. 200 of 212 dated datasets have several rows for each date. Add column filters? | question | spec p1 | user | Resolved | Yes: a date range and column filters, in this slice. 2026-11-30 |
| O2 | When a range has more rows than the limit, which rows come back? | question | spec p1 | user | Resolved | The newest rows in the range, with the total and "more rows exist". 2026-11-30 |
| O3 | What date forms does the caller give? Monthly rows are stored as the 1st. | question | spec p1 | user | Resolved | `YYYY`, `YYYY-MM` or `YYYY-MM-DD`. A year or a month covers the whole period. 2026-11-30 |
| O4 | How does the LLM learn the values of a column? | question | spec p1 | user | Resolved | When a filter value matches nothing, the note lists that column's values, up to 50, or else gives their count. 2026-11-30 |
| O5 | How does a column filter match? | question | spec p1 | user | Resolved | Equals. Case-insensitive for text. A list means any of its values. All columns must match. Numbers must be equal. 2026-11-30 |
| O6 | The catalogue shows monthly data as the month end, such as 2026-10-31, but the files store the 1st, such as 2026-10-01. `latest_data_date` in read-dataset uses the file, so October data shows as 2026-10-01. | flag | spec p1 | user | Resolved | 172 of 212 dated datasets do this. The read-dataset spec now adds a period note when each date in a file is the 1st (its O13). Month and year dates here make ranges work whatever day BNM stores. 2026-11-30 |

_Never delete this section or its rows. See references/ledger.md._

## Glossary

- **Slug** — the short ID of a dataset in its URL, such as `kijang_emas_daily`.
- **Kijang Emas** — Malaysia's official gold bullion coin, sold in one, half and quarter ounce sizes.
- **Parquet** — a compact file format that stores a table by column. A reader can decode only the columns it needs.
- **Row group** — one block of rows inside a Parquet file. The files here have 1 to 3, of up to 1,048,576 rows.
- **Pass** — one read through the data. This plan reads twice: a few columns first, then all columns of a few row groups.
- **e2e** — end-to-end: one test that walks the whole slice as a user would.
