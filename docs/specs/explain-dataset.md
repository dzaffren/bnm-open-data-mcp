# explain-dataset

**Version:** v1 · **Status:** Draft · **Type:** Feature · **Project type:** API

**Shape doc:** docs/specs/bnm-open-data/shape.md
**Depends on:** read-dataset

A new tool, `explain_dataset`, tells the LLM what each column of a dataset means, its unit and its codes, and how BNM compiles the data. With it, the LLM reads `selling` as ringgit per coin and `one_oz` as a 1 oz coin, and doesn't sum prices across rows.

## Brief

_Updated 2026-11-30 by /spec explain-dataset pause 1._

**Where we are**

- Pause 1 is written: scope and acceptance.
- The metadata question from the shape is resolved (O1). Each dataset page carries its fields, methodology, notes, definitions and citation as data, and all 215 parse.
- 4 scenarios. The slice test passes.
- 6 open items: 4 resolved, 2 open (O5, O6).

**Your call**

- What a discontinued dataset shows for its next update (O5). `detail only`
- The metadata sits in an internal format of the page, not a public contract (O6). `detail only`
- Approve pause 1. `detail only`

**Next:** Answer the 2 questions, then approve pause 1.

## Goal

**Locked:** 2026-11-30, by the user after the read-back. Copied from the shape.

Anyone can ask an LLM about any data.bnm.gov.my dataset and get an answer that cites its source.

Done when:

1. **Full catalogue.** Every dataset in the data.bnm.gov.my catalogue can be read through the MCP.
2. **Cites the source.** Each tool result carries the dataset name, its data.bnm.gov.my URL and its latest data date.
3. **One-line install.** A new user adds it to Claude Code with one command and no API key, and the first question works.
4. **In the registry.** It is listed in the official MCP Registry and installs from there.

## Problem

`read_dataset` gives column names such as `selling`, `item_level` or `one_oz`, with no unit and no meaning. An LLM must guess whether `value` in `external_reserves_monthly` is ringgit or US dollars, and it can sum prices that must never be summed.

## Slice test

| Check                         | Result                                                                                       |
| ----------------------------- | -------------------------------------------------------------------------------------------- |
| Cuts every layer it needs     | yes: a new MCP tool, a fetch of the dataset page, and the parse of its metadata              |
| One e2e test walks it         | yes: through the built package, explain `kijang_emas_daily` and check the fields and the source |
| Worth shipping alone          | yes: answers use the right unit and meaning for each column of 215 datasets                  |
| Fits (≤5 scenarios, ≤2 areas) | yes: 4 scenarios, 1 area (the new tool)                                                      |

**Path:** full. It adds a new tool.

## User story

As a person who asks Claude about BNM figures, I want Claude to know each column's meaning and unit so that the numbers it gives me are right.

## Flow

```mermaid
flowchart LR
    U((Nadia)) -- "what does the 1 oz selling price mean?" --> C[Claude]
    C -- "explain_dataset(kijang_emas_daily)" --> M[bnm-open-data-mcp]
    M -- gets dataset page --> P[data.bnm.gov.my]
    M -- "4 fields, methodology, 2 definitions + source" --> C
    C -- "ringgit per coin, set by Maybank daily; cites BNM" --> U
```

Claude asks for a dataset's metadata, and the server reads it from the dataset page and gives it back with the source.

## Acceptance criteria

