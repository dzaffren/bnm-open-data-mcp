# BNMOpenDataMCP · architecture

**Status:** Active · **Updated:** 2026-11-30 by /ship read-dataset

## Context

```mermaid
flowchart LR
    C[LLM client, such as Claude Code] -- "stdio: tools/call" --> P[bnm-open-data-mcp]
    P -- "GET page and Parquet file" --> W[data.bnm.gov.my]
```

## Components

```mermaid
flowchart LR
    S[server.py] -- "slug, limit" --> B[bnm.py]
    B -- "GET /data-catalogue/slug and /dataset/slug.parquet" --> W[data.bnm.gov.my]
    B -- "rows, name, latest date, source" --> S
```

| Component | Folder | What it does |
| --------- | ------ | ------------ |
| `server.py` | `src/bnm_open_data_mcp/` | The MCP server. It declares the tools and turns a `BnmError` into an `is_error` result with one line of text. |
| `bnm.py` | `src/bnm_open_data_mcp/` | Gets a dataset page and its Parquet file at the same time, and reads the newest rows with the source line. |
