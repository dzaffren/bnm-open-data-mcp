# registry-listing

**Version:** v1 · **Status:** Built · **Type:** Feature · **Project type:** API

**Shape doc:** docs/specs/bnm-open-data/shape.md
**Depends on:** read-dataset

Each release of `bnm-open-data-mcp` is listed in the official MCP Registry as `io.github.dzaffren/bnm-open-data-mcp`, with no manual step. People find it while data.bnm.gov.my is still news, and clients that read the registry can install it.

## Brief

_Updated 2026-11-30 by /build registry-listing._

**Where we are**

- Built on `feat/registry-listing`, on top of find-dataset: 5 scenarios, 28 fast tests pass on Python 3.10 and 3.14.
- `server.json` passes its schema, and actionlint passes on all 5 workflows.
- The listing check can run for real only after the first tag. It was proved against the existing `io.github.pipeworx-io/bnm-my` entry, and against a local 0.1.0 wheel.
- Today `uv run pytest -m listing` fails with "io.github.dzaffren/bnm-open-data-mcp is not in the MCP Registry.", as expected before the first release.
- The 4 decisions are recorded in `DECISIONS.md` (D11 to D14).
- 3 choices were made without you (O6, O7, O8).

**Your call**

- The version check reads `version = "..."` with a regex, not `tomllib`, so it runs on Python 3.10 (O6). Undo: add `tomli` to the dev group and use it.
- A missing entry costs a second GET, to tell "no such name" from "no such version" (O7). Undo: use one message for both, in `tests/test_listing.py`.
- The version check also compares `packages[0].version`, and adds ", server.json package 0.1.0" to the message when only that differs (O8). Undo: drop the package check in `scripts/check_versions.py`.

**Next:** `/review registry-listing`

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

## Interface

This slice adds no MCP tool. Its interface is the contract with the MCP Registry: `server.json`, the README ownership line, and the messages that the checks give.

```mermaid
flowchart LR
    SJ["server.json"] -- "name, version, pypi package" --> MP["mcp-publisher publish"]
    MP -- "POST, OIDC token" --> R[MCP Registry]
    R -- "GET README on PyPI, finds mcp-name line" --> PY[PyPI]
    CK["listing check"] -- "GET /v0.1/servers/{name}/versions/0.2.0" --> R
    R -- "pypi bnm-open-data-mcp 0.2.0" --> CK
    CK -- "uvx bnm-open-data-mcp==0.2.0" --> PY
```

The publisher sends `server.json` to the registry, the registry checks the PyPI README, and the listing check reads the entry back and runs what it names.

On 30 November 2026, Nadia looks for a BNM server in the registry.

1. dzaffren pushes the tag `v0.2.0`, and the workflow sends `server.json` for version 0.2.0.
2. The registry finds `mcp-name: io.github.dzaffren/bnm-open-data-mcp` in the PyPI README, and accepts it.
3. Nadia searches for "bnm" and sees "BNM Open Data (unofficial)".
4. Her client reads `pypi`, `bnm-open-data-mcp` and `0.2.0` from the entry, and runs it with `uvx`.

**Like:** a shop puts your product in its catalogue only after it sees your name on the box.

**Where it stops:** a catalogue entry can be corrected. A registry version can't change after it is published, so each fix needs a new version.

### `server.json`

At the repo root. The version shown is the one in the scenarios.

```json
{
  "$schema": "https://static.modelcontextprotocol.io/schemas/2025-12-11/server.schema.json",
  "name": "io.github.dzaffren/bnm-open-data-mcp",
  "title": "BNM Open Data (unofficial)",
  "description": "Search and read the 215 open datasets on data.bnm.gov.my. Not affiliated with Bank Negara Malaysia.",
  "repository": {
    "url": "https://github.com/dzaffren/bnm-open-data-mcp",
    "source": "github"
  },
  "version": "0.2.0",
  "packages": [
    {
      "registryType": "pypi",
      "identifier": "bnm-open-data-mcp",
      "version": "0.2.0",
      "runtimeHint": "uvx",
      "transport": { "type": "stdio" }
    }
  ]
}
```

- `version` and `packages[0].version` always equal the `version` in `pyproject.toml`, and the tag without its `v`.
- `runtimeHint` is optional. The schema lists `uvx` as an example, and it tells a client how to run the package.
- No `websiteUrl` and no icon: the project has no site, and the BNM terms forbid BNM's emblem.

### README ownership line

One line in `README.md`, outside the zuko block, on its own line:

```markdown
<!-- mcp-name: io.github.dzaffren/bnm-open-data-mcp -->
```

PyPI shows the README as the package description, and keeps the HTML comment. The registry reads it there.

### Messages

