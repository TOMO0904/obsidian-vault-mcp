# obsidian-vault-mcp

[![CI](https://github.com/TOMO0904/obsidian-vault-mcp/actions/workflows/test.yml/badge.svg)](https://github.com/TOMO0904/obsidian-vault-mcp/actions/workflows/test.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![Python](https://img.shields.io/badge/python-3.10%2B-blue.svg)](pyproject.toml)

チャットAI（Claude Desktop、OpenMausBot などMCP対応クライアント）から
[Obsidian](https://obsidian.md/) のVaultを**読み取り専用**で参照できる小型MCPサーバーです。
ノート検索・本文取得・`[[内部リンク]]`一覧ができます。

- English README: [README.md](README.md)
- 読み取り専用: Vaultへの書き込み・削除は一切行いません。
- ローカル完結: Vaultの内容は質問してきたMCPクライアントにだけ返します。外部送信はしません。
- Vault自身の `AGENTS.md` ルールを尊重: 広い読み取りの前に
  `90_System/Indexes/catalog.jsonl` を先に検索します。

## 目次

- [クイックスタート](#クイックスタート)
- [ツール一覧](#ツール一覧)
- [インストール](#インストール)
- [MCPクライアント設定](#mcpクライアント設定)
- [サンプル](#サンプル)
- [エージェント用スキル](#エージェント用スキル)
- [テストとCI](#テストとci)
- [既知の制限](#既知の制限)
- [構成](#構成)
- [セキュリティ](#セキュリティ)
- [ライセンス](#ライセンス)
- [変更履歴](#変更履歴)

## クイックスタート

```bash
pip install .          # このリポジトリをクローンした場合
# または: pip install git+https://github.com/TOMO0904/obsidian-vault-mcp
export OBSIDIAN_VAULT_PATH="/path/to/your/Obsidian Vault"
# Windows: set OBSIDIAN_VAULT_PATH=C:\Users\you\Documents\Obsidian Vault
```

MCPクライアントにサーバーを登録します（テンプレート:
[examples/mcp_client_config.example.json](examples/mcp_client_config.example.json)）:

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

あとはAIに話しかけるだけです（「VaultからXを検索して」など）。
VaultのAGENTS.mdのルールに従い、索引が先に検索されます。

## ツール一覧

| ツール | 説明 |
| --- | --- |
| `search_catalog(query, limit)` | Vault索引 `90_System/Indexes/catalog.jsonl` を検索（AGENTS.mdのルールで最優先）。 |
| `search_notes(query, limit)` | まず索引ヒット、その後ノートのパス・本文を全文検索（スニペット付き）。 |
| `get_note(path, max_chars)` | 1ノートの本文を取得（vaultルートからの相対パス。vault外に出るパスは拒否）。 |
| `list_links(path)` | ノート内の `[[内部リンク]]` を一覧（target と任意の alias）。 |
| `list_notes()` | Vault内の全Markdownノートを一覧。 |

## インストール

```bash
python -m venv .venv
.venv/Scripts/pip install -r requirements.txt        # Windows
# .venv/bin/pip install -r requirements.txt          # macOS / Linux
# 開発用（テスト含む）: pip install -r requirements-dev.txt
```

またはパッケージとして直接: `pip install .`（`obsidian-vault-mcp` コマンドが入ります）。Python 3.10以上が必要です。

> **注意:** PyPI上の `obsidian-vault-mcp` は別の作者による無関係なパッケージです。
> このサーバーは上記のとおりこのリポジトリからインストールしてください。

## MCPクライアント設定

Vaultのパスは環境変数 `OBSIDIAN_VAULT_PATH` か `--vault PATH` で指定します。

設定例（Claude Desktop型の `mcpServers`。編集済みテンプレートは
[examples/mcp_client_config.example.json](examples/mcp_client_config.example.json)）:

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

手動スモークテスト（stdioのJSON-RPC）:

```bash
obsidian-vault-mcp --vault "C:/Users/you/Documents/Obsidian Vault"
```

## サンプル

- [examples/mcp_client_config.example.json](examples/mcp_client_config.example.json) —
  MCPクライアントの `mcpServers` 設定テンプレート（環境変数ベース。秘密情報は含みません）。

## エージェント用スキル

[`skill/`](skill/) は、このサーバー用のエージェントスキル（`SKILL.md`）です。AIエージェントに、
いつツールを使うか、どう検索・読み込み・リンク追跡をするか（索引を先に検索、短いキーワードで完全一致検索、
根拠のノートパスを明示）を指示し、プライバシーの注意とエラー対処も含みます。単一ファイル版のサーバー
（`skill/scripts/obsidian_vault_mcp_server.py`）と、Claude Code・Claude Desktop・Cursor・
VS Code / GitHub Copilot・Codex CLI・Gemini CLI 向けの設定手順（`skill/references/setup.md`、英語）を同梱しています。

## テストとCI

```bash
pip install .[dev]
python -m pytest -q
```

Vault層（catalog優先検索・パスエスケープ拒否・リンク抽出）と、
一時Vaultに対する end-to-end の stdio MCP ハンドシェイク
（`initialize` / `tools/list` / `tools/call`）をカバーします。
GitHub Actionsが push/PR ごとに Python 3.10〜3.13 で同じテストを実行します（上部のCIバッジ参照）。

## 既知の制限

- 自動テストはVault層と stdio JSON-RPC ハンドシェイクをカバーしています。
  実際のデスクトップMCPクライアントからの接続や長時間の常駐運転は**未検証**です。
- `90_System/Indexes/catalog.jsonl` が存在しない場合、索引検索は空になります（ノート検索は動きます）。
- `get_note` は既定で本文を20,000文字で切り詰めます（`max_chars`で変更可）。
- 隠しフォルダ・ファイル（`.` 始まりの名前）はノート一覧・検索から除外されます。
- 読み取り専用が設計です: 書き込みツールは存在しません。

## 構成

```
obsidian-vault-mcp/
├── .github/workflows/test.yml      # CI（Python 3.10〜3.13でpytest）
├── examples/                       # MCPクライアント設定のサンプル（秘密情報なし）
├── skill/                          # エージェント用スキル（SKILL.md・references/・単一ファイル版サーバー）
├── src/obsidian_vault_mcp/
│   ├── vault.py     # 読み取り専用のVaultアクセス（標準ライブラリのみ・単体テスト可能）
│   └── server.py    # MCP（FastMCP）stdioサーバー
├── tests/
│   ├── test_vault.py        # 単体テスト
│   ├── test_vault_paths.py  # パストラバーサル拒否テスト
│   └── test_server_stdio.py # MCP-over-stdio の end-to-end スモークテスト
├── LICENSE  CHANGELOG.md  pyproject.toml
├── README.md  README.ja.md
└── requirements.txt / requirements-dev.txt
```

## セキュリティ

- 読み取り専用: Vaultファイルの作成・変更・削除はできません。
- パス検査: vault外に解決されるパス（`..`、絶対パス、シンボリックリンク経由を含む）はすべて拒否します。
- 秘密情報の読み取り・ログ出力・送信は行いません。ローカルファイルを読み、
  接続されたMCPクライアントに答えるだけです。

## ライセンス

MIT — [LICENSE](LICENSE) を参照。

## 変更履歴

[CHANGELOG.md](CHANGELOG.md) を参照。
