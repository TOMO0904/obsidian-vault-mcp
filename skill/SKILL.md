---
name: obsidian-vault-reader
description: >-
  Answer questions from the user's own Obsidian vault through a bundled,
  read-only local MCP server. Use when the user asks what their notes say,
  wants a note found, summarized or compared, wants to follow [[wikilinks]]
  between notes, or wants an answer grounded in their vault with note paths
  cited. Never edits the vault.
summary: Read-only Obsidian vault search, note reading and wikilink traversal for AI agents, via a bundled local MCP server.
version: 1.0.0
tags: [obsidian, mcp, notes, knowledge-base, read-only, pkm]
keywords: [obsidian vault, mcp server, second brain, markdown notes, wikilinks, local-first, note search]
use_cases:
  - "What did I write about pricing in my notes?"
  - "Find my meeting notes about Project X and summarize the decisions."
  - "Open my note on onboarding and follow its links to related notes."
  - "Which of my notes mention both 'retention' and 'cohort'?"
---

# Obsidian Vault Reader

Lets the agent read the user's Obsidian vault safely: search it, open notes,
follow `[[internal links]]` between them, and answer with the note paths it used.
The work is done by a small local MCP server bundled with this skill
(`scripts/obsidian_vault_mcp_server.py`). It is **read-only**, makes **no network
requests**, and only reads files inside the vault folder it is given.

## When to use

Use this skill when the user:

- asks about the content of *their own* notes ("in my vault", "my notes on…", "what did I decide about…");
- wants a note located, read, summarized, compared or turned into an answer;
- wants related notes discovered by following wikilinks;
- wants an answer that cites where in their vault it came from.

Do **not** use it to create, edit, rename, move or delete notes. The server has no
write tools. If the user wants a change, draft the new text in chat and let them
paste it into Obsidian.

## Check the server is available

Look for the tools `search_catalog`, `search_notes`, `get_note`, `list_links` and
`list_notes`. Clients often add a prefix, for example
`mcp__obsidian-vault__search_notes` in Claude Code. If they are missing, the
server is not connected yet: walk the user through `references/setup.md` and
stop there. Never try to read the vault with shell commands instead.

## Tools (exact behaviour)

| Tool | Arguments | Returns |
| --- | --- | --- |
| `search_catalog` | `query`, `limit=20` | Entries from the optional index `90_System/Indexes/catalog.jsonl` whose `path`, `title`, `type`, `topics`, `tags` or `sources` contain `query`. `[]` if the vault has no catalog. |
| `search_notes` | `query`, `limit=20` | `{query, catalog_hits, note_hits}`. `note_hits` are `{path, snippet}` for notes whose path or text contains `query`, with the first matching line (up to 200 chars) as the snippet. |
| `get_note` | `path`, `max_chars=20000` | `{path, chars, truncated, content}` for one file. `path` is relative to the vault root and must include the extension. |
| `list_links` | `path` | `{path, count, links:[{target, alias}]}` for every `[[target]]` / `[[target\|alias]]` in the note. |
| `list_notes` | none | Every `.md` file in the vault as a vault-relative path, sorted, with hidden folders skipped. |

Full details and the error messages are in `references/tools.md`.

## Matching rules that change how you search

1. **Literal substring, case-insensitive.** There is no fuzzy, semantic or
   multi-word matching. `"apple pie recipe"` only matches that exact phrase.
   Search with **one short keyword** at a time, for example `retention`, then
   `cohort`, then intersect the results yourself.
2. **Try variants.** Singular and plural forms, abbreviations, synonyms, and the
   user's other languages. A Japanese vault needs Japanese keywords.
3. **Results come in path order, not ranked**, and stop at `limit`. If you get
   exactly `limit` hits, there are probably more: raise `limit` (for example
   50) or use a more specific keyword.
4. Hidden folders such as `.obsidian/` and `.trash/` are never searched or listed.

## Workflow

1. **Search the catalog first** with `search_catalog(keyword)`. It is cheap, and
   vaults that keep an index make it the authoritative map.
2. If the catalog is empty or has no hits, run `search_notes(keyword)`. It
   repeats the catalog hits and then scans every note, so on a large vault keep
   the call count low and the keywords sharp.
3. **Pick the 1-5 most relevant paths** from titles, paths and snippets. Open
   each one with `get_note(path)`. If `truncated` is `true` and the part you
   need is missing, call again with a larger `max_chars`.
4. **Follow links only when they help.** Call `list_links(path)`, then resolve each
   `target` to a file:
   - remove any `#heading` or `^block` suffix (`Beta#Plan` becomes `Beta`);
   - if the target has no extension, add `.md`;
   - if `get_note` returns `file not found in vault`, the link is probably
     written by note name only. Find the full path with `search_notes` on the
     name, or use `list_notes` and match the file name.

   Image and PDF embeds such as `![[diagram.png]]` also appear as links. Skip them,
   because `get_note` would return their raw bytes as text. One hop of links is
   usually enough. Go further only when the user asks.
5. **Answer with sources.** Name every note you relied on by its vault path, for
   example `Projects/Onboarding.md`. Quote short excerpts, not whole notes. Say
   clearly when the vault does not contain the answer instead of filling gaps
   from general knowledge.

Use `list_notes` for questions about the vault's structure, such as "what folders
or notes do I have about X?". Avoid dumping its full output on large vaults.

## Privacy and safety

- Vault content is the user's private data. Do not send it to web search, other
  tools or external services unless the user explicitly asks you to.
- Read only what the task needs. Do not browse unrelated notes "just in case".
- `get_note` can open any file inside the vault, including attachments. Do not
  open Obsidian's own config (`.obsidian/`) or plugin data unless the user asks.
- The server refuses every path outside the vault (`..`, absolute paths and
  symlinks that leave it). Do not try to work around this.

## Errors

| Message | Meaning and next step |
| --- | --- |
| `vault path not configured` | `OBSIDIAN_VAULT_PATH` or `--vault` is missing from the client config. See `references/setup.md`. |
| `vault not found or not a directory` | The configured path is wrong. Ask the user for the absolute path of their vault folder. |
| `file not found in vault: '…'` | Wrong relative path, or the `.md` extension is missing. Resolve it with `search_notes` or `list_notes`. |
| `path escapes vault` | The path points outside the vault. Use a vault-relative path. |

## Optional: a catalog for faster, better search

If the user wants more reliable search across a big vault, suggest that they keep
`90_System/Indexes/catalog.jsonl`, with one JSON object per line describing each
note. `references/catalog-format.md` explains the format. Because this skill is
read-only, the catalog is written by the user or another tool, never by this
server.

## Limits

- Text search only: no embeddings, no ranking, no frontmatter or tag queries
  beyond plain substring matching.
- `search_notes` reads every note on each call, so it can be slow on vaults with
  tens of thousands of notes.
- The server code has automated tests (vault layer plus a stdio JSON-RPC
  handshake) on Python 3.10-3.13. Behaviour inside each desktop client depends
  on that client's MCP support.
