---
name: mdv-git-prepare-commit
description: Stage only the changes that belong to the current piece of work and propose a Conventional Commits title for them — keeps whatever you already staged by hand, never commits.
disable-model-invocation: true
---

# Prepare Commit

Prepares a focused commit: stages the files that belong to the current implementation or fix and proposes
a title. The user commits.

## 1. Respect what is already staged

```bash
git diff --cached --name-only
```

Anything already staged was staged on purpose — often hunk by hunk with `git add -p`, which unstaging would
destroy. Never run `git reset`, `git restore --staged` or anything else that unstages. If the index is not
empty, treat it as the user's selection: only report other changed files that look like they belong to the
same work, and propose the title for what is staged.

## 2. Analyze the working tree

`git status` and `git diff`: modified, added and untracked files.

## 3. Read the commit conventions

```bash
git log --oneline -10
ls commitlint.config.* .commitlintrc* 2>/dev/null
```

A commitlint config decides the allowed types and the minimum subject length; read it when it exists. A
project `CLAUDE.md` (already in context) may set the commit language or scope rules — it wins.

## 4. Pick the files (only when nothing was staged)

Stage what belongs to the change: source, tests, migrations, configuration and documentation the change
needs. Leave out what does not: scratch notes, `REPORT-*`, `debug-*`, local plans, unrelated edits that
happen to be in the tree. Judge each file by what it contains, not by its folder — in some repositories
`.claude/`, `docs/` or `scripts/` *is* the product.

```bash
git add <file1> <file2> ...
```

By name only — never `git add -A` or `git add .`. Unsure whether a file belongs: leave it unstaged and list it.

## 5. Propose the title

`git diff --staged --stat`, then a title from the staged diff:

- `type(scope): subject` — type from the commitlint config, else `feat | fix | refactor | perf | test | docs | chore | ci | build`;
  scope = the area touched, optional.
- Subject in lowercase imperative, no trailing period, says what changes for the user or system, not which
  file was edited. About 72 characters at most.
- Title only: no body, no `Co-Authored-By`, no mention of AI.

## 6. Present and stop

Show the staged files, the files left out (each with the reason) and the proposed title. Do not commit — the
user confirms, adjusts or asks for changes.
