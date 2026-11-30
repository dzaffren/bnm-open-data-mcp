# registry-listing

**Version:** v1 · **Status:** Draft · **Type:** Feature · **Project type:** API

**Shape doc:** docs/specs/bnm-open-data/shape.md
**Depends on:** read-dataset

Each release of `bnm-open-data-mcp` is listed in the official MCP Registry as `io.github.dzaffren/bnm-open-data-mcp`, with no manual step. People find it while data.bnm.gov.my is still news, and clients that read the registry can install it.

## Brief

_Updated 2026-11-30 by /spec registry-listing pause 1._

**Where we are**

- Pause 1 is written: scope and acceptance.
- The registry name, the repo, the publish method and the listing text are chosen (O1, O2, O3).
- 4 scenarios. The slice test passes.
- 5 open items: 3 resolved, 2 open (O4, O5).

**Your call**

- How we check "installs from there" (O5). `fits Done when 4`
- The registry is in preview and may reset its data (O4). `fits Done when 4`
- Approve pause 1. `detail only`

**Next:** Answer the 2 questions, then approve pause 1.

## Goal

**Locked:** 2026-11-30, by the user after the read-back. Copied from the shape.

Anyone can ask an LLM about any data.bnm.gov.my dataset and get an answer that cites its source.

Done when:

1. **Full catalogue.** Every dataset in the data.bnm.gov.my catalogue can be read through the MCP.
2. **Cites the source.** Each tool result carries the dataset name, its data.bnm.gov.my URL and its latest data date.
3. **One-line install.** A new user adds it to Claude Code with one command and no API key, and the first question works.
4. **In the registry.** It is listed in the official MCP Registry and installs from there. _This slice completes it._

## Problem

A person who looks for a BNM server in the MCP Registry today finds `io.github.pipeworx-io/bnm-my`, which wraps only the OpenAPI. They can't find a server for the 215 datasets on data.bnm.gov.my, so they don't learn that it exists.

## Slice test

| Check                         | Result                                                                                              |
| ----------------------------- | --------------------------------------------------------------------------------------------------- |
| Cuts every layer it needs     | yes: `server.json`, the README ownership line, the release workflow and the registry                |
| One e2e test walks it         | yes: after a release, read the registry entry, then start the exact package and version it lists    |
| Worth shipping alone          | yes: a person who searches the registry for "bnm" finds this server                                 |
| Fits (≤5 scenarios, ≤2 areas) | yes: 5 scenarios, 2 areas (the release workflows, and the package metadata)                         |

**Path:** full. It adds a registry contract and a release step.

## User story

As a person who browses the MCP Registry for Malaysian data, I want to find this server there so that I can install it without hunting for the repo.

## Flow

```mermaid
flowchart LR
    D((dzaffren)) -- "pushes tag v0.2.0" --> GA[GitHub Actions]
    GA -- "uploads 0.2.0" --> PY[PyPI]
    GA -- "server.json 0.2.0, OIDC" --> R[MCP Registry]
    R -- "reads mcp-name line" --> PY
    U((Nadia)) -- "searches bnm" --> R
    R -- "pypi bnm-open-data-mcp 0.2.0" --> U
```

A tag publishes the package to PyPI, then the listing to the registry, which checks the PyPI README before it accepts it.

## Acceptance criteria

