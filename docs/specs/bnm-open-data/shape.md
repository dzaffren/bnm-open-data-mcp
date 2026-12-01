# BNM open data MCP

**Project type:** API / service · **Status:** Done

## Brief

_Updated 2026-11-30 by /shape continue._

**Where we are**

- The goal changed: MVP1 runs the server on your own machine. The release is a later idea, MVP2.
- Points 1 and 2 are met. Point 3 is owed by a new slice, local-install.
- 6 slices, 5 shipped. 10 open items, none open.

**Your call**

- Which slice do we spec first?

**Next:** `/spec local-install`

## Goal

**Locked:** 2026-11-30, by the user after the read-back. Changed from the first goal (O8).

Anyone can run the MCP on their own machine and ask an LLM about any data.bnm.gov.my dataset, with an answer that cites its source.

Done when:

1. **Full catalogue.** Every dataset in the data.bnm.gov.my catalogue can be read through the MCP.
   Met 2026-11-30 by find-dataset: test_every_dataset_reads lists the live catalogue and reads all 215 datasets with read_dataset, with 0 failures.
2. **Cites the source.** Each tool result carries the dataset name, its data.bnm.gov.my URL and its latest data date.
   Met 2026-11-30 by read-dataset: test_stdio_read runs the built package and gets the dataset name, its data.bnm.gov.my URL, its latest data date and the source line.
3. **One-line install from GitHub.** A new user adds it to Claude Code with one command from the GitHub repo and no API key, and the first question works.
   Met 2026-12-01 by local-install: test_zip_install installs a zip of HEAD with uvx --from, lists the 3 tools and reads external_reserves_monthly with the source line.

## Problem

BNM published 215 datasets on data.bnm.gov.my on 30 November 2026, but no LLM client can read them. The existing BNM MCP servers cover only a few OpenAPI series, such as FX, OPR and gold, so people still find, download and read each dataset by hand.

## Today

```mermaid
flowchart LR
    N((Nadia)) -- asks about reserves --> C[Claude]
    C -- calls --> E[Existing BNM MCPs]
    E -- FX, OPR, gold only --> A[api.bnm.gov.my]
    C -. no tool for reserves .-> N
    N -- searches, downloads CSV --> P[data.bnm.gov.my<br/>215 datasets]
```

On 30 November 2026, Nadia, an economics student, wants to know how Malaysia's international reserves moved this year.

1. Nadia asks Claude about reserves.
2. Claude calls an existing BNM MCP, but it knows only FX, OPR and gold.
3. Claude has no answer from BNM data, so Nadia opens data.bnm.gov.my.
4. She searches the catalogue and downloads the reserves CSV.
5. She reads the numbers herself.

**Like:** a librarian who can read only three books, so you go to the shelves yourself.

**Where it stops:** a library visit happens once. Nadia repeats these steps for each new question.

## Slices

```mermaid
flowchart LR
    S1[1 read-dataset] -- package to find from --> S2[2 find-dataset]
    S1 -- package to list --> S3[3 registry-listing]
    S1 -- rows to filter --> S4[4 filter-rows]
    S1 -- datasets to explain --> S5[5 explain-dataset]
    S1 -- package to install from GitHub --> S6[6 local-install]
```

| # | Slice | Completes | What ships | Why this order |
|---|-------|-----------|------------|----------------|
| 1 | read-dataset | 2 | One tool reads a dataset by its slug and returns its latest rows with the name, URL and data date. The package installs with one command, and CI runs one e2e test. | This is the thinnest working version. It sets the stack, the package and CI for each later slice. |
| 2 | find-dataset | 1 | One tool searches the catalogue by keyword, so a plain question finds the right slug. | Without it, the user must know a slug. With it, any dataset is reachable from a plain question. |
| 3 | registry-listing | none | The package is published to the official MCP Registry. | People can find it while the new portal is still news. It needs only slice 1. |
| 4 | filter-rows | none | The read tool takes a date range, so a long daily series returns only the rows asked for. | It makes answers better on big datasets. Slices 1 to 3 work without it. |
| 5 | explain-dataset | none | One tool returns the variables, units and methodology of a dataset, so the LLM reads numbers correctly. | It improves answers, but no Done when point needs it. |
| 6 | local-install | 3 | The README gives one command that installs the server from the GitHub repo, and a test proves that the command installs and answers. | The README install line uses PyPI, where nothing is published, so a new user cannot install it today. It needs only slice 1. |

