# Decisions

Append-only. A changed decision is a new entry that supersedes the old one; only an
old entry's Status line ever changes.

## D1 · 2026-11-30 · Python and the official MCP SDK v2

Why: uv is already installed, a `uvx` install needs no Node, and Python reads Parquet well. The SDK is at 2.3.0, where `FastMCP` is now `MCPServer`.
Rejected: TypeScript (needs Node on the user's machine, weaker Parquet support), Go (no one-command install from a package index).
Source: specs/read-dataset.md
Status: active

## D2 · 2026-11-30 · Read Parquet files, not CSV

Why: the largest CSV is 225 MB and takes 23 s to download. Its Parquet file is 2.8 MB and takes 0.4 s, and its metadata gives the row count without a full decode.
Rejected: CSV (225 MB and 23 s for the largest dataset).
Source: specs/read-dataset.md
Status: active

## D3 · 2026-11-30 · Fetch fresh on each call, with no cache

Why: the worst call takes about 2 s, the data stays current, and there is nothing on disk to manage.
Rejected: in-memory cache (data can go stale, and no scenario needs it).
Source: specs/read-dataset.md
Status: active

## D4 · 2026-11-30 · The e2e test calls the live data.bnm.gov.my

Why: a test against the live site catches BNM changing its files or pages, which is the main way this server breaks.
Rejected: saved offline copies (never flaky, but blind to BNM changes).
Source: specs/read-dataset.md
Status: active

## D5 · 2026-11-30 · Publish to PyPI as bnm-open-data-mcp

Why: the name says that it reads the open data portal, matches the repo, and was free on PyPI on 2026-11-30. It does not say "official", as the BNM terms forbid implied endorsement.
Rejected: bnm-mcp (clashes with two GitHub projects), bnm-data-mcp (less clear about the source).
Source: specs/read-dataset.md
Status: active

## D6 · 2026-11-30 · Send rows as column names plus value lists

Why: lists are 36% smaller than objects for 100 rows of `fx_turnover_daily`, and 41% smaller on a wide dataset.
Rejected: one object per row (36% to 41% bigger).
Source: specs/read-dataset.md
Status: active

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

## D11 · 2026-11-30 · Publish the registry listing with GitHub OIDC on each tag

Why: each release is listed with no manual step, and no token is stored. The registry's guide calls OIDC the recommended method.
Rejected: by hand with `mcp-publisher` (a release can go unlisted), a stored GitHub token (it can leak, and needs a protected environment).
Source: specs/registry-listing.md
Status: active

## D12 · 2026-11-30 · Check the listing by running exactly what the entry names

Why: no client is confirmed to install straight from the registry. Reading the entry, then starting its package and version with `uvx`, is what a registry client would do.
Rejected: a test in a real client (no client is confirmed, and it can't run in CI).
Source: specs/registry-listing.md
Status: active

## D13 · 2026-11-30 · List the server as "BNM Open Data (unofficial)"

Why: the BNM terms forbid implying endorsement. The description also says "Not affiliated with Bank Negara Malaysia", in 99 characters.
Rejected: "BNM Open Data" with a short description (could read as an official BNM server).
Source: specs/registry-listing.md
Status: active

## D14 · 2026-11-30 · Check the registry listing each week

Why: the registry is in preview and may reset its data. A weekly check finds a lost listing within 7 days.
Rejected: no check (a lost listing goes unseen until the next release).
Source: specs/registry-listing.md
Status: active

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

## D27 · 2026-11-30 · Install from the GitHub zip of main

Why: nothing is on PyPI while publishing is parked. The zip installs with only uv, and `git+https://` failed with "Git executable not found" on a machine without git. Tracking main means the README needs no edit on each merge.
Rejected: `git+https://` (needs git), PyPI (publishing is parked), a pinned commit in the URL (a README edit on each merge).
Source: specs/local-install.md
Status: active

## D28 · 2026-11-30 · Test the install from a zip of HEAD, not the live GitHub URL

Why: GitHub's zip is a `git archive` of the commit. A `git archive` of HEAD tests the same install on the branch's own code, before the merge.
Rejected: the live GitHub URL (it tests main, not the branch, and fails when GitHub is down).
Source: specs/local-install.md
Status: active
