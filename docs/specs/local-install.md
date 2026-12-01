# local-install

**Version:** v1 · **Status:** Built · **Type:** Enhancement · **Project type:** API

**Shape doc:** docs/specs/bnm-open-data/shape.md
**Depends on:** read-dataset

The README gives one command that installs the server from the GitHub zip of main, with only uv on the machine. Today the README install line uses PyPI, where nothing is published, so a new user can't install the server.

## Brief

_Updated 2026-12-01 by /review local-install._

**Where we are**

- Reviewed: 1 raw finding, 1 survived, 1 fixed in `6729f8d`.
- The README now tells users who ran `uv tool install` to run `uv tool install --reinstall` for a newer main.
- 72 tests pass. 2 kijang_emas tests fail on main too: BNM published a December row (O7).

**Your call**

- The README adds a reinstall line (O6). Undo: `git revert 6729f8d`, then remove the `uv tool install` line.
- The 2 stale kijang_emas tests stay red on this branch (O7). Undo: fix them on a `fix/` branch through `/debug`, or ask for the fix here.

**Next:** `/ship local-install`

## Goal

**Locked:** 2026-11-30, by the user after the read-back. Copied from the shape.

Anyone can run the MCP on their own machine and ask an LLM about any data.bnm.gov.my dataset, with an answer that cites its source.

Done when:

1. **Full catalogue.** Every dataset in the data.bnm.gov.my catalogue can be read through the MCP.
2. **Cites the source.** Each tool result carries the dataset name, its data.bnm.gov.my URL and its latest data date.
3. **One-line install from GitHub.** A new user adds it to Claude Code with one command from the GitHub repo and no API key, and the first question works. _This slice completes it._

## Problem

`README.md:41` tells a new user to run `claude mcp add bnm-open-data -- uvx bnm-open-data-mcp`. That command reads PyPI, and nothing is on PyPI, because publishing is parked. So no new user can install the server today, although all 3 tools work on main.

## Slice test

| Check                         | Result                                                                                      |
| ----------------------------- | ------------------------------------------------------------------------------------------- |
| Cuts every layer it needs     | yes: the README command, the install from a zip, and the first tool call                    |
| One e2e test walks it         | yes: install a zip of HEAD with `uvx --from`, list the 3 tools, and read one dataset        |
| Worth shipping alone          | yes: a new user can install the server, which no one can do from the README today           |
| Fits (≤5 scenarios, ≤2 areas) | yes: 2 scenarios, 1 area (the install)                                                      |

**Path:** light. It changes the install text and adds one test, in 3 files, with no new interface, data or dependency.

## User story

As a person who wants Claude to read BNM data, I want to install the server with one command so that my first question works without PyPI or git.

## Flow

```mermaid
flowchart LR
    N((Nadia)) -- "pastes claude mcp add ... main.zip" --> CC[Claude Code]
    CC -- "uvx --from main.zip" --> G[github.com zip of main]
    G -- "source zip" --> CC
    CC -- "starts bnm-open-data-mcp" --> M[local server]
    M -- "reserves rows + source" --> CC
```

Nadia pastes one command, uv gets the zip of main from GitHub and builds the server, and her first question gets rows with the source line.

## Acceptance criteria

```gherkin
Scenario: Install from GitHub with one command
  Given a machine with uv and Claude Code, and no git
  When Nadia runs "claude mcp add bnm-open-data -- uvx --from https://github.com/dzaffren/bnm-open-data-mcp/archive/refs/heads/main.zip bnm-open-data-mcp"
  And she asks how Malaysia's international reserves moved
  Then the server lists the tools find_dataset, read_dataset and explain_dataset
  And read_dataset on external_reserves_monthly returns rows with "Source: Bank Negara Malaysia"

Scenario: The README gives only the GitHub command
  Given the Install section of README.md
  Then it shows the command with the GitHub zip of main
  And the ahead-of-time install uses the same zip URL
  And it says to run the uvx command once with --refresh to get a newer main
  And it says to run "uv tool install --reinstall" with the same zip URL after an ahead-of-time install
  And no line says "uvx bnm-open-data-mcp" or "uv tool install bnm-open-data-mcp"
```

## Scope

**In:** the README Install section; the users' run command in `OVERVIEW.md`; one e2e test that installs a zip of HEAD; one test that the README gives only the GitHub command.

**Out:**

- A release to PyPI and the MCP Registry: the later idea `bnm-open-data-release` (MVP2).
- The `git+https://` form: not doing. It needs git (D27).
- A pinned commit or tag in the URL: not doing. Users track main (D27).
- Removing the release files: not doing. MVP2 uses them (shape O10).

