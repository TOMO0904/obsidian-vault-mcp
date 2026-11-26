"""obsidian-vault-mcp: read-only MCP server for an Obsidian vault."""

from .vault import VaultError, VaultReader

__version__ = "0.1.0"
__all__ = ["VaultError", "VaultReader", "__version__"]
