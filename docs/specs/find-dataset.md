# find-dataset

**Version:** v1 · **Status:** Refined · **Type:** Feature · **Project type:** API

**Shape doc:** docs/specs/bnm-open-data/shape.md
**Depends on:** read-dataset

An LLM finds the right data.bnm.gov.my dataset from the words in a plain question, then reads it with `read_dataset`. Without this tool, the user must know a slug, so most first questions fail.

## Brief

_Updated 2026-11-30 by /spec find-dataset pause 3._

**Where we are**

- Pause 2 is approved. Matches go as objects (O8).
- Pause 3 is written: the technical plan, in one part of the build (chunk).
- The catalogue page is 31 KB compressed, loads in 0.17 to 0.30 s, and parses in 0.03 s.
- 8 open items: 8 resolved, 0 open.
- 4 decisions are drafted for `DECISIONS.md`, numbered after the 6 from read-dataset.

**Your call**

- None. Running `/build find-dataset` approves the plan and the 4 decisions.

**Next:** `/build read-dataset` first, then `/build find-dataset`.

## Goal

**Locked:** 2026-11-30, by the user after the read-back. Copied from the shape.

Anyone can ask an LLM about any data.bnm.gov.my dataset and get an answer that cites its source.

Done when:

1. **Full catalogue.** Every dataset in the data.bnm.gov.my catalogue can be read through the MCP. _This slice completes it._
2. **Cites the source.** Each tool result carries the dataset name, its data.bnm.gov.my URL and its latest data date.
3. **One-line install.** A new user adds it to Claude Code with one command and no API key, and the first question works. _This slice completes it._
4. **In the registry.** It is listed in the official MCP Registry and installs from there.

## Problem

`read_dataset` needs a slug, such as `international_reserves_biweekly`, and a person asking Claude about reserves doesn't know it. The catalogue has 215 datasets in 35 sections, so Claude can't guess the slug either.

## Slice test

| Check                         | Result                                                                                       |
| ----------------------------- | -------------------------------------------------------------------------------------------- |
| Cuts every layer it needs     | yes: MCP tool, catalogue fetch from data.bnm.gov.my, the same package and CI                 |
| One e2e test walks it         | yes: start the built package over stdio, find "international reserves", read the first match |
| Worth shipping alone          | yes: a plain question now reaches any of the 215 datasets                                    |
| Fits (≤5 scenarios, ≤2 areas) | yes: 5 scenarios, 2 areas (the new tool, and a weekly CI job)                                |

**Path:** full. It adds a new tool and a new CI job.

## User story

As a person who asks Claude about Malaysian financial data, I want Claude to find the right BNM dataset from my words so that I get an answer without knowing any dataset names.

## Flow

```mermaid
flowchart LR
    U((Nadia)) -- "how did reserves move this year?" --> C[Claude]
    C -- "find_dataset(international reserves)" --> M[bnm-open-data-mcp]
    M -- gets catalogue --> P[data.bnm.gov.my]
    M -- 3 matches --> C
    C -- "read_dataset(international_reserves_biweekly)" --> M
    M -- newest rows + source --> C
    C -- figures, cites BNM --> U
```

Claude searches the catalogue with words from the question, picks a match, and reads it with the tool from read-dataset.

## Acceptance criteria

```gherkin
Scenario Outline: Find datasets by words from a question
  Given the data.bnm.gov.my catalogue lists 215 datasets
  When the caller searches for "<words>"
  Then the result has <count> matches, and the first is <slug> "<title>"
  And each match gives its slug, title, description, frequency, first date, latest date and URL
  And the result says "Source: Bank Negara Malaysia" with a link to https://data.bnm.gov.my/terms-of-use

  Examples:
    | words                  | count | slug                            | title                           |
    | international reserves | 3     | international_reserves_biweekly | Biweekly International Reserves |
    | ringgit exchange rate  | 6     | exchangerates                   | Monthly Exchange Rates          |

Scenario: More matches than the cap
  Given 35 catalogue datasets match "islamic"
  When the caller searches for "islamic" with no limit
  Then the result has 10 matches
  And it says 35 datasets match and more exist

Scenario: Browse the sections when the words miss
  Given no catalogue dataset matches "forex"
  When the caller searches for "forex"
  Then the result has no matches, and says to search with no words to list the sections
  When the caller searches with no words
  Then the result lists the 35 sections with their dataset counts, such as "financial-markets-foreign-exchange: 16"

Scenario Outline: The catalogue can't be read
  Given <state>
  When the caller searches for "international reserves"
  Then the result is the error "<message>"
  And no retry is made

  Examples:
    | state                                              | message                                       |
    | data.bnm.gov.my gives no answer in 30 s            | data.bnm.gov.my did not answer.               |
    | the catalogue page loads but has no dataset rows   | Could not read the data.bnm.gov.my catalogue. |

Scenario: Every catalogue dataset reads
  Given the catalogue lists 215 datasets
  When the weekly CI job lists every dataset and reads each one with read_dataset
  Then each of the 215 reads returns at least one row
```

