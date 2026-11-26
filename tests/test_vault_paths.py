"""Path-traversal / vault-escape rejection tests for the read-only vault layer."""

from __future__ import annotations

import os

import pytest

from obsidian_vault_mcp.vault import VaultError, VaultReader


@pytest.fixture
def vault(tmp_path):
    root = tmp_path / "vault"
    (root / "20_Knowledge").mkdir(parents=True)
    (root / "20_Knowledge" / "Alpha.md").write_text("# Alpha\n", encoding="utf-8")
    return root


def test_rejects_dotdot_escape(vault, tmp_path):
    (tmp_path / "outside.md").write_text("nope", encoding="utf-8")
    with pytest.raises(VaultError):
        VaultReader(vault).get_note("../outside.md")


def test_rejects_nested_traversal(vault, tmp_path):
    (tmp_path / "outside.md").write_text("nope", encoding="utf-8")
    with pytest.raises(VaultError):
        VaultReader(vault).resolve_note("20_Knowledge/../../outside.md")


def test_rejects_absolute_path_outside(vault, tmp_path):
    outside = tmp_path / "outside.md"
    outside.write_text("nope", encoding="utf-8")
    with pytest.raises(VaultError):
        VaultReader(vault).get_note(str(outside))


def test_rejects_vault_root_itself(vault):
    with pytest.raises(VaultError):
        VaultReader(vault).resolve_note(".")


def test_list_links_also_rejects_escape(vault, tmp_path):
    (tmp_path / "outside.md").write_text("[[x]]\n", encoding="utf-8")
    with pytest.raises(VaultError):
        VaultReader(vault).list_links("../outside.md")


def test_rejects_symlink_escape(vault, tmp_path):
    outside = tmp_path / "secret.md"
    outside.write_text("secret", encoding="utf-8")
    link = vault / "link.md"
    try:
        os.symlink(outside, link)
    except OSError:
        pytest.skip("symlink creation not permitted on this platform")
    with pytest.raises(VaultError):
        VaultReader(vault).get_note("link.md")
