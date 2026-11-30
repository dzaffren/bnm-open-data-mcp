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
