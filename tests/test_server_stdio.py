"""End-to-end smoke test: run the real MCP server over stdio and speak JSON-RPC to it."""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import pytest


@pytest.fixture
def vault(tmp_path):
    (tmp_path / "90_System" / "Indexes").mkdir(parents=True)
    catalog = [{"path": "20_Knowledge/Alpha.md", "title": "Alpha", "type": "knowledge", "topics": ["research"]}]
    (tmp_path / "90_System" / "Indexes" / "catalog.jsonl").write_text(
        json.dumps(catalog[0]) + "\n", encoding="utf-8"
    )
    (tmp_path / "20_Knowledge").mkdir()
    (tmp_path / "20_Knowledge" / "Alpha.md").write_text(
        "# Alpha\nLink to [[40_Projects/Beta]].\nkeyword apple\n", encoding="utf-8"
    )
    return tmp_path


def _msg(id, method, params=None):
    m = {"jsonrpc": "2.0", "id": id, "method": method}
    if params is not None:
        m["params"] = params
    return json.dumps(m)


def _call_server(vault: Path) -> dict[int, dict]:
    """Start the server and talk JSON-RPC over stdio, one request at a time.

    Requests are written one by one and each response is read before the next
    request is sent; stdin is only closed at the end, because closing it early
    can drop responses still in flight.
    """
    proc = subprocess.Popen(
        [sys.executable, "-m", "obsidian_vault_mcp.server", "--vault", str(vault)],
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.DEVNULL,
        text=True,
        encoding="utf-8",
        bufsize=1,
    )
    responses: dict[int, dict] = {}

    def send(line: str) -> None:
        proc.stdin.write(line + "\n")
        proc.stdin.flush()

    def read_response() -> dict:
        while True:
            line = proc.stdout.readline()
            if not line:
                raise AssertionError(f"server closed stdout; got responses {sorted(responses)}")
            try:
                msg = json.loads(line)
            except json.JSONDecodeError:
                continue
            if "id" in msg:
                return msg

    try:
        send(_msg(1, "initialize", {
            "protocolVersion": "2024-11-05",
            "capabilities": {},
            "clientInfo": {"name": "smoke-test", "version": "0.1"},
        }))
        responses[1] = read_response()
        send(json.dumps({"jsonrpc": "2.0", "method": "notifications/initialized"}))
        send(_msg(2, "tools/list"))
        responses[2] = read_response()
        for id_, name, args in [
            (3, "search_notes", {"query": "alpha"}),
            (4, "get_note", {"path": "20_Knowledge/Alpha.md"}),
            (5, "list_links", {"path": "20_Knowledge/Alpha.md"}),
            (6, "get_note", {"path": "../escape.md"}),
        ]:
            send(_msg(id_, "tools/call", {"name": name, "arguments": args}))
            responses[id_] = read_response()
    finally:
        proc.stdin.close()
        proc.wait(timeout=30)
    return responses


def test_server_stdio_handshake_and_tools(vault):
    responses = _call_server(vault)

    init = responses[1]["result"]
    assert init["serverInfo"]["name"] == "obsidian-vault-mcp"

    tools = {t["name"] for t in responses[2]["result"]["tools"]}
    assert {"search_catalog", "search_notes", "get_note", "list_links", "list_notes"} <= tools

    search = json.loads(responses[3]["result"]["content"][0]["text"])
    assert search["catalog_hits"][0]["path"] == "20_Knowledge/Alpha.md"
    assert any(h["path"] == "20_Knowledge/Alpha.md" for h in search["note_hits"])

    note = json.loads(responses[4]["result"]["content"][0]["text"])
    assert "# Alpha" in note["content"]

    links = json.loads(responses[5]["result"]["content"][0]["text"])
    assert links["links"][0]["target"] == "40_Projects/Beta"

    # path escape must be reported as a tool error, not crash the server
    err = responses[6]["result"]
    assert err.get("isError") is True
