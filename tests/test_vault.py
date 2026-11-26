"""Unit tests for the read-only vault layer (no network, tmp vault fixture)."""

from __future__ import annotations

import json

import pytest

from obsidian_vault_mcp.vault import VaultError, VaultReader


@pytest.fixture
def vault(tmp_path):
    root = tmp_path / "vault"
    (root / "90_System" / "Indexes").mkdir(parents=True)
    (root / "AGENTS.md").write_text("# rules\n", encoding="utf-8")
    catalog = [
        {"path": "20_Knowledge/Alpha.md", "title": "Alpha", "type": "knowledge", "topics": ["research"]},
        {"path": "40_Projects/Beta.md", "title": "Beta project", "type": "project", "topics": ["upwork"]},
    ]
    catalog_path = root / "90_System" / "Indexes" / "catalog.jsonl"
    catalog_path.write_text("\n".join(json.dumps(c) for c in catalog) + "\n", encoding="utf-8")

    (root / "20_Knowledge").mkdir()
    (root / "20_Knowledge" / "Alpha.md").write_text(
        "# Alpha\nSee [[40_Projects/Beta|ベータ]] and [[Gamma]].\nkeyword apple here\n",
        encoding="utf-8",
    )
    (root / "40_Projects").mkdir()
    (root / "40_Projects" / "Beta.md").write_text("# Beta\nkeyword banana\n", encoding="utf-8")

    (root / ".obsidian").mkdir()
    (root / ".obsidian" / "hidden.md").write_text("keyword secret\n", encoding="utf-8")
    return root


def test_vault_must_exist(tmp_path):
    with pytest.raises(VaultError):
        VaultReader(tmp_path / "nope")


def test_iter_note_paths_skips_hidden_dirs(vault):
    paths = VaultReader(vault).iter_note_paths()
    assert "20_Knowledge/Alpha.md" in paths
    assert "40_Projects/Beta.md" in paths
    assert "AGENTS.md" in paths
    assert not any(p.startswith(".obsidian") for p in paths)


def test_search_catalog_by_topic(vault):
    hits = VaultReader(vault).search_catalog("upwork")
    assert len(hits) == 1
    assert hits[0]["path"] == "40_Projects/Beta.md"


def test_search_catalog_case_insensitive(vault):
    hits = VaultReader(vault).search_catalog("ALPHA")
    assert any(h["path"] == "20_Knowledge/Alpha.md" for h in hits)


def test_search_notes_returns_catalog_first(vault):
    result = VaultReader(vault).search_notes("alpha")
    assert result["catalog_hits"], "catalog must be searched first (vault AGENTS.md rule 1)"
    assert result["catalog_hits"][0]["path"] == "20_Knowledge/Alpha.md"
    assert any(h["path"] == "20_Knowledge/Alpha.md" for h in result["note_hits"])
    assert result["note_hits"][0]["snippet"]


def test_search_notes_finds_content(vault):
    result = VaultReader(vault).search_notes("banana")
    assert [h["path"] for h in result["note_hits"]] == ["40_Projects/Beta.md"]
    assert "banana" in result["note_hits"][0]["snippet"]


def test_get_note(vault):
    note = VaultReader(vault).get_note("20_Knowledge/Alpha.md")
    assert note["path"] == "20_Knowledge/Alpha.md"
    assert "# Alpha" in note["content"]
    assert note["truncated"] is False


def test_get_note_truncates(vault):
    note = VaultReader(vault).get_note("20_Knowledge/Alpha.md", max_chars=10)
    assert note["truncated"] is True
    assert len(note["content"]) == 10


def test_get_note_rejects_path_escape(vault, tmp_path):
    outside = tmp_path / "outside.md"
    outside.write_text("nope", encoding="utf-8")
    reader = VaultReader(vault)
    with pytest.raises(VaultError):
        reader.get_note("../outside.md")
    with pytest.raises(VaultError):
        reader.get_note(str(outside))


def test_get_note_missing(vault):
    with pytest.raises(VaultError):
        VaultReader(vault).get_note("20_Knowledge/Nope.md")


def test_list_links(vault):
    result = VaultReader(vault).list_links("20_Knowledge/Alpha.md")
    assert result["count"] == 2
    targets = [l["target"] for l in result["links"]]
    assert targets == ["40_Projects/Beta", "Gamma"]
    assert result["links"][0]["alias"] == "ベータ"
    assert result["links"][1]["alias"] is None