## Technical plan

### Approach

GitHub serves each branch as a zip, and the zip is a `git archive` of the commit. `uvx --from <zip>` builds the package from it with `uv_build` (`pyproject.toml:27`), with no git. The README gets that command. The e2e test zips HEAD with `git archive`, the same way, and installs that zip, so it tests this branch's code before the merge.

Relies on: Python and the official MCP SDK v2 (D1); a live e2e test (D4); PyPI stays the later release target (D5); install from the GitHub zip of main (D27); test the install from a zip of HEAD (D28).

```mermaid
flowchart TB
    subgraph test["tests/test_e2e.py"]
        T["test_zip_install"] -- "git archive --format=zip HEAD" --> Z[(main.zip in tmp)]
        T -- "StdioServerParameters: uvx --from main.zip" --> U[uvx]
        R["test_readme_install_command"] -- "reads" --> MD[README.md Install section]
    end
    U -- "builds with uv_build" --> S[bnm-open-data-mcp over stdio]
    S -- "GET page and Parquet" --> W[data.bnm.gov.my]
```

```mermaid
sequenceDiagram
    participant T as test_zip_install
    participant G as git
    participant U as uvx
    participant S as bnm-open-data-mcp
    participant W as data.bnm.gov.my
    T->>G: git archive --format=zip --prefix=bnm-open-data-mcp-main/ HEAD
    G-->>T: main.zip
    T->>U: uvx --from main.zip bnm-open-data-mcp
    U->>S: build and start over stdio
    T->>S: list_tools
    S-->>T: find_dataset, read_dataset, explain_dataset
    T->>S: read_dataset(external_reserves_monthly)
    S->>W: GET page and Parquet file
    S-->>T: rows + "Source: Bank Negara Malaysia"
```

The test makes the same zip that GitHub serves, installs it the way the README does, and asks one question.

1. `test_zip_install` runs `git archive` on HEAD into a zip in a temp folder, with the top folder `bnm-open-data-mcp-main/`, as GitHub names it.
2. It starts the server with `uvx --from` that zip, through the MCP `Client`.
3. uv builds the package with `uv_build`, with no git.
4. The test lists the 3 tools, then reads `external_reserves_monthly` and checks the source line.

**Like:** testing a recipe card by cooking from a photocopy of it, not from the chef's memory.

**Where it stops:** the photocopy is of today's kitchen. The real GitHub URL is checked by hand once, after the merge.

### Changes

| File | What changes | Why |
| --- | --- | --- |
| `README.md:38-45` | The Install command becomes `claude mcp add bnm-open-data -- uvx --from https://github.com/dzaffren/bnm-open-data-mcp/archive/refs/heads/main.zip bnm-open-data-mcp`. The ahead-of-time line becomes `uv tool install` with the same URL. Plus one update line: to get a newer main, run the `uvx` command once with `--refresh` (O5). After an ahead-of-time install, `uv tool install --reinstall` with the same URL instead (O6). | Scenarios 1 and 2. |
| `OVERVIEW.md:13` | The users' run command uses the same `uvx --from` URL. `render-readme-block.sh --write` copies it into the README block. | Scenario 2. |
| `tests/test_e2e.py` | New fixture `github_zip`: `git archive` HEAD to a zip. New `test_zip_install`: start the server with `uvx --from` the zip, list the 3 tools, read `external_reserves_monthly`. New `test_readme_install_command`: the Install section has the zip URL in both commands and the `--refresh` line, and no PyPI-only command. | Scenarios 1 and 2. |

Reusing: the MCP `Client` and `StdioServerParameters` set-up in `tests/test_e2e.py:1-20`, and the `wheel` fixture's pattern of `tmp_path_factory` and `subprocess.run`.

### Earn-it

| Added | Triggered by |
| --- | --- |
| The `github_zip` fixture | Scenario 1. A wheel test does not prove that a source zip builds. |
| `test_readme_install_command` | Scenario 2. The PyPI line went stale with no test to catch it. |

No new dependency and no new file. `git` is on the CI runner already, through `actions/checkout`.

### Non-functionals

|                      |                                                                               |
| -------------------- | ----------------------------------------------------------------------------- |
| **Load**             | One zip download, about 60 KB, and about 50 MB of dependencies on the first start for each user. Nothing runs on GitHub's side for us. |
| **Breaks first**     | GitHub stops serving branch zips or changes the URL. The README command fails for new users. The test does not see it, because it builds its own zip. |
| **Security surface** | Users run code from the main branch of a public repo. Anyone with write access to main changes what users run on their next install. No secrets, and the server stores nothing. |
| **Proof it works**   | After the merge, the README command, run by hand, starts the server, and a call prints `read_dataset slug=external_reserves_monthly rows=... total=...` to stderr. |
| **Rollout**          | No flag: a README change. Rollback: revert the commit. Users who installed keep their cached copy. |

