# obsidian-vault-mcp

A small, **read-only** [MCP](https://modelcontextprotocol.io/) server that lets any
MCP-compatible chat AI (Claude Desktop, OpenMausBot, etc.) read your
[Obsidian](https://obsidian.md/) vault: search notes, fetch a note's content, and
list its `[[internal links]]`.

- Japanese README: [README.ja.md](README.ja.md)
- Read-only by design: the server never writes to or deletes from the vault.
- Local-first: vault content goes only to the MCP client that asked. Nothing is
  sent anywhere else.
- Respects the vault's own `AGENTS.md` rule: `90_System/Indexes/catalog.jsonl`
  is searched **before** broad note reads.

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
`obsidian-vault-mcp` command).

## Configure an MCP client

Point your client at the server and set the vault path via the
`OBSIDIAN_VAULT_PATH` environment variable (or pass `--vault PATH`).

Example (Claude Desktop style `mcpServers` config):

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

## Tests

```bash
python -m pytest -q
```

Covers the vault layer (catalog-first search, path-escape rejection, link
extraction) and an end-to-end stdio MCP handshake (`initialize`, `tools/list`,
`tools/call`) against a temporary vault.

## Layout

```
obsidian-vault-mcp/
├── pyproject.toml
├── requirements.txt / requirements-dev.txt
├── src/obsidian_vault_mcp/
│   ├── vault.py     # read-only vault access (stdlib only, unit-testable)
│   └── server.py    # MCP (FastMCP) stdio server exposing the tools
└── tests/
    ├── test_vault.py        # unit tests
    └── test_server_stdio.py # end-to-end MCP-over-stdio smoke test
```

## Security notes

- Read-only: no tool can create, modify, or delete vault files.
- Path traversal guard: any path resolving outside the vault is rejected.
- No secrets are read, logged, or sent; the server only reads local files and
  answers the connected MCP client.

## License

MIT