```gherkin
Scenario: Explain a dataset
  Given the kijang_emas_daily page on data.bnm.gov.my describes 4 fields
  When the caller explains kijang_emas_daily
  Then the result lists the fields date, weight, selling and buying, with their types, titles and descriptions
  And weight gives its values: one_oz is "1 oz", half_oz is "½ oz" and quarter_oz is "¼ oz"
  And selling's description says "In ringgit per coin"
  And the result has the methodology, the 2 definitions, the status "active", and the last and next update times
  And it has BNM's citation: author "Bank Negara Malaysia", title "Daily Kijang Emas Prices", year "2026"
  And it says "Source: Bank Negara Malaysia" with a link to https://data.bnm.gov.my/terms-of-use

Scenario: A dataset whose methodology BNM has not published
  Given BNM marks the methodology of auction_results as pending
  When the caller explains auction_results
  Then the result lists all 19 fields
  And methodology is null
  And the note says "BNM has not published the methodology for this dataset yet."

Scenario: A discontinued dataset
  Given liquidity_framework_monthly has the status "discontinued" and its last observation is May 2015
  When the caller explains liquidity_framework_monthly
  Then the status is "discontinued"
  And next_update is null
  And the note says "BNM no longer updates this dataset. Its last observation is May 2015."

Scenario Outline: An explain that fails
  Given <state>
  When the caller explains <slug>
  Then the result is the error "<message>"
  And no retry is made

  Examples:
    | state                                              | slug               | message                                                   |
    | data.bnm.gov.my has no dataset by that name        | fx_turnover_weekly | No dataset named fx_turnover_weekly on data.bnm.gov.my.   |
    | data.bnm.gov.my gives no answer in 30 s            | kijang_emas_daily  | data.bnm.gov.my did not answer.                           |
    | the page loads but has no metadata block           | kijang_emas_daily  | Could not read the metadata for kijang_emas_daily.        |
```

## Scope

**In:** one MCP tool, `explain_dataset(slug)`; each field's name, type, title, description and value labels; the methodology, usage notes and definitions; the status, first and last observation, last and next update; BNM's citation; the source line and terms link; the notes for a pending methodology and a discontinued dataset; the three errors.

**Out:**

- The sample rows, chart settings and download sizes on the page: not doing. `read_dataset` gives real rows.
- A cut-off for long metadata: not doing. The largest is 36 KB, for `loans_sector_monthly` (O3).
- Explaining several datasets in one call: not doing. One call for each dataset is enough.

## Open items

| ID | What | Type | Raised at | Owner | Status | Answer |
| -- | ---- | ---- | --------- | ----- | ------ | ------ |
| O1 | Can a program read the Variables and Methodology tabs of a dataset page? (from shape O6) | unproven | shape | user | Resolved | Yes. Each page holds a `DataCatalogueShow` block with `fields`, `methodology`, `notes`, `definitions`, `status`, update times and `cite`. All 215 parse. The fields equal the file's columns, except in 5 exchange rate datasets, which use one field, `<currency_code>`, for many currency columns. 2026-11-30 |
| O2 | A new tool, or an option on `read_dataset`? | question | spec p1 | user | Resolved | A new tool, `explain_dataset`. 2026-11-30 |
| O3 | What goes into the result? The median is 4.2 KB, and the largest is 36 KB. | question | spec p1 | user | Resolved | Fields, methodology, notes, definitions, status, observation dates, update times and the citation, with no cap. 2026-11-30 |
| O4 | What does the result say when BNM marks the methodology as pending? 36 datasets have this. | question | spec p1 | user | Resolved | `methodology` is null, and the note says "BNM has not published the methodology for this dataset yet." 2026-11-30 |
| O5 | The discontinued `liquidity_framework_monthly` still shows a next update of 2026-12-31, but its last observation is May 2015. Show that date? | question | spec p1 | user | Resolved | No. `next_update` is null for a discontinued dataset. 2026-11-30 |
| O6 | The metadata sits in the page's Astro props, an internal format of the site, not a public contract. A site change could break the parse. | flag | spec p1 | user | Accepted risk | The e2e test checks the fields of `kijang_emas_daily` on each push. When find-dataset's weekly job exists, it also explains all 215. A break shows as the error "Could not read the metadata for ...". 2026-11-30 |

_Never delete this section or its rows. See references/ledger.md._

## Glossary

- **Metadata** — data about a dataset: what each column means, its unit, and how BNM compiles it.
- **Slug** — the short ID of a dataset in its URL, such as `kijang_emas_daily`.
- **Methodology** — BNM's own text on where the data comes from and how it is put together.
- **Astro props** — data that the site's web framework, Astro, puts in the page for its scripts. It is not meant for other programs.
- **e2e** — end-to-end: one test that walks the whole slice as a user would.
