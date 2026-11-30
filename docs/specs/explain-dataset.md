# explain-dataset

**Version:** v1 · **Status:** Refined · **Type:** Feature · **Project type:** API

**Shape doc:** docs/specs/bnm-open-data/shape.md
**Depends on:** read-dataset

A new tool, `explain_dataset`, tells the LLM what each column of a dataset means, its unit and its codes, and how BNM compiles the data. With it, the LLM reads `selling` as ringgit per coin and `one_oz` as a 1 oz coin, and doesn't sum prices across rows.

## Brief

_Updated 2026-11-30 by /spec explain-dataset pause 3._

**Where we are**

- Pause 2 is approved: one tool, its result, 2 notes and 3 errors.
- Pause 3 is written: the technical plan, in one part of the build (chunk).
- The largest page is about 22 KB compressed, loads in 0.17 to 0.40 s, and its props decode in 4 ms.
- 6 open items: 5 resolved, 1 accepted risk, 0 open.
- 5 decisions are drafted for `DECISIONS.md`.

**Your call**

- None. Running `/build explain-dataset` approves the plan and the 5 decisions.

**Next:** `/build read-dataset` first, then `/build explain-dataset`.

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

## Interface

The server gets a third MCP tool. It only reads, so it is marked read-only. The descriptions of `read_dataset` and `find_dataset` each gain one sentence that points to it.

```mermaid
flowchart LR
    C[Claude] -- "slug" --> T["explain_dataset"]
    T -- "fields, methodology, notes, definitions, status, dates, citation" --> C
    T -- "is_error + message" --> C
    C -- "slug, filters with the right codes" --> R["read_dataset"]
```

Claude asks what a dataset means, then reads it with the right codes and units in mind.

On 30 November 2026, Nadia asks Claude what the Kijang Emas selling price is.

1. Claude calls `explain_dataset` with `slug: "kijang_emas_daily"`.
2. The tool returns 4 fields. `selling` is "In ringgit per coin", and `one_oz` is "1 oz".
3. The methodology says that Maybank sets the prices each trading day from the gold spot price.
4. Claude tells Nadia what the price means, and cites BNM.

**Like:** reading the key printed under a table before you read the numbers in it.

**Where it stops:** a printed key never changes. BNM can edit this metadata, so each call gets it fresh.

### Tool: `explain_dataset`

**Annotations:** `readOnlyHint: true`, `openWorldHint: true`

**Description** (the text the LLM reads):

> Explain one Bank Negara Malaysia dataset from data.bnm.gov.my: what each column means, its unit and its codes, how BNM compiles the data, and when it is next updated. Give its slug, such as kijang_emas_daily. Call it before you read a dataset whose columns or units you don't know.

**Input:**

| Field | Type | Required | Rule |
| --- | --- | --- | --- |
| `slug` | string | yes | The dataset slug. The same check as `read_dataset`. |

**Result** (structured content, with the same JSON as text):

```json
{
  "dataset": {
    "slug": "kijang_emas_daily",
    "name": "Daily Kijang Emas Prices",
    "description": "Daily selling and buying prices of the Kijang Emas gold bullion coin, in ringgit per coin, for the 1 oz, ½ oz and ¼ oz coins.",
    "url": "https://data.bnm.gov.my/data-catalogue/kijang_emas_daily"
  },
  "frequency": "daily",
  "status": "active",
  "first_observation": "23 Jul 2001",
  "last_observation": "30 Nov 2026",
  "last_updated": "2026-11-30T09:31:03+08:00",
  "next_update": "2026-12-01T12:00:00+08:00",
  "fields": [
    {
      "name": "weight",
      "type": "String",
      "title": "Weight",
      "description": "The coin's weight of gold: 1 oz (`one_oz`), ½ oz (`half_oz`) or ¼ oz (`quarter_oz`).",
      "values": { "one_oz": "1 oz", "half_oz": "½ oz", "quarter_oz": "¼ oz" }
    },
    {
      "name": "selling",
      "type": "Float",
      "title": "Selling Price",
      "description": "The price a buyer pays Maybank for one coin on the day. In ringgit per coin. It is a price, so never sum it across rows."
    }
  ],
  "methodology": "Kijang Emas is Malaysia's gold bullion coin, with 999.9 gold purity, issued by BNM since 18 July 2001 ...",
  "notes": "1. Prices are for weekdays, plus the Saturdays banks were open until they moved to a five-day week on 1 February 2006.",
  "definitions": [
    { "term": "Selling price", "definition": "Price a buyer pays Maybank for a coin." },
    { "term": "Buying price", "definition": "Price Maybank pays to buy a coin back." }
  ],
  "citation": {
    "author": "Bank Negara Malaysia",
    "title": "Daily Kijang Emas Prices",
    "year": "2026",
    "url": "https://data.bnm.gov.my/data-catalogue/kijang_emas_daily"
  },
  "note": null,
  "source": "Source: Bank Negara Malaysia",
  "terms_url": "https://data.bnm.gov.my/terms-of-use"
}
```

