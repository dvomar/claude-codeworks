---
name: mdv-code-review-feature
description: '3-pass review of files by path against this project''s own conventions — naming, placement, patterns, quality — using .claude/knowledge/. Advisory, terminal output. For correctness bugs in a diff, branch, PR or path use the built-in /code-review; for an open MR or PR with draft comments, /mdv-review-pr.'
argument-hint: "<cesta> [další-cesta ...]"
---

# Code Review (by path)

Performs a thorough 3-pass review of the file(s) you point it at and outputs findings directly in the terminal.

Unlike the built-in `/code-review` (which reviews the current git diff, and can `--fix` / `--comment` / run an `ultra` cloud pass), this skill reviews **whole files at an arbitrary path** — useful for auditing existing code that isn't part of a pending change.

## Usage

```
/mdv-code-review-feature <path> [path2 ...]
```

Examples:
```
/mdv-code-review-feature src/services/OrderService.cs
/mdv-code-review-feature src/services/UserService.cs src/api/UserEndpoint.cs
```

## Instructions

### Step 1: Load code and context

1. Resolve the target path(s). If a directory or long list is given and there are more than ~10 source files, do NOT read the whole tree into your own context: split it into batches of ~10 and give each batch to its own `general-purpose` subagent, passing it Steps 1–4 and the finding format below. When a subagent reports back, open the `file:line` of each of its Critical and Warning findings before you accept it, then merge every batch into one findings list and one summary.
2. Read all target files using the Read tool.
3. CLAUDE.md and `.claude/rules/*.md` are already in context — both load automatically at session start, so never spend a Read on them. For the generated detail behind them, read the target's layer from `.claude/knowledge/` — `conventions.md` plus `backend.md` for server code, `frontend.md` for client code, `architecture.md` when file placement is in question. Read only what's relevant to the target, not all five.
4. For each target file, use Glob to find **similar existing files** in the same folder/layer. Read 2-3 of them — comparison with established code is the most reliable way to spot inconsistencies.

### Step 2: Pass 1 — Conventions and style

Check against the conventions from CLAUDE.md, `.claude/rules/` and `.claude/knowledge/`:

- Naming (files, types, methods, fields, variables) — consistent with conventions?
- File placement — correct location per the project's structure?
- One type per file (if that's the project's rule) — no unexpected nested types?
- Code structure — member order, import/using order
- Dependency registration / wiring — follows the project convention?
- Formatting — matches the enforced style?

### Step 3: Pass 2 — Design and patterns

- Dependency injection / object construction — correct usage and lifetimes?
- Service / data-access / validation patterns — match how similar code in the same layer does it?
- Layering — does the code respect the project's layer boundaries (no layer reaching past its neighbors, no logic living where the project's structure says it shouldn't)?
- Async / concurrency — correct usage, no blocking calls, cancellation propagated where the project expects it?
- Error handling — uses the project's exception types and conventions correctly?
- **Comparison with similar existing code** — does the reviewed code follow the same patterns as established code in the same layer?

### Step 4: Pass 3 — Quality and correctness

- Logic correctness — edge cases, off-by-one, null/empty handling?
- Performance — N+1 queries, unnecessary iterations, missing caching. Label these as hypotheses — static review can't measure.
- Security — obvious input-handling, injection, or auth-check problems. This is a LIGHT pass; for a real security review use the `security-audit` skill.
- Code smells — long methods, too many parameters, deep nesting, magic values?
- DRY — duplicate code that should be extracted (but don't force premature abstraction)?
- Readability — understandable without extra context?
- Tests — do they exist, cover critical paths, follow the project's test conventions?
- Migrations and schema changes — when the files include one: does it lose or rewrite existing data, lock a
  large table (a NOT NULL column without a default, a type change, an index built without the engine's
  online option), rename or drop in one step what running code still uses, or have no way back?

### Step 5: Output findings

Format each finding as:

```
### [C1] filename:line — Brief description
**Pass**: 1 (Conventions) | 2 (Patterns) | 3 (Quality)
**Severity**: CRITICAL | WARNING | SUGGESTION
**Confidence**: High | Medium | Low — for correctness/perf/security claims, state what would confirm it
**Problem:** What is wrong and why.
**How it fails:** the input, call or test that shows it — required for CRITICAL
**Fix:**
<concrete fix or code example>
```

Use IDs: `C` = critical, `W` = warning, `S` = suggestion. Number sequentially (C1, C2, W1, W2, S1...).

After all findings, add:

```
## Positive findings
- <what is well done>
- <which patterns are correctly followed>

## Summary

| Severity   | Count |
|------------|-------|
| Critical   | X     |
| Warning    | X     |
| Suggestion | X     |

**Verdict:** APPROVE | APPROVE WITH COMMENTS | CHANGES REQUESTED
```

## Rules

- **Be specific** — every finding must include filename, line, and a concrete fix
- **Compare with existing code** — if a pattern is established, reference the file where it's done correctly
- **State confidence** — for correctness, performance, and security claims, give a confidence level and what would confirm it; don't present a guess as a fact
- **Don't nitpick** — ignore minor stylistic issues that don't conflict with conventions or that a linter/formatter already catches
- **Positive feedback** — always highlight what is well done
- **No file generation** — output everything directly in the terminal
- **Be constructive** — explain *why* something is a problem, not just *that* it is
- **Severity matters** — clearly distinguish blocking issues from nice-to-haves
