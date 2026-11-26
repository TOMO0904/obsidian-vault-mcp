# obsidian-vault-mcp

[![CI](https://github.com/TOMO0904/obsidian-vault-mcp/actions/workflows/test.yml/badge.svg)](https://github.com/TOMO0904/obsidian-vault-mcp/actions/workflows/test.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![Python](https://img.shields.io/badge/python-3.10%2B-blue.svg)](pyproject.toml)

A small, **read-only** [MCP](https://modelcontextprotocol.io/) server that lets any
MCP-compatible chat AI (Claude Desktop, OpenMausBot, etc.) read your
[Obsidian](https://obsidian.md/) vault: search notes, fetch a note's content, and
list its `[[internal links]]`.

- 日本語: [README.ja.md](README.ja.md)
- Read-only by design: the server never writes to or deletes from the vault.
- Local-first: vault content goes only to the MCP client that asked. Nothing is
  sent anywhere else.
- Respects the vault's own `AGENTS.md` rule: `90_System/Indexes/catalog.jsonl`
  is searched **before** broad note reads.

## Table of contents

- [Quick start](#quick-start)
- [Tools](#tools)
- [Install](#install)
- [Configure an MCP client](#configure-an-mcp-client)
- [Examples](#examples)
- [Agent skill](#agent-skill)
- [Tests and CI](#tests-and-ci)
- [Known limitations](#known-limitations)
- [Layout](#layout)
- [Security notes](#security-notes)
- [License](#license)
- [Changelog](#changelog)

## Quick start

```bash
pip install .          # from a clone of this repository
# or: pip install git+https://github.com/TOMO0904/obsidian-vault-mcp
export OBSIDIAN_VAULT_PATH="/path/to/your/Obsidian Vault"
# Windows: set OBSIDIAN_VAULT_PATH=C:\Users\you\Documents\Obsidian Vault
```

Register the server in your MCP client (template:
[examples/mcp_client_config.example.json](examples/mcp_client_config.example.json)):

```json
{
  "mcpServers": {
    "obsidian-vault": {
      "command": "obsidian-vault-mcp",
      "args": [],
      "env": { "OBSIDIAN_VAULT_PATH": "/path/to/your/Obsidian Vault" }
    }
  }
}
```

Then just ask the AI, e.g. "search my vault for X" — the catalog index is
searched first, per the vault's AGENTS.md.

## Tools

| Tool | Description |
| --- | --- |
| `search_catalog(query, limit)` | Search the vault index `90_System/Indexes/catalog.jsonl` (searched first, per the vault's AGENTS.md). |
| `search_notes(query, limit)` | Catalog hits first, then full-text search over note paths/contents with snippets. |
| `get_note(path, max_chars)` | Read one note (path relative to the vault root). Path escapes outside the vault are rejected. |
| `list_links(path)` | List the `[[internal links]]` of a note (target + optional alias). |
| `list_notes()` | List all markdown notes in the vault. |

## Install

```bash
python -m venv .venv
.venv/Scripts/pip install -r requirements.txt        # Windows
# .venv/bin/pip install -r requirements.txt          # macOS / Linux
# for development (tests): pip install -r requirements-dev.txt
```

Or install the package directly: `pip install .` (provides the
`obsidian-vault-mcp` command). Requires Python 3.10+.

> **Note:** the PyPI package named `obsidian-vault-mcp` is an unrelated project
> by another author. Install this server from this repository as shown above.

## Configure an MCP client

Point your client at the server and set the vault path via the
`OBSIDIAN_VAULT_PATH` environment variable (or pass `--vault PATH`).

Example (Claude Desktop style `mcpServers` config) — a ready-to-edit copy lives
in [examples/mcp_client_config.example.json](examples/mcp_client_config.example.json):

```json
{
  "mcpServers": {
    "obsidian-vault": {
      "command": "obsidian-vault-mcp",
      "args": ["--vault", "C:/Users/you/Documents/Obsidian Vault"],
      "env": { "OBSIDIAN_VAULT_PATH": "C:/Users/you/Documents/Obsidian Vault" }
    }
  }
}
```

Run standalone for a manual smoke test (stdio, JSON-RPC):

```bash
obsidian-vault-mcp --vault "C:/Users/you/Documents/Obsidian Vault"
```

## Examples

- [examples/mcp_client_config.example.json](examples/mcp_client_config.example.json) —
  MCP client `mcpServers` template (env-var based; no secrets in the file).

## Agent skill

[`skill/`](skill/) is a ready-to-use agent skill (`SKILL.md`) for this server. It
tells an AI agent when to use the tools and how to search, read and follow
links well (catalog first, short literal keywords, cite note paths), and covers
privacy rules and error handling. It ships a self-contained single-file copy
of the server (`skill/scripts/obsidian_vault_mcp_server.py`) plus setup notes
for Claude Code, Claude Desktop, Cursor, VS Code / GitHub Copilot, Codex CLI
and Gemini CLI in `skill/references/setup.md`.

## Tests and CI

```bash
pip install .[dev]
python -m pytest -q
```

Covers the vault layer (catalog-first search, path-escape rejection, link
extraction) and an end-to-end stdio MCP handshake (`initialize`, `tools/list`,
`tools/call`) against a temporary vault. GitHub Actions runs the same suite on
every push/PR across Python 3.10-3.13 (see the CI badge above).

## Known limitations

- Automated tests cover the vault layer and the stdio JSON-RPC handshake.
  Connecting from a real desktop MCP client and long-running sessions have
  **not** been verified yet.
- If `90_System/Indexes/catalog.jsonl` does not exist, catalog search returns an
  empty list; full note search still works.
- `get_note` truncates content at 20,000 characters by default (override with
  `max_chars`).
- Hidden folders/files (names starting with `.`) are skipped when listing and
  searching notes.
- Read-only by design: there are no write tools at all.

## Layout

```
obsidian-vault-mcp/
├── .github/workflows/test.yml      # CI (pytest on Python 3.10-3.13)
├── examples/                       # sample MCP client config (no secrets)
├── skill/                          # agent skill: SKILL.md, references/, single-file server
├── src/obsidian_vault_mcp/
│   ├── vault.py     # read-only vault access (stdlib only, unit-testable)
│   └── server.py    # MCP (FastMCP) stdio server exposing the tools
├── tests/
│   ├── test_vault.py        # unit tests
│   ├── test_vault_paths.py  # path-traversal rejection tests
│   └── test_server_stdio.py # end-to-end MCP-over-stdio smoke test
├── LICENSE  CHANGELOG.md  pyproject.toml
├── README.md  README.ja.md
└── requirements.txt / requirements-dev.txt
```

## Security notes

- Read-only: no tool can create, modify, or delete vault files.
- Path traversal guard: any path resolving outside the vault (including via
  `..`, absolute paths, or symlinks) is rejected.
- No secrets are read, logged, or sent; the server only reads local files and
  answers the connected MCP client.

## License

MIT — see [LICENSE](LICENSE).

## Changelog

See [CHANGELOG.md](CHANGELOG.md).