### Test plan

| Scenario | Test | Command | Point |
| -------- | ---- | ------- | ----- |
| Install from GitHub with one command | `tests/test_e2e.py::test_zip_install` | `uv run pytest tests/test_e2e.py -k zip_install` | 3 |
| The README gives only the GitHub command | `tests/test_e2e.py::test_readme_install_command` | `uv run pytest tests/test_e2e.py -k readme_install` | — |

**E2E:** `tests/test_e2e.py::test_zip_install`. It zips HEAD with `git archive`, installs it with `uvx --from`, lists the 3 tools and reads `external_reserves_monthly`. The "no git" part of scenario 1 was checked by hand on 2026-11-30: with git off the PATH, `uvx --from` the GitHub zip installed, and `git+https://` failed with "Git executable not found".

### Chunks

One part of the build (chunk) holds all 3 file changes.

### Risks

| Risk | Mitigation |
| --- | --- |
| The test passes on the branch, but the real GitHub URL fails after the merge. | Run the README command by hand once after the merge, as Proof it works says. |
| A bad merge to main reaches users on their next install. | CI runs the full suite on each push to main. Rollback is a revert. |

### Decisions to record

Recorded as D27, D28.

## Review

2026-12-01 · 1 raw finding, 1 survived, 1 fixed.

- correctness · `README.md:47` · tell users who ran `uv tool install` to run `uv tool install --reinstall` for a newer main · `6729f8d`

## Open items

| ID | What | Type | Raised at | Owner | Status | Answer |
| -- | ---- | ---- | --------- | ----- | ------ | ------ |
| O1 | What does the install test run: the GitHub repo at main, or the branch under test? A test of main cannot see a change before its merge. (from shape O9) | question | shape | user | Resolved | A zip of HEAD, made with `git archive`, installed with `uvx --from`. The real GitHub URL is run by hand once, after the merge. 2026-11-30 |
| O2 | Which install command: the GitHub zip, or `git+https://`? `git+https://` failed with "Git executable not found" when git was off the PATH. | question | spec p1 | user | Resolved | The GitHub zip of main. 2026-11-30 |
| O3 | Does the command track main, or pin one commit? | question | spec p1 | user | Resolved | Track main. 2026-11-30 |
| O4 | Does `uvx --from` take a local zip made with `git archive`? | unproven | spec p3 | user | Resolved | Yes. Checked on 2026-11-30: a zip of HEAD installed 30 packages and started. 2026-11-30 |
| O5 | Does `uvx` get a newer main without `--refresh`? GitHub's zip gives an ETag and no Cache-Control, and the version stays 0.1.0. Not tested. | unproven | spec p3 | user | Accepted risk | Not tested. The README tells users to run the `uvx` command once with `--refresh` to get a newer main. That is correct whatever uv's cache does. 2026-11-30 |
| O6 | Scenario 2 said only "And it says to run the uvx command once with --refresh to get a newer main". After `uv tool install`, `uvx --refresh` keeps the installed copy (checked on uv 0.12.0). | flag | review | user | Decided alone | Chose: the README adds `uv tool install --reinstall <zip URL>` for users who installed ahead of time, and scenario 2 checks it. Other: drop the ahead-of-time install line from the README. Undo: `git revert 6729f8d`, then remove the `uv tool install` line. 2026-12-01 |
| O7 | `tests/test_bnm.py::test_series_over_period` and `tests/test_e2e.py::test_stdio_filtered_read` fail: they read kijang_emas_daily from 2026-11 with no end date, and BNM published a 2026-12-01 row, so 21 rows match, not 20. Neither file's test changed on this branch; main fails the same way. | flag | review | user | Decided alone | Chose: leave both red on this branch. Other: give both tests an end date of 2026-11 here. Undo: fix them on a `fix/` branch through `/debug`, or ask for the fix on this branch. 2026-12-01 |

_Never delete this section or its rows. See references/ledger.md._

## Glossary

- **uvx** — runs a Python tool in a throwaway environment that uv builds for it.
- **GitHub zip** — the download that GitHub makes of a branch, at `/archive/refs/heads/<branch>.zip`.
- **git archive** — the git command that packs one commit's files into a zip or tar file. GitHub makes its zips the same way.
- **ETag** — a tag that a web server sends with a file, so that a client can ask "has it changed?" and skip the download when it has not.
- **e2e** — end-to-end: one test that walks the whole slice as a user would.