- `fields` is shown with 2 of the 4 fields, and `methodology` is cut here. The tool returns each in full.
- Each field has `name`, `type`, `title` and `description`. `values` is there only when BNM gives code labels.
- The text is BNM's, copied as it is. `first_observation` and `last_observation` keep BNM's own form, such as "May 2015".
- `frequency` is BNM's value in lowercase: `daily`, `monthly`, and so on.
- In 5 exchange rate datasets, one field named `<currency_code>` stands for many currency columns. It is returned as BNM wrote it, with its description, such as "One of 27 columns".
- `methodology`, `notes` and `definitions` are `null` when BNM gives none.

### Notes

| When | `note` |
| --- | --- |
| BNM marks the methodology as pending | `BNM has not published the methodology for this dataset yet.` |
| The status is `discontinued` | `BNM no longer updates this dataset. Its last observation is May 2015.` `next_update` is `null`. |
| Neither | `null` |

### Errors (a tool result with `is_error: true` and one line of text)

| When | Text |
| --- | --- |
| data.bnm.gov.my has no dataset with that slug | `No dataset named fx_turnover_weekly on data.bnm.gov.my.` |
| data.bnm.gov.my gives no answer in 30 s, or answers with a 5xx | `data.bnm.gov.my did not answer.` |
| The page loads but has no metadata block | `Could not read the metadata for kijang_emas_daily.` |

### Changes to the other tool descriptions

- `read_dataset` adds: "Call explain_dataset to learn what each column means and its unit."
- `find_dataset` adds: "Call explain_dataset for a dataset's columns and method."

## Technical plan

### Approach

A new module, `metadata.py`, gets the dataset page with the HTTP helper and errors from `bnm.py`. It finds the `astro-island` element whose `component-url` names `DataCatalogueShow`, and decodes its `props` attribute. Astro wraps each value as `[0, value]` for a plain value or an object, and `[1, list]` for a list. `server.py` adds `explain_dataset`, and one sentence to each of the other tool descriptions.

Nothing in the repo is built yet. This plan reuses the files and names that the read-dataset plan creates, so `/build read-dataset` must run first. It works with or without find-dataset and filter-rows.

Relies on: fresh fetch, no cache (D3); a live e2e test (D4); a separate tool (D22); all metadata, with no cap (D23); the page's Astro props (D24); no next update when discontinued (D25); a note for a pending methodology (D26).

```mermaid
flowchart TB
    subgraph server["bnm-open-data-mcp"]
        S["server.py: explain_dataset tool"] -- "slug" --> MD["metadata.py: explain()"]
        MD -- "GET, 30 s timeout" --> H["bnm.py: HTTP helper, slug check, errors"]
        MD -- "props attribute" --> DEC["metadata.py: decode_props()"]
    end
    H -- "GET /data-catalogue/{slug}" --> W[data.bnm.gov.my]
    W -- "HTML with astro-island props" --> H
```

