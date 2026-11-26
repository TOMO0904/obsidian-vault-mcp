# Optional catalog: 90_System/Indexes/catalog.jsonl

The server never writes this file. Create and maintain it yourself, with an
Obsidian plugin or script, or by asking an agent that has write access. When
the file exists, `search_catalog` and the first half of `search_notes` use it,
which gives fast, curated matches before the full-text scan.

The format is one JSON object per line, UTF-8. Only these fields are searched,
and all of them are optional:

| Field | Type | Example |
| --- | --- | --- |
| `path` | string, vault-relative | `"Projects/Onboarding.md"` |
| `title` | string | `"Customer onboarding playbook"` |
| `type` | string | `"project"`, `"meeting"`, `"reference"` |
| `topics` | list or string | `["onboarding", "retention"]` |
| `tags` | list or string | `["#customer", "#process"]` |
| `sources` | list or string | `["Interview 2026-03-02"]` |

Example lines:

```
{"path": "Projects/Onboarding.md", "title": "Customer onboarding playbook", "type": "project", "topics": ["onboarding", "retention"]}
{"path": "Meetings/2026-03-02 Kickoff.md", "title": "Kickoff with Acme", "type": "meeting", "topics": ["acme", "scope"], "sources": ["call notes"]}
```

You can add other fields, such as `summary` or `updated`. They are returned
with the entry but are not searched. Keeping `path` accurate matters most,
because the agent passes it straight to `get_note`.
