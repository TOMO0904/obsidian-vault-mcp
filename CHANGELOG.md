# Changelog

All notable changes to this project are documented here.
The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [1.1.1] - 2026-11-27

### Added

- `skill/`: agent skill for this server (`SKILL.md`, `references/` with setup,
  tool reference and catalog format, and a self-contained single-file server in
  `skill/scripts/`). Server behaviour unchanged.

### Fixed

- README (EN/JA): removed the incorrect "install from PyPI" line. The PyPI
  package `obsidian-vault-mcp` is an unrelated project; install from this
  repository (`pip install .` or `pip install git+https://github.com/TOMO0904/obsidian-vault-mcp`).

## [1.1.0] - 2026-11-27

### Added

- `LICENSE` (MIT).
- CI: `.github/workflows/test.yml` runs the test suite on every push/PR across
  Python 3.10-3.13 (setup-python -> `pip install .[dev]` -> `pytest`).
- `examples/` with a sample MCP client config (`mcp_client_config.example.json`,
  env-var based, no secrets) and an examples README.
- `CHANGELOG.md` (this file).
- Path-traversal tests: `../` escape, nested `a/../../` escape, absolute paths
  outside the vault, symlink escape (skipped where symlinks are not permitted),
  the vault root itself, and escape rejection through `list_links`.

### Changed

- `README.md` / `README.ja.md` strengthened at parity: badges (CI, license,
  Python version), table of contents, quick start, known limitations, links to
  `examples/` and `CHANGELOG.md`, updated layout tree.
- `pyproject.toml`: version 1.1.0, `setuptools>=77` build requirement (SPDX
  `license = "MIT"` needs PEP 639 support), `authors`, `keywords`, `project.urls`.

### Fixed

- Nothing. No behavior change to the server; read-only guarantee unchanged.

## [1.0.0] - 2026-11-27

- Initial public release: read-only MCP server over stdio with tools
  `search_catalog`, `search_notes`, `get_note`, `list_links`, `list_notes`.
- Catalog-first search per the vault's AGENTS.md
  (`90_System/Indexes/catalog.jsonl` before broad note reads).
- Path-escape rejection (anything resolving outside the vault is refused).
- Tests: vault-layer unit tests plus an end-to-end stdio JSON-RPC smoke test.