| When | Where | Text |
| --- | --- | --- |
| The tag, `pyproject.toml` and `server.json` don't agree | release workflow log, before any publish | `Version mismatch: tag 0.2.0, pyproject.toml 0.2.0, server.json 0.1.0` |
| The README line doesn't match `server.json` | test failure on push | `README mcp-name is io.github.dzaffren/bnm-mcp, but server.json name is io.github.dzaffren/bnm-open-data-mcp.` |
| The registry has no entry for the name | listing check, after a release or weekly | `io.github.dzaffren/bnm-open-data-mcp is not in the MCP Registry.` |
| The registry has the name, but not this version | listing check, after a release | `The MCP Registry lists io.github.dzaffren/bnm-open-data-mcp, but not version 0.2.0.` |

## Technical plan

### Approach

The tag workflow from read-dataset gets a version check first, then the PyPI job, then a call to a new `registry-publish.yml`, then a call to a new `listing-check.yml`. The registry workflow waits until PyPI shows the new version, installs a pinned and signature-checked `mcp-publisher`, logs in with GitHub OIDC and publishes `server.json`. The listing check is one pytest test, which the weekly schedule also runs.

Nothing in the repo is built yet. This plan changes `publish.yml`, `pyproject.toml` and `README.md`, which the read-dataset plan creates, so `/build read-dataset` must run first. It does not need find-dataset.

Relies on: Python and the MCP SDK v2 (D1); a live e2e test (D4); PyPI as `bnm-open-data-mcp` (D5); OIDC publish on each tag (D11); the listing check runs what the entry names (D12); the "unofficial" listing text (D13); a weekly listing check (D14).

```mermaid
flowchart TB
    subgraph gh["GitHub Actions, tag v0.2.0"]
        CV["publish.yml: check_versions.py"] -- "versions agree" --> PJ["publish.yml: PyPI job"]
        PJ -- "calls" --> RP["registry-publish.yml"]
        RP -- "calls, version 0.2.0" --> LC["listing-check.yml"]
        SCH["weekly schedule"] -- "triggers" --> LC
    end
    PJ -- "trusted publishing, wheel 0.2.0" --> PY[PyPI]
    RP -- "waits for 0.2.0" --> PY
    RP -- "mcp-publisher publish, OIDC" --> R[MCP Registry]
    LC -- "GET entry, then uvx ==0.2.0" --> R
```

```mermaid
sequenceDiagram
    participant G as publish.yml
    participant P as PyPI
    participant RP as registry-publish.yml
    participant R as MCP Registry
    participant L as listing-check.yml
    G->>G: check_versions.py v0.2.0
    G->>P: upload wheel 0.2.0
    G->>RP: call
    RP->>P: GET /pypi/bnm-open-data-mcp/0.2.0/json until 200
    RP->>R: login github-oidc, publish server.json
    R->>P: read README, find mcp-name line
    R-->>RP: published 0.2.0
    G->>L: call with version 0.2.0
    L->>R: GET /v0.1/servers/{name}/versions/0.2.0
    R-->>L: pypi bnm-open-data-mcp 0.2.0
    L->>L: uvx bnm-open-data-mcp==0.2.0, call read_dataset
```

One tag runs four steps in order. Any failed step stops the steps after it.

1. dzaffren pushes `v0.2.0`. `check_versions.py` compares the tag, `pyproject.toml` and `server.json`.
2. The PyPI job uploads the 0.2.0 wheel, as in read-dataset.
3. `registry-publish.yml` waits for PyPI to show 0.2.0, then publishes `server.json` with an OIDC login.
4. The registry reads the README on PyPI and finds the `mcp-name` line.
5. `listing-check.yml` gets the 0.2.0 entry, starts the package that it names with `uvx`, and calls `read_dataset`.

**Like:** posting a parcel, waiting for the tracking number, then checking the shop's catalogue shows the right item.

**Where it stops:** a parcel can be sent again. A registry version can't change, so a bad listing needs a new version.

### Changes

