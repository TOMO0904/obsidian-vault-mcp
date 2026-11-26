"""MCP server exposing a read-only view of an Obsidian vault over stdio.

Configure the vault location with the ``OBSIDIAN_VAULT_PATH`` environment
variable or the ``--vault`` command-line argument. The server never writes
to the vault and never sends vault content anywhere except to the MCP
client that asked.
"""

from __future__ import annotations

import argparse
import json
import os

from mcp.server.fastmcp import FastMCP

from .vault import MAX_NOTE_CHARS, VaultReader

mcp = FastMCP("obsidian-vault-mcp")

_reader: VaultReader | None = None
_vault_path: str = os.environ.get("OBSIDIAN_VAULT_PATH", "")


def get_reader() -> VaultReader:
    global _reader
    if _reader is None:
        if not _vault_path:
            raise RuntimeError(
                "vault path not configured: set OBSIDIAN_VAULT_PATH or pass --vault"
            )
        _reader = VaultReader(_vault_path)
    return _reader


def _dumps(obj: object) -> str:
    return json.dumps(obj, ensure_ascii=False, indent=2)


@mcp.tool()
def search_catalog(query: str, limit: int = 20) -> str:
    """Search the vault index 90_System/Indexes/catalog.jsonl.

    The vault's AGENTS.md requires searching this catalog before broad note
    reads, so prefer this tool first. Returns matching catalog entries as JSON.
    """
    return _dumps(get_reader().search_catalog(query, limit=limit))


@mcp.tool()
def search_notes(query: str, limit: int = 20) -> str:
    """Search the whole vault: catalog hits first, then note paths/contents.

    Returns JSON with "catalog_hits" (index matches) and "note_hits"
    (note path + snippet). This is the broad read the vault AGENTS.md
    guards with the catalog-first rule.
    """
    return _dumps(get_reader().search_notes(query, limit=limit))


@mcp.tool()
def get_note(path: str, max_chars: int = MAX_NOTE_CHARS) -> str:
    """Read one note's content (read-only). "path" is relative to the vault root."""
    return _dumps(get_reader().get_note(path, max_chars=max_chars))


@mcp.tool()
def list_links(path: str) -> str:
    """List the [[internal links]] of a note as JSON (target + alias)."""
    return _dumps(get_reader().list_links(path))


@mcp.tool()
def list_notes() -> str:
    """List all markdown notes in the vault as vault-relative paths (JSON array)."""
    return _dumps(get_reader().iter_note_paths())


def main() -> None:
    global _vault_path
    parser = argparse.ArgumentParser(description="Obsidian Vault MCP server (read-only, stdio)")
    parser.add_argument(
        "--vault",
        default=os.environ.get("OBSIDIAN_VAULT_PATH", ""),
        help="Path to the Obsidian vault (or set OBSIDIAN_VAULT_PATH)",
    )
    args, _unknown = parser.parse_known_args()
    if args.vault:
        _vault_path = args.vault
    mcp.run()


if __name__ == "__main__":
    main()
