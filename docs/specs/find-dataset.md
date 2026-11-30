# find-dataset

**Version:** v1 · **Status:** Draft · **Type:** Feature · **Project type:** API

**Shape doc:** docs/specs/bnm-open-data/shape.md
**Depends on:** read-dataset

An LLM finds the right data.bnm.gov.my dataset from the words in a plain question, then reads it with `read_dataset`. Without this tool, the user must know a slug, so most first questions fail.

## Brief

_Updated 2026-11-30 by /spec find-dataset pause 1._

**Where we are**

- Pause 1 is written: scope and acceptance.
- The catalogue page question from the shape is resolved (O1). Each of the 215 rows carries its slug, title, description, section, frequency and dates as HTML attributes.
- 5 scenarios. The slice test passes.
- 7 open items: 5 resolved, 2 open (O4, O7).

**Your call**

- Match a search word to the start of a longer word, so "rate" finds "Rates" (O4). `fits Done when 3`
- What to say when the catalogue can't be read (O7). `detail only`
- Approve pause 1. `detail only`

**Next:** Answer the 2 questions, then approve pause 1.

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

_Never delete this section or its rows. See references/ledger.md._

## Glossary

- **MCP** — Model Context Protocol, the standard that lets an LLM client such as Claude call tools from a separate server.
- **Slug** — the short ID of a dataset in its URL, such as `fx_turnover_daily`.
- **Section** — one of the 35 groups on the catalogue page, such as `financial-markets-foreign-exchange`.
- **stdio** — the client starts the server as a child process and talks to it through standard input and output.
- **CI** — continuous integration, which runs the tests on each push.
- **e2e** — end-to-end: one test that walks the whole slice as a user would.
