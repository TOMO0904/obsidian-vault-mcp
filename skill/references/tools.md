# Tool reference

Every tool returns a JSON string. Paths are vault-relative and use `/`.

## search_catalog(query: str, limit: int = 20)

This tool reads `90_System/Indexes/catalog.jsonl`, an optional index with one
JSON object per line. Lines that are not valid JSON are skipped. An entry
matches when `query` occurs, case-insensitively, in the concatenation of its
`path`, `title`, `type`, `topics`, `tags` and `sources` fields. Entries are
returned unchanged, in file order, up to `limit`.

- The catalog file is missing → `[]`
- `query` is empty → `[]`

## search_notes(query: str, limit: int = 20)

```json
{
  "query": "apple",
  "catalog_hits": [],
  "note_hits": [
    { "path": "Notes/Alpha.md", "snippet": "keyword apple" }
  ]
}
```

`catalog_hits` is the same as `search_catalog(query, limit)`. A note matches
when `query` occurs, case-insensitively, in its path or full text. The snippet
is the first matching line, trimmed to 200 characters. It is empty when only
the path matched. Notes are scanned in sorted path order and the scan stops at
`limit` hits, so results are **not ranked**. An empty `query` returns no
`note_hits`.

## get_note(path: str, max_chars: int = 20000)

```json
{ "path": "Notes/Alpha.md", "chars": 68, "truncated": false, "content": "# Alpha\n..." }
```

`chars` is the full length of the note. `content` is cut to `max_chars`, and
`truncated` tells you whether it was. The tool reads any file inside the vault
as UTF-8, replacing invalid bytes, so binary attachments come back as
unreadable text and should not be opened. `path` must include the extension:
`Notes/Alpha` fails, `Notes/Alpha.md` works.

## list_links(path: str)

```json
{
  "path": "Notes/Alpha.md",
  "count": 2,
  "links": [
    { "target": "Beta", "alias": "the beta note" },
    { "target": "Beta#Plan", "alias": null }
  ]
}
```

The tool matches `[[target]]` and `[[target|alias]]`, including the inner part
of embeds (`![[file.png]]`). Targets are returned exactly as written: they may
have no extension, may be a bare note name instead of a path, and may carry a
`#heading` or `^block` suffix. SKILL.md, workflow step 4, explains how to
resolve them.

## list_notes()

`["Notes/Alpha.md", "Notes/Beta.md"]`: every `*.md` file under the vault, sorted.
Any path containing a component that starts with `.` (for example `.obsidian`
or `.trash`) is skipped.

## Errors

The tool call fails with one of these messages:

- `vault path not configured: set OBSIDIAN_VAULT_PATH or pass --vault`
- `vault not found or not a directory: <path>`
- `path escapes vault: '<path>'`. The path resolved outside the vault through
  `..`, an absolute path or a symlink.
- `file not found in vault: '<path>'`
