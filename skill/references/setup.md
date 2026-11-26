# Setup: connect the bundled server to your agent

You need **Python 3.10+**, the official MCP Python SDK and the absolute path of
your Obsidian vault folder, which is the folder that contains `.obsidian/`.

## 1. Put the server somewhere permanent

Copy `scripts/obsidian_vault_mcp_server.py` from this skill to a stable
location, for example `~/mcp/obsidian_vault_mcp_server.py` or
`C:\Users\you\mcp\obsidian_vault_mcp_server.py`. Your MCP client starts it
from that path every time it launches.

## 2. Install the MCP SDK (one dependency)

A dedicated virtual environment is recommended:

```bash
python -m venv ~/mcp/.venv
~/mcp/.venv/bin/pip install "mcp>=1.8,<2"          # macOS / Linux
# Windows: %USERPROFILE%\mcp\.venv\Scripts\pip install "mcp>=1.8,<2"
```

In the configs below, use that venv's Python as the `command`:

- macOS / Linux: `~/mcp/.venv/bin/python`. Write it as a full absolute path, because many clients do not expand `~`.
- Windows: `C:/Users/you/mcp/.venv/Scripts/python.exe`

Forward slashes work in Windows paths inside JSON. With backslashes you must
double them (`C:\\Users\\...`).

## 3. Register the server in your client

Replace `PYTHON`, `SERVER` and `VAULT` with your three absolute paths.

### Claude Code

```bash
claude mcp add obsidian-vault --scope user -e OBSIDIAN_VAULT_PATH="VAULT" -- PYTHON SERVER
claude mcp list        # should show obsidian-vault as connected
```

### Claude Desktop

Edit `claude_desktop_config.json` (macOS: `~/Library/Application Support/Claude/`,
Windows: `%APPDATA%\Claude\`), then restart Claude Desktop:

```json
{
  "mcpServers": {
    "obsidian-vault": {
      "command": "PYTHON",
      "args": ["SERVER"],
      "env": { "OBSIDIAN_VAULT_PATH": "VAULT" }
    }
  }
}
```

### Cursor

Use the same `mcpServers` block in `~/.cursor/mcp.json` (all projects) or
`.cursor/mcp.json` (one project).

### Gemini CLI

Use the same `mcpServers` block in `~/.gemini/settings.json`.

### VS Code / GitHub Copilot (agent mode)

`.vscode/mcp.json`:

```json
{
  "servers": {
    "obsidian-vault": {
      "type": "stdio",
      "command": "PYTHON",
      "args": ["SERVER"],
      "env": { "OBSIDIAN_VAULT_PATH": "VAULT" }
    }
  }
}
```

### Codex CLI

`~/.codex/config.toml`:

```toml
[mcp_servers.obsidian-vault]
command = "PYTHON"
args = ["SERVER"]
env = { OBSIDIAN_VAULT_PATH = "VAULT" }
```

### Any other MCP client

Start the server as a stdio process:
`PYTHON SERVER --vault "VAULT"`. You can pass `--vault` instead of the
environment variable.

## 4. Check it works

Ask the agent: *"List the notes in my vault."* It should call `list_notes` and
show vault-relative paths. If it reports `vault path not configured` or
`vault not found`, fix the `VAULT` value and restart the client.

## Notes

- No API keys or secrets are needed. Do not put any in this config.
- The server only reads files under `VAULT`. It does not write, delete or make
  network requests.
- Several vaults: register the server once per vault under different names,
  for example `obsidian-work` and `obsidian-personal`.
