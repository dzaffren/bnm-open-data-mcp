# filter-rows

**Version:** v1 · **Status:** Draft · **Type:** Enhancement · **Project type:** API

**Shape doc:** docs/specs/bnm-open-data/shape.md
**Depends on:** read-dataset

`read_dataset` takes a date range and column filters, so the LLM reads only the rows a question needs. 200 of the 212 dated datasets hold several rows for each date, so the newest 1,000 rows often cover only a few days.

## Brief

_Updated 2026-11-30 by /spec filter-rows pause 1._

**Where we are**

- Pause 1 is written: scope and acceptance.
- The scope grows past the shape: date ranges and column filters, since 200 of 212 dated datasets have several rows for each date (O1).
- 5 scenarios. The slice test passes.
- 6 open items: 5 resolved, 1 open: how monthly dates show (O6).

**Your call**

- How `latest_data_date` shows monthly data (O6). `fits Done when 2`
- Approve pause 1. `detail only`

**Next:** Answer the question, then approve pause 1.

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
- **e2e** — end-to-end: one test that walks the whole slice as a user would.
