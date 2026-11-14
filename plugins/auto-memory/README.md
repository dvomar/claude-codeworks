# Auto-Memory

Memory and knowledge maintenance for Claude Code, run in your live session — no headless subagents, no
separate API cost.

## What's included

- **`/mdv-wrap-session`** — run right before `/clear` or `/exit`. Reviews the live conversation and saves,
  without asking, what is worth keeping: a shared convention or pitfall becomes a rule in `.claude/rules/`,
  anything personal or one-off a memory; changed source files go to the `knowledge-updater` agent; an
  Obsidian vault built by `/mdv-obsidian-project-scope` gets its capability map and defect register updated.
  The summary lists every file it touched. Only you can start it.
- **`/mdv-improve-system`** — mines past transcripts for corrections you keep repeating and, after your
  approval, turns them into rules or memories.
- **`knowledge-updater`** agent — surgical edits to `.claude/knowledge/*.md` for the files listed in
  `.claude/.knowledge-dirty.txt`.

## Not included

The statusline and the hooks that fill `.claude/.knowledge-dirty.txt` and log session cost live in
[claude-code-setup](https://github.com/dvomar/claude-code-setup) and are installed into `~/.claude/` by its
sync. A plugin cannot ship them usefully: plugin hooks need `hooks/hooks.json`, and a plugin's
`settings.json` does not set `statusLine`. Without those hooks `/mdv-wrap-session` still saves rules and
memories; it just finds no dirty list for the knowledge pass.

## Installation

```
/plugin marketplace add dvomar/claude-codeworks
/plugin install auto-memory@codeworks
```
