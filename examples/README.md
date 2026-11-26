# Examples

- `mcp_client_config.example.json` — template for the `mcpServers` section of an
  MCP client config (Claude Desktop, OpenMausBot, ...). Replace
  `OBSIDIAN_VAULT_PATH` with the absolute path of your vault. On Windows use a
  path like `C:/Users/you/Documents/Obsidian Vault`.
  - 日本語: `OBSIDIAN_VAULT_PATH` をお使いのVaultの絶対パスに置き換えてください（Windowsでは `C:/Users/you/Documents/Obsidian Vault` 形式）。

The vault path can also be passed as a command-line argument instead of the
environment variable:

```json
{
  "mcpServers": {
    "obsidian-vault": {
      "command": "obsidian-vault-mcp",
      "args": ["--vault", "/ABSOLUTE/PATH/TO/YOUR/Obsidian Vault"]
    }
  }
}
```

No secrets belong in this file: the server only needs the local vault path.