## Scope

**In:** one MCP tool that searches the catalogue; 10 matches by default, up to 50; the section list for an empty search; the two errors for a catalogue that can't be read; a weekly CI job, with a manual button, that reads all 215 datasets.

**Out:**

- Rows for a date range: filter-rows.
- Variables, units and methodology: explain-dataset.
- The MCP Registry listing: registry-listing.
- Synonyms, such as "forex" for "foreign exchange": not doing. The section list covers a missed word.
- A cache of the catalogue page: not doing for now (D3 in read-dataset).

## Interface

The server gets a second MCP tool. The tool only reads, so it is marked read-only.

```mermaid
flowchart LR
    C[Claude] -- "query, limit" --> T["find_dataset"]
    T -- "datasets: slug, title, dates, url" --> C
    T -- "no query: sections + counts" --> C
    T -- "is_error + message" --> C
    C -- "slug" --> R["read_dataset"]
```

Claude sends words and gets matching datasets, or the section list for no words, then passes a slug to `read_dataset`.

On 30 November 2026, Nadia asks Claude how Malaysia's reserves moved this year.

1. Claude calls `find_dataset` with `query: "international reserves"`.
2. The tool returns 3 matches. The first is `international_reserves_biweekly`, with data up to 2026-11-13.
3. Claude calls `read_dataset` with that slug.
4. Claude tells Nadia how reserves moved, and cites BNM.

**Like:** looking up a subject in a library's card index before you ask for the book.

**Where it stops:** a card index knows synonyms that a librarian added. This search matches only the words that BNM wrote.

### Tool: `find_dataset`

**Annotations:** `readOnlyHint: true`, `openWorldHint: true`

**Description** (the text the LLM reads):

> Search the Bank Negara Malaysia data catalogue at data.bnm.gov.my for datasets that match all of your words, such as "international reserves" or "ringgit exchange rate". Returns up to 50 matches with their slug, title, description, frequency and dates. Call it with no words to list the 35 sections. Then call read_dataset with a slug to get the rows.

**Input:**

| Field | Type | Required | Rule |
| --- | --- | --- | --- |
| `query` | string | no | Default empty. Empty or only spaces lists the sections. |
| `limit` | integer | no | Default 10. A whole number of at least 1, or the call is rejected. A value over 50 becomes 50, and the note says so. |

**Matching:**

- The query and each dataset's slug, title, description and section are split into lowercase words of letters and digits.
- A dataset matches when each query word is the start of one of its words. "rate" matches "rates".
- Matches with more query words in the title come first. Ties keep the catalogue's own order.

**Result for a search** (structured content, with the same JSON as text):

```json
{
  "query": "international reserves",
  "total_matches": 3,
  "returned": 3,
  "truncated": false,
  "note": "3 datasets match.",
  "datasets": [
    {
      "slug": "international_reserves_biweekly",
      "title": "Biweekly International Reserves",
      "description": "Biweekly gross international reserves of Malaysia in US dollars, by component, at the middle and end of each month.",
      "frequency": "biweekly",
      "first_date": "1998-01-15",
      "latest_date": "2026-11-13",
      "url": "https://data.bnm.gov.my/data-catalogue/international_reserves_biweekly"
    }
  ],
  "source": "Source: Bank Negara Malaysia",
  "terms_url": "https://data.bnm.gov.my/terms-of-use"
}
```

- `datasets` is shown with 1 of the 3 matches. The next two are `external_reserves_monthly` and `external_reserves_annual`.
- `frequency` is the catalogue's own word: `daily`, `biweekly`, `monthly`, `quarterly`, `half_yearly`, `yearly` or `irregular`.
- `first_date` and `latest_date` are `"not dated"` for the 3 datasets with no dates.
- With no match, `datasets` is empty, and `note` says: "No dataset matches \"forex\". Search with no words to list the 35 sections."
- When more match than the limit, `note` says: "Showing 10 of 35 matches. Ask for up to 50 with limit."