## Not doing

- **A hosted remote URL.** A local package meets one-line install at $0. We revisit it if people ask for a URL (O4).
- **A release to PyPI and the MCP Registry (MVP2).** The user works at BNM, and a public package could read as official. It becomes a later idea, `bnm-open-data-release`, once the conflict of interest is cleared (O8).
- **Removing the release files.** `publish.yml`, `registry-publish.yml`, `listing-check.yml`, `server.json` and `scripts/check_versions.py` stay, turned off on GitHub. MVP2 uses them as they are (O10).
- **A wrapper for the api.bnm.gov.my OpenAPI.** The BNM OpenAPI page says that it uses the same data as the catalogue. Existing MCPs already wrap it, and the goal names only the catalogue.

## Open items

| ID | What | Type | Raised at | Owner | Status | Answer |
| -- | ---- | ---- | --------- | ----- | ------ | ------ |
| O1 | Language, package registry, CI and test tools for the first slice | question | shape | user | Handed to read-dataset | The first slice sets the stack at /spec pause 1. 2026-11-30 |
| O2 | The catalogue has no JSON listing. The 215 slugs are only in the HTML of data.bnm.gov.my/data-catalogue, and a redesign could break the parse. | unproven | shape | user | Handed to find-dataset | Settle at /spec find-dataset. 2026-11-30 |
| O3 | Some datasets may be too big to send whole to an LLM. fx_turnover_daily is 66 KB of CSV. The largest is not known. | flag | shape | user | Handed to read-dataset | Measure the largest and set a row cap at /spec. 2026-11-30 |
| O4 | Is a hosted remote URL part of this idea? | question | shape | user | Resolved | No, local package only for now. Revisit if people ask. 2026-11-30 |
| O5 | BNM terms of use and rate limits for data.bnm.gov.my are not read. robots.txt allows all paths. | question | shape | user | Handed to read-dataset | Read the terms and test for rate limits at /spec. 2026-11-30 |
| O6 | Can a program read the Variables and Methodology tabs of a dataset page? | unproven | shape | user | Handed to explain-dataset | Settle at /spec explain-dataset. 2026-11-30 |
| O7 | Which project type fits an MCP server? | question | shape | user | Resolved | API / service: each slice is a tool, proven by an e2e test against the real server. 2026-11-30 |
| O8 | The goal changed. The old goal was "Anyone can ask an LLM about any data.bnm.gov.my dataset and get an answer that cites its source", with 4 points: Full catalogue, Cites the source, One-line install, and In the registry. | question | shape continue | user | Resolved | MVP1 is local only. Point 3 now installs from GitHub, and point 4 moves to a later idea for the release, MVP2. find-dataset no longer completes point 3, and registry-listing completes none. 2026-11-30 |
| O9 | What does the install test run: the GitHub repo at main, or the branch under test? A test of main cannot see a change before its merge. | question | shape continue | user | Handed to local-install | Settle at /spec local-install. 2026-11-30 |
| O10 | Keep the release files that are turned off, or remove them in MVP1? | question | shape continue | user | Resolved | Keep them, turned off. MVP2 uses them. 2026-11-30 |

## Glossary

- **MCP** — Model Context Protocol, the standard that lets an LLM client such as Claude call tools from a separate server.
- **MCP Registry** — the official public list of MCP servers, where clients find and install them.
- **Slug** — the short ID of a dataset in its URL, such as `fx_turnover_daily`.
- **OpenAPI (BNM)** — BNM's older REST API at api.bnm.gov.my, which serves a small set of series.
- **OPR** — Overnight Policy Rate, BNM's main policy interest rate.
- **Parquet** — a compact column file format for tables, offered next to CSV on each dataset page.
- **e2e** — end-to-end: a test that runs the real server and calls it like a user would.
- **CI** — continuous integration, which runs the tests on each push.
