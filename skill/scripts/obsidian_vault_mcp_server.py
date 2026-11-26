#!/usr/bin/env python3
"""Obsidian Vault Reader - single-file, read-only MCP server (stdio).

Self-contained build of obsidian-vault-mcp v1.1.1 (MIT, (c) 2026 TOMO0904).
Requires Python 3.10+ and the official MCP SDK:  pip install "mcp>=1.8,<2"

Run:  python obsidian_vault_mcp_server.py --vault "/path/to/your/vault"
  or set OBSIDIAN_VAULT_PATH and run without --vault.

Tools: search_catalog, search_notes, get_note, list_links, list_notes.
The server never writes to or deletes from the vault, makes no network
requests, and returns vault content only to the MCP client that asked.
"""

from __future__ import annotations

# ----------------------------------------------------------------------
# vault access layer (read-only, stdlib only)
# ----------------------------------------------------------------------
import json
import re
from dataclasses import dataclass
from pathlib import Path

CATALOG_REL = Path("90_System") / "Indexes" / "catalog.jsonl"
LINK_RE = re.compile(r"\[\[([^\[\]|]+)(?:\|([^\[\]]+))?\]\]")
MAX_NOTE_CHARS = 20_000


class VaultError(Exception):
    """Raised for any vault access problem (bad path, missing note, ...)."""


@dataclass
class VaultReader:
    """Read-only reader for one Obsidian vault directory."""

    root: Path

    def __post_init__(self) -> None:
        self.root = Path(self.root).expanduser().resolve()
        if not self.root.is_dir():
            raise VaultError(f"vault not found or not a directory: {self.root}")

    # ------------------------------------------------------------------
    # path safety
    # ------------------------------------------------------------------
    def resolve_note(self, rel_path: str) -> Path:
        """Resolve a vault-relative path, refusing anything outside the vault."""
        candidate = (self.root / rel_path).resolve()
        if candidate != self.root and self.root not in candidate.parents:
            raise VaultError(f"path escapes vault: {rel_path!r}")
        if not candidate.is_file():
            raise VaultError(f"file not found in vault: {rel_path!r}")
        return candidate

    # ------------------------------------------------------------------
    # listing
    # ------------------------------------------------------------------
    def iter_note_paths(self) -> list[str]:
        """All markdown notes as vault-relative POSIX paths (hidden dirs skipped)."""
        out: list[str] = []
        for p in sorted(self.root.rglob("*.md")):
            rel = p.relative_to(self.root)
            parts = rel.parts
            if any(part.startswith(".") for part in parts):
                continue
            out.append(rel.as_posix())
        return out

    # ------------------------------------------------------------------
    # catalog (optional index: search it before broad note reads)
    # ------------------------------------------------------------------
    def read_catalog(self) -> list[dict]:
        catalog_path = self.root / CATALOG_REL
        if not catalog_path.is_file():
            return []
        entries: list[dict] = []
        for line in catalog_path.read_text(encoding="utf-8", errors="replace").splitlines():
            line = line.strip()
            if not line:
                continue
            try:
                entries.append(json.loads(line))
            except json.JSONDecodeError:
                continue
        return entries

    def search_catalog(self, query: str, limit: int = 20) -> list[dict]:
        """Case-insensitive search over catalog entries (path/title/topics/...)."""
        q = query.casefold()
        if not q:
            return []
        hits: list[dict] = []
        for entry in self.read_catalog():
            haystack = " ".join(
                str(entry.get(k, "")) for k in ("path", "title", "type", "topics", "tags", "sources")
            )
            if q in haystack.casefold():
                hits.append(entry)
                if len(hits) >= limit:
                    break
        return hits

    # ------------------------------------------------------------------
    # notes
    # ------------------------------------------------------------------
    def search_notes(self, query: str, limit: int = 20) -> dict:
        """Search the vault.

        The catalog index (if present) is searched first and its
        hits are returned under ``catalog_hits``; broad note contents are then
        searched and returned under ``note_hits`` with a snippet.
        """
        q = query.casefold()
        result = {"query": query, "catalog_hits": self.search_catalog(query, limit=limit), "note_hits": []}
        if not q:
            return result
        note_hits: list[dict] = []
        for rel in self.iter_note_paths():
            text = (self.root / rel).read_text(encoding="utf-8", errors="replace")
            if q in rel.casefold() or q in text.casefold():
                snippet = ""
                for line in text.splitlines():
                    if q in line.casefold():
                        snippet = line.strip()[:200]
                        break
                note_hits.append({"path": rel, "snippet": snippet})
                if len(note_hits) >= limit:
                    break
        result["note_hits"] = note_hits
        return result

    def get_note(self, rel_path: str, max_chars: int = MAX_NOTE_CHARS) -> dict:
        """Read one file's content (read-only, truncated at ``max_chars``)."""
        path = self.resolve_note(rel_path)
        text = path.read_text(encoding="utf-8", errors="replace")
        return {
            "path": path.relative_to(self.root).as_posix(),
            "chars": len(text),
            "truncated": len(text) > max_chars,
            "content": text[:max_chars],
        }

    def list_links(self, rel_path: str) -> dict:
        """List ``[[internal links]]`` found in a note (target + optional alias)."""
        path = self.resolve_note(rel_path)
        text = path.read_text(encoding="utf-8", errors="replace")
        links = [
            {"target": m.group(1).strip(), "alias": (m.group(2) or "").strip() or None}
            for m in LINK_RE.finditer(text)
        ]
        return {
            "path": path.relative_to(self.root).as_posix(),
            "count": len(links),
            "links": links,
        }


# ----------------------------------------------------------------------
# MCP server
# ----------------------------------------------------------------------
import argparse
import json
import os

from mcp.server.fastmcp import FastMCP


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

    Optional index: if the vault keeps a JSONL catalog there, search it before
    broad note reads. Returns matching catalog entries as JSON ([] if absent).
    """
    return _dumps(get_reader().search_catalog(query, limit=limit))


@mcp.tool()
def search_notes(query: str, limit: int = 20) -> str:
    """Search the whole vault: catalog hits first, then note paths/contents.

    Returns JSON with "catalog_hits" (index matches) and "note_hits"
    (note path + snippet). Case-insensitive substring match, path order.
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