**Result for no words:**

```json
{
  "query": "",
  "sections": [
    {"section": "financial-markets-interest-rates", "datasets": 11},
    {"section": "financial-markets-foreign-exchange", "datasets": 16}
  ],
  "note": "35 sections, 215 datasets. Search with a section's words to list its datasets.",
  "source": "Source: Bank Negara Malaysia",
  "terms_url": "https://data.bnm.gov.my/terms-of-use"
}
```

- `sections` is shown with 2 of the 35. They keep the catalogue's own order.

**Errors** (a tool result with `is_error: true` and one line of text):

| When | Text |
| --- | --- |
| data.bnm.gov.my gives no answer in 30 s, or answers with a 5xx | `data.bnm.gov.my did not answer.` |
| The catalogue page loads but has no dataset rows | `Could not read the data.bnm.gov.my catalogue.` |

## Technical plan

### Approach

A new module, `catalogue.py`, gets the catalogue page with the HTTP helper and errors from `bnm.py`. It reads each row's `data-*` attributes with Python's built-in HTML parser. Search and the section list run on that list in memory. `server.py` adds the `find_dataset` tool next to `read_dataset`. The test that reads all 215 datasets runs in a weekly CI job, not on each push.

Nothing in the repo is built yet. This plan reuses the files and names that the read-dataset plan creates, so `/build read-dataset` must run first.

Relies on: Python and the MCP SDK v2 (D1); fresh fetch, no cache (D3); a live e2e test (D4); matches as objects (D7); word-start matching (D8); the `data-*` attributes on the catalogue page (D9); the full test weekly, not on each push (D10).

```mermaid
flowchart TB
    subgraph client["user's machine"]
        S["server.py: MCPServer"] -- "query, limit" --> CT["catalogue.py: find()"]
        CT -- "GET with 30 s timeout" --> H["bnm.py: HTTP helper, SiteDown"]
    end
    subgraph bnm["data.bnm.gov.my"]
        PG["/data-catalogue"]
    end
    H -- "GET" --> PG
    PG -- "HTML, 215 rows with data-* attributes" --> H
    subgraph ci["GitHub Actions"]
        W["full-catalogue.yml, weekly"] -- "pytest -m full" --> FT["test_full_catalogue.py"]
    end
```

```mermaid
sequenceDiagram
    participant C as Claude Code
    participant S as server.py
    participant K as catalogue.py
    participant W as data.bnm.gov.my
    C->>S: tools/call find_dataset("international reserves")
    S->>K: find("international reserves", 10)
    K->>W: GET /data-catalogue
    W-->>K: 200, 31 KB compressed
    K->>K: parse 215 rows, match words, rank
    K-->>S: 3 matches
    S-->>C: structured content + JSON text
```

A search makes one request, then matches in memory.

1. Claude Code sends `tools/call` for `find_dataset` over stdio.
2. `server.py` passes the query and the limit to `catalogue.find()`.
3. `catalogue.py` gets the catalogue page through the HTTP helper in `bnm.py`.
4. It reads 215 rows from their `data-*` attributes in 0.03 s.
5. It keeps the rows where each query word starts a word, and ranks them by title hits.
6. `server.py` returns the 3 matches as structured content, and as JSON text.

**Like:** reading the spine labels on a full shelf, then pulling out the books that match.

**Where it stops:** spine labels stay on the books. If BNM drops the `data-*` attributes, the tool returns the catalogue error, and the weekly job fails.

### Changes

| File | What changes | Why |
| --- | --- | --- |
| `src/bnm_open_data_mcp/catalogue.py` | New. `load()` gets `/data-catalogue` through the `bnm.py` HTTP helper, and parses each element that has `data-id` with `html.parser`. No rows gives `CatalogueUnreadable`. `find(query, limit)` splits words, matches word starts, ranks by title hits, then by catalogue order. `sections()` counts datasets for each section in catalogue order. | Scenarios 1 to 4. |
| `src/bnm_open_data_mcp/server.py` | Add the `find_dataset` tool with the description, input schema and annotations from the Interface. Map `SiteDown` and `CatalogueUnreadable` to an `is_error` result. | Scenarios 1 to 4, and the Interface contract. |
| `tests/test_catalogue.py` | New. Live tests for both search examples, the cap and the section list. A mock transport that times out, for the site-down error. A small saved HTML page with no rows, for the catalogue error. | Scenarios 1 to 4. |
| `tests/test_e2e.py` | Add `test_stdio_find_then_read`: through the built wheel, find "international reserves", then read the first match. | The e2e test. Done when 3. |
| `tests/test_full_catalogue.py` | New, marked `full`. Loads the catalogue, then reads each dataset with `read_dataset` and a limit of 1, 4 at a time. Fails with the list of slugs that returned no rows or an error. | Scenario 5, and Done when 1. |
| `pyproject.toml` | Register the `full` marker. Set `addopts = "-m 'not full'"`, so a push runs only the fast tests. | The weekly full test (O6). |
| `.github/workflows/full-catalogue.yml` | New. A weekly schedule, Monday 02:00 UTC, and a manual button. It runs `uv run pytest -m full`. | The weekly full test (O6), and scenario 5. |
| `README.md` | Add `find_dataset` next to `read_dataset` in the tool list, outside the zuko block. | Users see the new tool. |

