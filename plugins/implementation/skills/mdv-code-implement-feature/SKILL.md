---
name: mdv-code-implement-feature
description: Complete feature implementation workflow. Orchestrator-led clarification, then spec-writer → task-planner → implementer (all on the opus alias), closed by a /mdv-code-review-feature gate.
argument-hint: "<popis feature nebo změny>"
---

# Feature Implementation Workflow

This skill orchestrates a high-quality feature implementation pipeline. The orchestrator (this main session) runs the **interactive clarification itself**, then delegates spec, planning, and implementation to specialized agents, and closes with a `/mdv-code-review-feature` gate.

## Models

All pipeline agents run on the top **Opus** tier (`model: opus`). `spec-writer`, `task-planner` and `implementer` run at `effort: high`: the architectural judgment in the spec/plan and the convention-correctness of the generated code are high-stakes — a spec/plan that misreads the project's conventions, or code that quietly violates them, produces subtly-wrong results. The `req-clarifier` scout only reads and proposes questions, so it runs at `medium`. `xhigh` costs markedly more time and tokens; raise an agent to it only after measuring a quality gain on a real feature. The `opus` alias auto-tracks the latest Opus, which keeps this template portable across projects; to freeze a specific version, replace `opus` with an exact model ID (e.g. `claude-opus-5-5`).

## Prerequisites

CLAUDE.md and `.claude/rules/*.md` are already in context — both load automatically at session start, so never spend a Read on them. They carry the hand-written rules. The generated detail lives in `.claude/knowledge/`, which the agents read on demand for the layers they touch. If `.claude/knowledge/` is missing or empty, run `/mdv-code-analyze-codebase` first — without it the agents work blind.

## When to Use

- Implement a new feature or functionality
- Make a significant code change that benefits from planning + review

## Pipeline

clarification (you, with the user) → `clarifications.md` → **spec-writer** → `task-spec.md` →
**task-planner** → `task-breakdown.md` → **implementer** (one call) → `/mdv-code-review-feature` gate →
cleanup. Each step reads the file the previous one wrote; that file is the contract between them.

**Agent names.** Installed from the marketplace, the agents live in the `implementation` plugin and are
named `implementation:req-clarifier`, `implementation:spec-writer`, `implementation:task-planner` and
`implementation:implementer`. Use the bare name when the agent list shows it, the prefixed one otherwise.

## Output Structure

```
.claude/tasks/[feature-name]/
├── clarifications.md   # written by the orchestrator from the Q&A
├── task-spec.md        # from spec-writer
└── task-breakdown.md   # from task-planner (TOC + full breakdown in one file)
```

Self-reviews are performed inline by each agent (no separate review files). The real review is the `/mdv-code-review-feature` gate on the files the implementer changed. The orchestrator removes the folder after review passes.

## Quality Gates

### Gate 1: Requirements (orchestrator + req-clarifier scout)
- Context loaded, similar code identified
- All questions answered, user confirms understanding

### Gate 2: Specification (spec-writer)
- Completeness, convention compliance and feasibility, checked while writing (its quality bar)

### Gate 3: Planning (task-planner)
- Dependencies identified · each sub-task decision-free (exact names, signatures, `path:line` reference, error behavior) · verification checklists included

### Gate 4: Implementation (implementer)
- Per sub-task: correctness + conventions + KISS self-check, build passes

### Gate 5: Review (/mdv-code-review-feature)
- Independent review of the files the implementer changed — separate from the author who wrote them

## Best Practices

1. **Be thorough in clarification** — sharp requirements save time later.
2. **Trust the dependency order** — the implementer executes sub-tasks in sequence.
3. **Don't skip the /mdv-code-review-feature gate** — it's the independent review.

### Scaling down

A shortcut is allowed only where you produce the file the next step reads yourself:

- **Requirements already unambiguous** (the user gave acceptance criteria, or the change is small and fully
  specified): skip the questions, write `clarifications.md` from the request, continue at spec-writer.
