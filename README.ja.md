# obsidian-vault-mcp

チャットAI（Claude Desktop、OpenMausBot などMCP対応クライアント）から
[Obsidian](https://obsidian.md/) のVaultを**読み取り専用**で参照できる小型MCPサーバーです。
ノート検索・本文取得・`[[内部リンク]]`一覧ができます。

- English README: [README.md](README.md)
- 読み取り専用: Vaultへの書き込み・削除は一切行いません。
- ローカル完結: Vaultの内容は質問してきたMCPクライアントにだけ返します。外部送信はしません。
- Vault自身の `AGENTS.md` ルールを尊重: 広い読み取りの前に
  `90_System/Indexes/catalog.jsonl` を先に検索します。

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

またはパッケージとして直接: `pip install .`（`obsidian-vault-mcp` コマンドが入ります）。

## MCPクライアント設定

Vaultのパスは環境変数 `OBSIDIAN_VAULT_PATH` か `--vault PATH` で指定します。

設定例（Claude Desktop型の `mcpServers`）:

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

## テスト

```bash
python -m pytest -q
```

Vault層（catalog優先検索・パスエスケープ拒否・リンク抽出）と、
一時Vaultに対する end-to-end の stdio MCP ハンドシェイク
（`initialize` / `tools/list` / `tools/call`）をカバーします。

## 構成

```
obsidian-vault-mcp/
├── pyproject.toml
├── requirements.txt / requirements-dev.txt
├── src/obsidian_vault_mcp/
│   ├── vault.py     # 読み取り専用のVaultアクセス（標準ライブラリのみ・単体テスト可能）
│   └── server.py    # MCP（FastMCP）stdioサーバー
└── tests/
    ├── test_vault.py        # 単体テスト
    └── test_server_stdio.py # MCP-over-stdio の end-to-end スモークテスト
```

## セキュリティ

- 読み取り専用: Vaultファイルの作成・変更・削除はできません。
- パス検査: vault外に解決されるパスはすべて拒否します。
- 秘密情報の読み取り・ログ出力・送信は行いません。ローカルファイルを読み、
  接続されたMCPクライアントに答えるだけです。

## ライセンス

MIT