Reusing: the HTTP helper, the 30 s timeout and `SiteDown` from `bnm.py`; the `MCPServer` instance in `server.py`; the stdio e2e set-up in `tests/test_e2e.py`; `ci.yml` without change. `read_dataset` stays as it is.

### Earn-it

| Added | Triggered by |
| --- | --- |
| `catalogue.py` as a new module | Scenarios 1 to 4. It holds the parse and the search, which `bnm.py` does not need. |
| `html.parser`, from the standard library | The catalogue parse (O1). It reads the `data-*` attributes, with no new dependency. |
| The `full` marker and `addopts` | The weekly full test (O6). A push must not send 430 requests to data.bnm.gov.my. |
| `full-catalogue.yml` | Scenario 5, and the weekly full test (O6). |
| 4 reads at a time in the full test | Scenario 5. By estimate, one at a time takes about 2 minutes, and 4 at a time about 30 s. |

No search index, no synonyms and no catalogue cache. 215 rows match in well under 1 ms.

### Non-functionals

|                      |                                                                               |
| -------------------- | ----------------------------------------------------------------------------- |
| **Load**             | One request to data.bnm.gov.my for each search. The weekly job sends about 430 requests. |
| **Breaks first**     | Nothing at 10 times the catalogue. By estimate, 2,150 rows would be about 310 KB compressed and parse in about 0.3 s. |
| **Security surface** | Local process only. The query is used only for matching and never goes into a URL. The parser reads attributes and runs no script from the page. No secrets. It stores nothing. |
| **Proof it works**   | The weekly job passes. On each call, one line to stderr: `find_dataset query="international reserves" matches=3 ms=260`. |
| **Rollout**          | No flag: a new tool in the next release. Rollback: yank the release on PyPI. `read_dataset` still works on the earlier version. |

### Test plan

| Scenario | Test | Command | Point |
| -------- | ---- | ------- | ----- |
| Find datasets by words from a question | `tests/test_catalogue.py::test_find` (both examples) | `uv run pytest tests/test_catalogue.py -k test_find` | 3 |
| More matches than the cap | `tests/test_catalogue.py::test_cap` | `uv run pytest tests/test_catalogue.py -k cap` | — |
| Browse the sections when the words miss | `tests/test_catalogue.py::test_no_match_and_sections` | `uv run pytest tests/test_catalogue.py -k sections` | — |
| The catalogue can't be read | `tests/test_catalogue.py::test_site_down`, `::test_no_rows` | `uv run pytest tests/test_catalogue.py -k "site_down or no_rows"` | — |
| Every catalogue dataset reads | `tests/test_full_catalogue.py::test_every_dataset_reads` | `uv run pytest -m full` | 1 |

**E2E:** `tests/test_e2e.py::test_stdio_find_then_read`. It starts the built wheel through `uvx`, finds "international reserves", reads the first match, and checks its name and the source line.

### Chunks

One part of the build (chunk) holds all 8 file changes. The slice touches one package and one new workflow.

### Risks

| Risk | Mitigation |
| --- | --- |
| BNM drops or renames the `data-*` attributes. | The tool returns the catalogue error, not "no matches". The e2e test fails on the next push, and the weekly job fails too. |
| The match counts in the scenarios change as BNM adds datasets. | The tests check that the first match is right and that the count is at least the spec's count. They don't check an exact count. |
| The weekly job fails because data.bnm.gov.my is down, not because a dataset broke. | The failure lists each slug that failed. All 215 failing points at the site. A rerun from the manual button tells the two apart. |
| The 4 drafted decisions here are numbered after the 6 in read-dataset (D7 to D10, after D1 to D6). | `/build read-dataset` runs first and appends its 6 decisions (D1 to D6). If the order changes, `/build` numbers each entry one more than the highest in the file. |