```mermaid
sequenceDiagram
    participant C as Claude Code
    participant S as server.py
    participant M as metadata.py
    participant W as data.bnm.gov.my
    C->>S: tools/call explain_dataset(kijang_emas_daily)
    S->>M: explain("kijang_emas_daily")
    M->>W: GET /data-catalogue/kijang_emas_daily
    W-->>M: 200, about 20 KB compressed
    M->>M: find DataCatalogueShow island, decode props
    M->>M: keep fields, methodology, notes, definitions, status, dates, cite
    M-->>S: dict with note
    S-->>C: structured content + JSON text
```

An explain makes one request, then decodes one attribute of the page.

1. Claude Code sends `tools/call` for `explain_dataset` over stdio.
2. `metadata.explain()` checks the slug, then gets the page through the `bnm.py` helper.
3. It finds the `DataCatalogueShow` island, and decodes its `props` in about 4 ms.
4. It keeps the parts that the Interface lists, and drops the sample rows and the chart settings.
5. It sets `next_update` to null for a discontinued dataset, and adds the note.
6. `server.py` returns the dict as structured content, and as JSON text.

**Like:** opening a parcel and keeping the manual, but not the packing foam.

**Where it stops:** a parcel's manual is printed once. If the site changes how it packs the page, the tool returns "Could not read the metadata", and the tests fail.

### Changes

| File | What changes | Why |
| --- | --- | --- |
| `src/bnm_open_data_mcp/metadata.py` | New. `explain(slug)` gets the page through the `bnm.py` helper. A 404 gives `DatasetNotFound`. `find_island()` uses `html.parser` to find the `astro-island` with `DataCatalogueShow` in `component-url`. `decode_props()` unwraps `[0, x]` and `[1, list]`. Any other wrapper, or no island, gives `MetadataUnreadable`. It builds the result and the 2 notes. | Scenarios 1 to 4. |
| `src/bnm_open_data_mcp/server.py` | Add the `explain_dataset` tool with the description, input schema and annotations from the Interface. Map `MetadataUnreadable` to an `is_error` result. Add one sentence to the `read_dataset` description, and to the `find_dataset` description when that tool exists. | Scenarios 1 to 4, and the Interface contract. |
| `tests/test_metadata.py` | New. Live tests for `kijang_emas_daily`, `auction_results` and `liquidity_framework_monthly`. A mock transport that times out. A small saved page with no island, for the metadata error. Unit tests for `decode_props()` on a sample with both wrappers. | Scenarios 1 to 4. |
| `tests/test_e2e.py` | Add `test_stdio_explain`: through the built wheel, explain `kijang_emas_daily`, and check the 4 field names and the source line. | The e2e test. |
| `tests/test_full_catalogue.py` | Only when find-dataset is built: also call `explain()` for each of the 215 datasets, and list each slug that fails. | The page-format risk (O6). |
| `README.md` | Add `explain_dataset` to the tool list, outside the zuko block. | Users see the new tool. |

Reusing: the HTTP helper, the 30 s timeout, the slug check, `SiteDown` and `DatasetNotFound` from `bnm.py`; the `MCPServer` instance in `server.py`; the stdio set-up in `tests/test_e2e.py`. No new dependency: `html.parser` and `json` are in the standard library.

### Earn-it

| Added | Triggered by |
| --- | --- |
| `metadata.py` as a new module | Scenarios 1 to 4. The page parse and the decode are not needed by `bnm.py`. |
| `decode_props()` | Scenario 1. The props are wrapped in Astro's own format. |
| `MetadataUnreadable` | Scenario 4. A changed page must give a clear error, not a crash or an empty result. |
| The change to `test_full_catalogue.py` | The page-format risk (O6). A break in one page type shows within 7 days. |

No cache, no cut-off for long metadata, and no batch call. No scenario asks for them.

### Non-functionals

