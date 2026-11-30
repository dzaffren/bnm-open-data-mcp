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
