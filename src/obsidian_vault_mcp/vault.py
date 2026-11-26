"""Read-only access layer for an Obsidian vault.

The vault's own AGENTS.md rules are implemented here:

1. ``90_System/Indexes/catalog.jsonl`` is searched *before* broad note
   reads (see :meth:`VaultReader.search_notes`).
2. Notes are only ever read, never written or deleted.

Nothing in this module sends data anywhere; it only reads local files.
"""

from __future__ import annotations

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
    # catalog (vault AGENTS.md rule 1: search the index first)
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

        Per the vault AGENTS.md, the catalog index is searched first and its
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