|                      |                                                                               |
| -------------------- | ----------------------------------------------------------------------------- |
| **Load**             | One request to data.bnm.gov.my for each explain. The weekly job adds 215 requests, when it exists. |
| **Breaks first**     | Result size for the LLM, not the server. The largest result is about 36 KB today, for `loans_sector_monthly`. At 10 times that, add a `sections` input. |
| **Security surface** | Local process only. The slug passes the same check as `read_dataset` before it goes into a URL. The parser reads one attribute as JSON, and runs no script from the page. No secrets. It stores nothing. |
| **Proof it works**   | The e2e test passes in CI. On each call, one line to stderr: `explain_dataset slug=kijang_emas_daily fields=4 bytes=4193 ms=210`. |
| **Rollout**          | No flag: a new tool in the next release. Rollback: yank the release on PyPI. The other tools work on the earlier version. |

### Test plan

| Scenario | Test | Command | Point |
| -------- | ---- | ------- | ----- |
| Explain a dataset | `tests/test_metadata.py::test_explain` | `uv run pytest tests/test_metadata.py -k "test_explain"` | 2 |
| A dataset whose methodology BNM has not published | `tests/test_metadata.py::test_methodology_pending` | `uv run pytest tests/test_metadata.py -k pending` | — |
| A discontinued dataset | `tests/test_metadata.py::test_discontinued` | `uv run pytest tests/test_metadata.py -k discontinued` | — |
| An explain that fails | `tests/test_metadata.py::test_unknown_slug`, `::test_site_down`, `::test_no_island` | `uv run pytest tests/test_metadata.py -k "unknown or site_down or no_island"` | — |

**E2E:** `tests/test_e2e.py::test_stdio_explain`. It starts the built wheel through `uvx`, explains `kijang_emas_daily`, and checks the 4 field names and the source line.

### Chunks

One part of the build (chunk) holds all 6 file changes. They all serve one tool.

### Risks

| Risk | Mitigation |
| --- | --- |
| The site changes how Astro packs the props, or renames `DataCatalogueShow`. | Accepted (O6). The tool returns the metadata error. The e2e test fails on the next push, and the weekly job, when it exists, names each failing slug. |
| BNM edits a field description, and a test that checks exact text fails. | Tests check field names, `values` keys and that "ringgit" is in the `selling` description. They don't check whole sentences. |
| `auction_results` gets its methodology, or `liquidity_framework_monthly` comes back. | The test picks the datasets from the live catalogue: any one with `methodology_pending`, and any one with status `discontinued`. It skips when none is left. |
| These 5 drafted decisions come after the 7 in filter-rows (D22 to D26, after D15 to D21). | If the build order changes, `/build` numbers each entry one more than the highest in the file. |

### Decisions to record

## D22 · 2026-11-30 · Explain a dataset with its own tool, explain_dataset

Why: reads stay small, and the LLM asks for metadata only when it needs units or meanings.
Rejected: an option on `read_dataset` (bigger results, and one tool with two jobs).
Source: specs/explain-dataset.md
Status: active

## D23 · 2026-11-30 · Return all the useful metadata, with no cap

Why: the median result is 4.2 KB, and the largest is 36 KB, for `loans_sector_monthly`. One call gives the LLM all it needs.
Rejected: fields only, with a `sections` input for the rest (one more call when the LLM needs a definition).
Source: specs/explain-dataset.md
Status: active

## D24 · 2026-11-30 · Read metadata from the page's Astro props

Why: each of the 215 dataset pages carries its fields, methodology, notes, definitions, status and citation in one `DataCatalogueShow` block, and all 215 parse.
Rejected: waiting for a BNM metadata API (none exists, and it may never come).
Source: specs/explain-dataset.md
Status: active

## D25 · 2026-11-30 · Give no next update for a discontinued dataset

Why: `liquidity_framework_monthly` is discontinued, with its last observation in May 2015, but still shows a next update of 2026-12-31. An LLM could promise data that will not come.
Rejected: BNM's value as it is (it says new data is due).
Source: specs/explain-dataset.md
Status: active

## D26 · 2026-11-30 · Say when BNM has not published a methodology

Why: 36 datasets have their methodology marked pending. A null field and a note tell the LLM that the gap is BNM's, not a fault.
Rejected: leaving the field out (the LLM may not see that it is missing).
Source: specs/explain-dataset.md
Status: active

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