| File | What changes | Why |
| --- | --- | --- |
| `server.json` | New, as the Interface shows. | Scenario 1. |
| `README.md` | Add `<!-- mcp-name: io.github.dzaffren/bnm-open-data-mcp -->` on its own line, outside the zuko block. | Scenarios 1 and 4. |
| `scripts/check_versions.py` | New. `check(tag, pyproject, server_json)` returns the mismatch message, or nothing. Run as a script, it prints the message and exits 1. It reads the `version` line with a regex, so it runs on Python 3.10 (O6), and uses `json`, from the standard library. | Scenario 3. |
| `tests/test_release_meta.py` | New, fast, runs on each push. The README `mcp-name` line equals `server.json` `name`. `server.json` versions equal `pyproject.toml`. `check()` gives the exact message for a mismatch. | Scenarios 3 and 4. |
| `tests/test_listing.py` | New, marked `listing`. Gets `/v0.1/servers/io.github.dzaffren%2Fbnm-open-data-mcp/versions/{v}`, with `v` from `LISTING_VERSION` or `latest`. Checks the title and the PyPI package. Starts `uvx --refresh bnm-open-data-mcp=={v}` over stdio, and calls `read_dataset` for `fx_turnover_daily`. Fails with the two registry messages from the Interface. | Scenarios 1, 2 and 5. |
| `pyproject.toml` | Register the `listing` marker, and leave it out of the default run in `addopts`, next to any marker already there. | Pushes must not depend on the registry. |
| `.github/workflows/publish.yml` | Add a first step that runs `scripts/check_versions.py "$GITHUB_REF_NAME"`. After the PyPI job, call `registry-publish.yml`, then `listing-check.yml` with the version. Grant `id-token: write` to the registry call. | Scenarios 1 to 3. |
| `.github/workflows/registry-publish.yml` | New. Runs on `workflow_call` and a manual button. Waits up to 10 minutes for PyPI to show the version. Installs `mcp-publisher` v1.8.21, the newest on 2026-11-30, after `cosign verify-blob` as the registry's guide shows. Then runs `login github-oidc` and `publish`. | Scenario 1, and the manual re-publish (O4). |
| `.github/workflows/listing-check.yml` | New. Runs on `workflow_call` with a version, on a weekly schedule (Monday 03:00 UTC) and on a manual button. Runs `uv run pytest -m listing`. | Scenarios 2 and 5. |

Reusing: the PyPI job and trusted publishing in `publish.yml`; the stdio client set-up in `tests/test_e2e.py`; `uv` and the Python set-up in `ci.yml`. The registry's own GitHub Actions example gives the `mcp-publisher` install and login steps.

### Earn-it

| Added | Triggered by |
| --- | --- |
| `scripts/check_versions.py` | Scenario 3. A registry version can't change, so a mismatch must stop before any publish. |
| The PyPI wait step | Risk: the registry reads the PyPI README straight away, and PyPI can take a short time to show a new version. |
| `cosign verify-blob` on `mcp-publisher` | Risk: the workflow runs a downloaded binary with an OIDC token. The registry's guide asks for this check. |
| `registry-publish.yml` as its own workflow | A registry reset (O4). After a reset, the user re-publishes with no new PyPI upload. |
| `listing-check.yml` with a weekly schedule | Scenario 5, and a registry reset (O4). |
| The `listing` marker | Pushes must not fail when the registry is down. |

No retry loop on the publish, no PAT and no DNS namespace.

### Non-functionals

|                      |                                                                               |
| -------------------- | ----------------------------------------------------------------------------- |
| **Load**             | One publish for each release. One registry GET and one `uvx` start each week. |
| **Breaks first**     | Nothing scales here. The first thing to break is the registry's own API, which is in preview. The weekly check shows it. |
| **Security surface** | The OIDC token proves the repo to the registry, and lasts only for the job. `id-token: write` is given only to the registry job. `mcp-publisher` is pinned and its signature is checked. No stored secrets. |
| **Proof it works**   | `listing-check.yml` passes after each release and each week. `GET /v0.1/servers/io.github.dzaffren%2Fbnm-open-data-mcp/versions/latest` returns 200. |
| **Rollout**          | No flag: the first tag after this merges lists the server. Rollback: a registry version can't be deleted by the publisher, so publish a fixed version. PyPI yanks follow read-dataset. |

### Test plan

| Scenario | Test | Command | Point |
| -------- | ---- | ------- | ----- |
| A release is listed in the registry | `tests/test_listing.py::test_listed` | `LISTING_VERSION=0.2.0 uv run pytest -m listing -k listed` | 4 |
| The listed package installs and answers | `tests/test_listing.py::test_installs_and_answers` | `LISTING_VERSION=0.2.0 uv run pytest -m listing -k installs` | 4 |
| A version mismatch stops the release | `tests/test_release_meta.py::test_version_mismatch_message`, and the first step of `publish.yml` | `uv run pytest tests/test_release_meta.py -k mismatch` | — |
| A wrong ownership line fails on push | `tests/test_release_meta.py::test_mcp_name_matches` | `uv run pytest tests/test_release_meta.py -k mcp_name` | 4 |
| A weekly check finds the listing gone | `tests/test_listing.py::test_listed`, run by the weekly schedule | `uv run pytest -m listing -k listed` | 4 |