- **A spec already exists** (a document the user points at): save it as `task-spec.md`, continue at task-planner.
- **A bug, not a feature**: use `/mdv-debug-root-cause` instead — this pipeline builds new capability.

Never skip the review gate.

## Integration with Other Skills

- **After**: `/mdv-code-optimize` for performance optimization.
- **Before**: `/mdv-code-analyze-codebase` if conventions are missing.

## Execution (BLOCKING — do not just describe the workflow)

When `/mdv-code-implement-feature [description]` is invoked, you (the orchestrator) MUST run this pipeline. Do NOT summarize and stop — execute it.

1. Derive a kebab-case `[feature-name]` from the description and create `.claude/tasks/[feature-name]/`.
2. **CLARIFY — you do this yourself, NOT a subagent:**
   - a. *(Optional)* Call `Agent` with `subagent_type: "req-clarifier"`, passing the feature description, to get a context + proposed-questions packet. This keeps heavy codebase search out of your context. It returns a packet — it does NOT talk to the user.
   - b. Ask the user the clarifying questions via `AskUserQuestion`. Run 1-3 rounds until requirements are clear, then confirm the summary.
   - c. Write the confirmed requirements to `clarifications.md`.
   - Do NOT expect a subagent to run interactive Q&A — subagents run to completion and cannot pause for the user.
3. Call `Agent` with `subagent_type: "spec-writer"`, pointing at `clarifications.md`. Wait for `task-spec.md`.
4. Call `Agent` with `subagent_type: "task-planner"`, pointing at `task-spec.md`. Wait for `task-breakdown.md`. If its report lists open questions, put them to the user, record the answers in `clarifications.md` and re-run the planner before going on.
5. Record a baseline first: `git status --porcelain --untracked-files=all` and one test run. It is how you later tell the implementer's changes from the user's own work, and new failures from ones that were already red. Then call `Agent` with `subagent_type: "implementer"` **ONCE**, passing the breakdown file. It loops through ALL sub-tasks in order in a single context and returns when every sub-task is `[x]` and the build passes, or earlier with a blocker it could not fix. (For an unusually large breakdown — more than ~8 sub-tasks — you may split into sequential batches, but NEVER run sub-tasks in parallel: later ones depend on earlier ones.)
6. **REVIEW gate:** the changed files are the entries `git status --porcelain --untracked-files=all` shows now but not in the baseline, minus `.claude/tasks/`; a file that was already dirty counts only if the implementer's report names it. Re-run the build and tests yourself — the report is a claim, the working tree is the evidence. Run the `/mdv-code-review-feature` skill on those files. Address findings and any blocker (re-invoke `implementer` or fix those files directly) until the review is clean and nothing is red that was green in the baseline. Stop and ask the user when a blocker or finding needs a decision that `clarifications.md` and the code don't settle, or a new test failure has a cause you can't explain; otherwise keep going.
7. **CLEANUP:** report a short summary of what was implemented, then ask the user whether to delete `.claude/tasks/[feature-name]/` (default: delete). You own this step — the implementer does not delete scaffolding.

Scale down only as described under *Scaling down*; otherwise run the full pipeline.

## Example Usage

```
User: /mdv-code-implement-feature Add product category management with CRUD operations
Assistant:
[Optionally calls req-clarifier scout → context + proposed questions]
[Asks the user via AskUserQuestion — scope, fields, validation, UI — 1-3 rounds, confirms]
[Writes clarifications.md]
[Calls spec-writer → task-spec.md]
[Calls task-planner → task-breakdown.md with 6 sub-tasks]
[Calls implementer ONCE → loops all 6 sub-tasks, each built + self-checked]
[Runs /mdv-code-review-feature on the changed files → addresses findings]
[Reports completion and asks whether to delete .claude/tasks/product-category-management/]
```