### Decisions to record

## D7 · 2026-11-30 · Send catalogue matches as objects

Why: each match labels its own fields, so the LLM is less likely to mix up a title and a description. At 50 matches at most, the size cost is small.
Rejected: column names plus value lists like read-dataset's rows (18% smaller for 10 matches, but unlabelled).
Source: specs/find-dataset.md
Status: active

## D8 · 2026-11-30 · Match a search word to the start of a word

Why: BNM titles use plurals. With whole-word matching, "ringgit exchange rate" finds 0 datasets. With word-start matching, it finds 6.
Rejected: whole words only (misses plurals), any word matches (too broad: "international reserves" would also return all 13 datasets that say "reserves").
Source: specs/find-dataset.md
Status: active

## D9 · 2026-11-30 · Read the catalogue from its data-* attributes

Why: each of the 215 catalogue rows carries its slug, title, description, section, frequency and dates as attributes, and all 215 parse. Attributes don't change when the page's look changes.
Rejected: the visible text of the page (breaks on a change of layout), a JSON listing (data.bnm.gov.my has none).
Source: specs/find-dataset.md
Status: active

## D10 · 2026-11-30 · Read all 215 datasets weekly, not on each push

Why: the full test sends about 430 requests and 51 MB to data.bnm.gov.my. A weekly run catches a broken dataset within 7 days and keeps the load low.
Rejected: on each push (430 requests each time), by hand only (a break goes unseen until someone runs it).
Source: specs/find-dataset.md
Status: active

## Open items

| ID | What | Type | Raised at | Owner | Status | Answer |
| -- | ---- | ---- | --------- | ----- | ------ | ------ |
| O1 | The catalogue has no JSON listing, and a redesign could break a parse of the HTML (from shape O2) | unproven | shape | user | Resolved | Each catalogue row carries `data-id`, `data-title`, `data-desc`, `data-section`, `data-freq`, `data-start` and `data-key`. All 215 rows parse, and all 215 dataset page titles match their catalogue titles. 2026-11-30 |
| O2 | How many matches does a search return? | question | spec p1 | user | Resolved | 10 by default, and the caller may ask for up to 50. 2026-11-30 |
| O3 | Must every search word match, or any word? | question | spec p1 | user | Resolved | Every word must match the slug, title, description or section. Title hits rank first. 2026-11-30 |
| O4 | Whole-word match misses plurals: "ringgit exchange rate" finds 0, since titles say "Rates". Match a word to the start of a longer word? With that, it finds 6. | question | spec p1 | user | Resolved | Yes. A search word matches any word that starts with it. 2026-11-30 |
| O5 | What does an empty search do? | question | spec p1 | user | Resolved | It lists the 35 sections with their dataset counts. 2026-11-30 |
| O6 | When does the test that reads all 215 datasets run? It sends about 430 requests and 51 MB. | question | spec p1 | user | Resolved | Weekly in CI, and by hand with a manual button. Pushes run only the fast tests. 2026-11-30 |
| O7 | What does the tool say when the catalogue page loads but has no dataset rows, for example after a redesign? | question | spec p1 | user | Resolved | The error "Could not read the data.bnm.gov.my catalogue." 2026-11-30 |
| O8 | Send each match as one object with named fields, or as column names plus value lists like the rows in read-dataset (D6)? For 10 real matches, objects are 4,006 bytes and lists are 3,300, so objects are 18% bigger. | question | spec p2 | user | Resolved | Objects. Each match labels its own fields. 2026-11-30 |

_Never delete this section or its rows. See references/ledger.md._

## Glossary

- **MCP** — Model Context Protocol, the standard that lets an LLM client such as Claude call tools from a separate server.
- **Slug** — the short ID of a dataset in its URL, such as `fx_turnover_daily`.
- **Section** — one of the 35 groups on the catalogue page, such as `financial-markets-foreign-exchange`.
- **stdio** — the client starts the server as a child process and talks to it through standard input and output.
- **CI** — continuous integration, which runs the tests on each push.
- **`data-*` attribute** — extra data stored on an HTML element, such as `data-title="Daily Kijang Emas Prices"`. It does not show on the page.
- **pytest marker** — a label on a test, so a run can include or skip it, such as `-m full`.
- **Wheel** — the built, ready-to-install form of a Python package.
- **e2e** — end-to-end: one test that walks the whole slice as a user would.