**E2E:** `tests/test_listing.py::test_installs_and_answers`. After a release, it reads the registry entry, starts exactly the package and version it names, and gets rows back. It can run only after the first tag, so `/build` proves it against `io.github.pipeworx-io/bnm-my` for the registry lookup, and against a local wheel for the start.

### Chunks

One part of the build (chunk) holds all 9 file changes. They form one release path.

### Risks

| Risk | Mitigation |
| --- | --- |
| The registry rejects the first publish, because the README on PyPI has no `mcp-name` line. | The line goes in before the first tag, and `test_mcp_name_matches` checks it on each push. |
| The listing check can't run before the first real release. | `/build` tests the lookup on an existing entry, `io.github.pipeworx-io/bnm-my`, and the start on a local wheel. The first tag then runs it for real. |
| `mcp-publisher` changes its commands in a later release. | It is pinned to v1.8.21. A version bump is a deliberate change. |
| The registry is in preview, and its API or data can change. | Accepted (O4). The weekly check fails, and the manual button re-publishes. |
| The 4 drafted decisions here come after the 4 in find-dataset (D11 to D14, after D7 to D10). | If find-dataset is not built first, `/build` numbers each entry one more than the highest in the file. |

### Decisions to record

Recorded as D11, D12, D13, D14.

## Open items

| ID | What | Type | Raised at | Owner | Status | Answer |
| -- | ---- | ---- | --------- | ----- | ------ | ------ |
| O1 | Registry name and repo | question | spec p1 | user | Resolved | Registry name `io.github.dzaffren/bnm-open-data-mcp`, repo github.com/dzaffren/bnm-open-data-mcp. 2026-11-30 |
| O2 | Publish the listing automatically or by hand? | question | spec p1 | user | Resolved | Automatically on each `v*` tag, after the PyPI publish, with GitHub OIDC login. No token is stored. 2026-11-30 |
| O3 | Title and description, 100 characters each at most | question | spec p1 | user | Resolved | Title "BNM Open Data (unofficial)". Description "Search and read the 215 open datasets on data.bnm.gov.my. Not affiliated with Bank Negara Malaysia." (99 characters). 2026-11-30 |
| O4 | The registry docs say it is in preview, and "breaking changes or data resets may occur". A reset would drop the listing. | flag | spec p1 | user | Accepted risk | A weekly check looks for the listing and fails when it is gone. The user then re-runs the publish from the manual button. 2026-11-30 |
| O5 | No client is confirmed to install straight from the registry. How do we check "installs from there"? | question | spec p1 | user | Resolved | After each release, a check reads the registry entry, starts the package and version it names with `uvx`, and calls `read_dataset`. 2026-11-30 |
| O6 | The plan said `check_versions.py` uses `tomllib`. CI runs Python 3.10, which has no `tomllib`. | flag | build | user | Decided alone | Chose: read the `version = "..."` line of `pyproject.toml` with a regex, with no new dependency. Other: `tomli` in the dev group. Undo: add `tomli`, and parse with it in `scripts/check_versions.py`. 2026-11-30 |
| O7 | The registry answers 404 with the same body for an unknown name and for an unknown version, so one GET can't pick between the two messages in the Interface. | flag | build | user | Decided alone | Chose: on a 404, a second GET to `/v0.1/servers/{name}/versions` picks the message. Other: one message for both. Undo: drop the second GET in `tests/test_listing.py`. 2026-11-30 |
| O8 | Scenario 3 compares the tag, `pyproject.toml` and the top-level `server.json` version. `packages[0].version` can differ on its own. | flag | build | user | Decided alone | Chose: check it too, and add ", server.json package 0.1.0" to the mismatch message when it differs. Other: check the top-level version only. Undo: drop the package check in `scripts/check_versions.py`. 2026-11-30 |

_Never delete this section or its rows. See references/ledger.md._

## Glossary

- **MCP Registry** — the official public list of MCP servers at registry.modelcontextprotocol.io, where clients find and install them.
- **`server.json`** — the file that describes a server to the registry: its name, version and package.
- **mcp-name line** — a hidden `<!-- mcp-name: ... -->` comment in the README. The registry reads it on PyPI to prove that the package belongs to the server name.
- **OIDC** — OpenID Connect. Here, GitHub Actions proves to the registry which repo it runs in, so no token is stored.
- **`mcp-publisher`** — the registry's command-line tool that sends `server.json` to the registry.
- **stdio** — the client starts the server as a child process and talks to it through standard input and output.
- **CI** — continuous integration, which runs the tests on each push.
- **Sigstore / cosign** — a way to sign a download, and the tool that checks the signature before you run it.
- **Reusable workflow** — a GitHub Actions workflow that another workflow calls with `workflow_call`.
- **e2e** — end-to-end: one test that walks the whole slice as a user would.