```gherkin
Scenario: A release is listed in the registry
  Given pyproject.toml and server.json both say version 0.2.0
  When dzaffren pushes the tag v0.2.0 and the PyPI publish passes
  Then the registry lists io.github.dzaffren/bnm-open-data-mcp version 0.2.0
  And the entry has the title "BNM Open Data (unofficial)"
  And it names the PyPI package bnm-open-data-mcp version 0.2.0, with stdio transport

Scenario: The listed package installs and answers
  Given the registry lists io.github.dzaffren/bnm-open-data-mcp version 0.2.0
  When a check reads the package name and version from that entry
  And starts "uvx bnm-open-data-mcp==0.2.0" over stdio
  Then read_dataset for fx_turnover_daily returns rows with "Source: Bank Negara Malaysia"

Scenario: A version mismatch stops the release
  Given pyproject.toml says 0.2.0 and server.json says 0.1.0
  When dzaffren pushes the tag v0.2.0
  Then the workflow fails before it publishes anything
  And the log says "Version mismatch: tag 0.2.0, pyproject.toml 0.2.0, server.json 0.1.0"
  And nothing new appears on PyPI or in the registry

Scenario: A wrong ownership line fails on push
  Given server.json names io.github.dzaffren/bnm-open-data-mcp
  And the README's mcp-name line says io.github.dzaffren/bnm-mcp
  When CI runs on a push
  Then a test fails and names both values

Scenario: A weekly check finds the listing gone
  Given the registry has no entry for io.github.dzaffren/bnm-open-data-mcp, for example after a reset
  When the weekly listing check runs
  Then it fails with "io.github.dzaffren/bnm-open-data-mcp is not in the MCP Registry."
```

## Scope

**In:** `server.json` with the name, title, description, repository and PyPI package; the hidden `mcp-name` line in the README; a version check of the tag, `pyproject.toml` and `server.json`; the registry publish in the tag workflow, after PyPI; a check after each release, and each week, that the listing is there and that it installs and answers; a fast test on each push that the README line matches `server.json`.

**Out:**

- A hosted remote URL in the listing: not doing (shape O4).
- Listings in other directories, such as mcp.so or LobeHub: not doing. They copy from the registry or from GitHub.
- An icon: not doing. The BNM terms forbid BNM's emblem, and the project has no logo.

## Open items

| ID | What | Type | Raised at | Owner | Status | Answer |
| -- | ---- | ---- | --------- | ----- | ------ | ------ |
| O1 | Registry name and repo | question | spec p1 | user | Resolved | Registry name `io.github.dzaffren/bnm-open-data-mcp`, repo github.com/dzaffren/bnm-open-data-mcp. 2026-11-30 |
| O2 | Publish the listing automatically or by hand? | question | spec p1 | user | Resolved | Automatically on each `v*` tag, after the PyPI publish, with GitHub OIDC login. No token is stored. 2026-11-30 |
| O3 | Title and description, 100 characters each at most | question | spec p1 | user | Resolved | Title "BNM Open Data (unofficial)". Description "Search and read the 215 open datasets on data.bnm.gov.my. Not affiliated with Bank Negara Malaysia." (99 characters). 2026-11-30 |
| O4 | The registry docs say it is in preview, and "breaking changes or data resets may occur". A reset would drop the listing. | flag | spec p1 | user | Accepted risk | A weekly check looks for the listing and fails when it is gone. The user then re-runs the publish from the manual button. 2026-11-30 |
| O5 | No client is confirmed to install straight from the registry. How do we check "installs from there"? | question | spec p1 | user | Resolved | After each release, a check reads the registry entry, starts the package and version it names with `uvx`, and calls `read_dataset`. 2026-11-30 |

_Never delete this section or its rows. See references/ledger.md._

## Glossary

- **MCP Registry** — the official public list of MCP servers at registry.modelcontextprotocol.io, where clients find and install them.
- **`server.json`** — the file that describes a server to the registry: its name, version and package.
- **mcp-name line** — a hidden `<!-- mcp-name: ... -->` comment in the README. The registry reads it on PyPI to prove that the package belongs to the server name.
- **OIDC** — OpenID Connect. Here, GitHub Actions proves to the registry which repo it runs in, so no token is stored.
- **`mcp-publisher`** — the registry's command-line tool that sends `server.json` to the registry.
- **stdio** — the client starts the server as a child process and talks to it through standard input and output.
- **CI** — continuous integration, which runs the tests on each push.
- **e2e** — end-to-end: one test that walks the whole slice as a user would.
