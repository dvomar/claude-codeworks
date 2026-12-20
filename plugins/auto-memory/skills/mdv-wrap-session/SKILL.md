---
name: mdv-wrap-session
description: End-of-session wrap-up. Reviews the live conversation for what is worth persisting and routes it — a shared convention or pitfall becomes a rule in .claude/rules/, anything personal or one-off becomes a memory — then updates .claude/knowledge/ for files changed this session, keeps the Obsidian vault (capabilities + open defects) current and keeps what loads into every session within budget, moving module detail out of CLAUDE.md into path-scoped rules. Run manually right before /clear or /exit.
disable-model-invocation: true
---

# Wrap Session

Captures everything worth persisting from the current session **before** you clear or exit.

Run this in the live session (not headless): it already has the full conversation in context and writes with normal interactive permissions — so it's smarter and cheaper than spawning headless agents on every exit.

**It does not ask.** Running it is the decision to save: every candidate that passes the routing rules below is written, and the final summary lists every file touched so anything unwanted can be reverted. Ask only when a candidate contradicts something the user decided themselves (a rule or memory written from their own words) and this session does not settle which one holds — then ask about that one item, in one question, after writing everything else.

## When to use

- Manually, at the end of a substantive session, right before `/clear` or `/exit`.
- Skip it for trivial sessions (a quick question, no decisions, no file edits) — there's nothing to capture.

## Four layers, four owners

Before you write anything, know which layer a fact belongs to. Writing the same fact into two layers guarantees they drift apart.

| Layer | Written for | Owns |
|---|---|---|
| **`CLAUDE.md`** | **everyone** — loaded every session, in git | what the project is, how to build and release it, rules that hold in every file. Nothing that holds for one module |
| **`.claude/rules/*.md`** | **anyone working here** — loaded every session | hand-written rules, conventions and pitfalls that hold for anyone working on this project |
| **auto-memory** (`~/.claude/projects/<proj>/memory/`) | **you, on this machine** — reloaded every session | personal and one-off: preferences, who/why behind the work, pointers to external systems |
| **`.claude/knowledge/*.md`** | **the agent writing code** | analyzer output: conventions, architecture, where things go |
| **Obsidian vault** (`<vault>/<Project>/`) | **humans** | what the system can do (`Sekce/`) and what's broken (`Nálezy/`) |

Two boundaries decide almost every candidate.

**Shared or personal?** A correction that would apply to a teammate doing the same task
is a rule — it goes in `.claude/rules/`, written for someone else. A correction
that is about you, this machine, or this one occasion is a memory. "Validators go in
`businessLayer/validators/`" is a rule. "Mirek prefers the summary in Czech" is a memory.
When a thing is genuinely both, write the rule and let memory hold nothing.

**Open defects live in the vault, not in memory.** Memory keeps at most a one-line pointer (`→ vault CM5-0XX`). A defect needs a body, evidence and acceptance criteria — memory is the wrong shape for that, and two copies of "is it fixed?" will disagree within a month.

## Process

Run the four passes in order. Any pass may be a no-op — that's fine, say so and move on.

**First, snapshot the dirty list.** Read `.claude/.knowledge-dirty.txt` (project root) once and keep the paths. Pass 2 clears the file, and Pass 3 needs the same list afterwards — reading it again there finds it empty.

### Pass 1 — Rules and memory (runs inline, in this session)

You already lived this conversation, so review it directly — don't delegate this to a subagent that would only re-read a transcript from disk.

1. The memory rules (types, what not to save, file format, the `MEMORY.md` index) are in your system prompt — follow them.
2. Read the existing `MEMORY.md` index in your auto-memory directory to avoid duplicates.
3. Review **this session's** conversation for candidates, and route each one:
   - **A convention, pitfall or working rule a teammate would need** → `.claude/rules/`.
     Change the specific rule that is now wrong rather than appending a conflicting one,
     and delete rules that no longer hold. One topic per file; a rule that only applies
     to some files gets `paths:` frontmatter so it does not cost context everywhere.
     Write it for the next person, not for yourself.
     **Never append module detail to `CLAUDE.md` or to a rule without `paths:`** — both load
     into every session. One paragraph at a time is how a `CLAUDE.md` reached 136,000
     characters (WatchDog, 2026-12-12) and a `development.md` 67,000 (cashmachine5be).
   - **feedback** — corrections the user gave ("don't…", "stop…") or approaches they
     validated. Shared → a rule. About you or this occasion → memory.
   - **project** — decisions, deadlines, who/why behind the work, not derivable from code or git → memory.
   - **user** — role, expertise, preferences revealed this session → memory.
   - **reference** — pointers to external systems (Linear, Slack, dashboards, URLs) → memory.
   - Skip anything ephemeral, code-derivable, or already in CLAUDE.md. Unsure whether a
     decision or fact is worth keeping: keep it as a memory — deleting one later is cheap,
     a lost decision is not.
   - **A candidate that is really an open defect ("X is broken", "Y is unfixed", "⚠️ OPEN…") is neither a rule nor a memory — hand it to Pass 3.** Memory may keep the mechanics (how it works, why it's tricky) plus a `→ vault CM5-0XX` pointer, but the defect's *status* belongs in exactly one place: the vault.
4. Write every candidate: rules into `.claude/rules/`, memories as a memory file plus its
   line in `MEMORY.md`. Update an existing file rather than adding a near-duplicate.
5. If there are none, say "Nothing worth persisting this session" and move on.
6. List in the final summary every rule and memory file you created, changed or deleted,
   one line each with what changed — that list is the user's review.

### Pass 2 — Knowledge (delegate to the knowledge-updater agent)

The dirty list at `.claude/.knowledge-dirty.txt` tracks source files edited this session (populated by the PostToolUse hook). Updating `.claude/knowledge/*.md` needs reading those files + the knowledge docs — keep that out of the main context by delegating.

1. Use the snapshot. If it is empty → "No files pending knowledge update" and skip this pass.
2. If it has entries, launch the **knowledge-updater** agent via the Agent tool with a self-contained prompt:

   > Use the knowledge-updater workflow. PROJECT_DIR is the current project root. Read the dirty list at `.claude/.knowledge-dirty.txt` (absolute paths, one per line). For each file, decide which `.claude/knowledge/*.md` doc it affects (architecture / backend / frontend / conventions / tech-stack) and make minimal surgical edits — never rewrite whole files, skip files with no architectural change. Clear the dirty list (`> .claude/.knowledge-dirty.txt`) ONLY if every needed edit succeeded or none were needed; on partial failure leave the failed paths. Report which docs you updated and how many files you skipped.

3. Check the summary against `git diff --stat .claude/knowledge/` and flag any edit the agent claims that is missing from the diff. Then relay it (which docs changed, what was skipped).

### Pass 3 — Obsidian vault (runs inline)

Keeps the project's Obsidian vault alive: the capability map (`Sekce/`) and the open-defect register (`Nálezy/`). The vault is built by `/mdv-obsidian-project-scope`.

**Gate — skip fast.** Vault root defaults to `~/Library/Mobile Documents/iCloud~md~obsidian/Documents`. If `<vault>/<ProjectName>/` doesn't exist → "No vault for this project" and skip. Most projects have no vault; don't create one here (that's `/mdv-obsidian-project-scope`'s job).

The vault is hand-curated and human-facing, so every edit is surgical and in the note's own voice, and the final summary names every note touched.

Three triggers, and **only** these three. Most sessions fire none of them — that's the expected outcome, not a failure.

#### Trigger 1 — did what the system can DO change?

Not "did code change" — code changes every session. **Did a capability appear, disappear, or change shape?** Concrete signals (check the dirty-list snapshot and the session's diff):

- a new key in the composition-root switch / feature registry (`EnabledDevices` & friends)
- a new API surface: hub, controller, route, exported command
- a new implementation of a capability interface (`IInvoiceService`, `ICashDeviceService*`, …)
- a project added to or removed from the build file
- a capability deleted or deliberately disabled

**Fixing a bug inside an existing capability is NOT this.** If the answer is "the system does the same things, just correctly now" → no `Sekce/` edit. Guard this hard: the vault's whole value is that it says *what*, not *how*. Implementation detail leaking in is how it dies.

When it does fire: make a **minimal surgical edit** to the affected `Sekce/` note, in that note's voice. Never rewrite a note wholesale.

#### Trigger 2 — did a known defect get closed?

Scan `Nálezy/` for notes with `status: open` whose subject was touched this session. For each one actually fixed:

- flip `status: open` → `status: done`
- add `fixed: <commit-sha>` (and the date) to the frontmatter
- tick the `Hotovo, když` checkboxes that are genuinely met — **not the ones that aren't.** A defect fixed in code but unverified on hardware is not done; say so in the note rather than ticking the box.
- update the row in `Nálezy/_Nálezy.md`
- move the note into `Nálezy/Vyřešené/` (create the folder with the first one). `Nálezy/` itself holds only unfinished findings; a note that is fixed in code but still unverified keeps `status: open` and stays where it is.

If the commit doesn't exist yet (wrap-session usually runs after committing, but not always), say so and use the branch name — don't invent a sha.

**This is the highest-value part of Pass 3.** It's what makes the vault a living register instead of a snapshot that rots. It's cheap, unambiguous, and nobody else will do it.

#### Trigger 3 — was a new defect discovered?

Bugs are mostly found *while working*, not during audits. Anything that surfaced this session and is a defect — "this returns BUSY every time", "this guard never fires", "the docs describe a module that doesn't exist" — gets a new note in `Nálezy/`, in the format below. It is the format `/mdv-obsidian-project-scope` defines:

- frontmatter: `id` (next free number — closed findings live in `Nálezy/Vyřešené/`, so count those too), `type` (bug/gap/drift), `severity` (by cost of failure, not effort), `status: open`, `area` (`[[Sekce note]]`), `evidence` (`file:line` — no evidence, no note), `source` (where it came from)
- body: **what's wrong → how it shows up in production → what to do about it → done when** (checkboxes)
- add a row to `Nálezy/_Nálezy.md`

A defect you can't reproduce or point at is a hunch. Write it as an open question in the note, not as a finding.

#### Finally

Validate the wikilinks with the checker that ships with `/mdv-obsidian-project-scope` — a broken `[[link]]` in a
fresh vault is invisible until someone clicks it. The checker from `/mdv-obsidian-project-scope` reads the project's
notes but resolves each link against the whole vault, so it does not report a link into another project's folder or
one written with a path (`[[Sekce/Note]]`), skips `[[...]]` inside code (log excerpts, JSON), resolves
`[[#Heading]]` against the note itself and checks that a linked heading exists:

```bash
python3 "${CLAUDE_SKILL_DIR}/../mdv-obsidian-project-scope/scripts/check_vault_links.py" "<vault>" "<Project>"
```

If the file from `/mdv-obsidian-project-scope` is not there (the skill is installed without it), skip the check
and say so in the summary.

The vault lives in iCloud, not git — there's nothing to commit and no history to roll back to, which is why the summary must name every note touched.

### Pass 4 — Context budget (runs inline)

What always loads — the global and project `CLAUDE.md` files, rules without `paths:`, the
`MEMORY.md` index — is paid for on every turn of every session. Measure it after the other
passes have written:

```bash
python3 "${CLAUDE_SKILL_DIR}/scripts/context_budget.py" report .
```

Within budget → one line in the summary, done. Over budget → fix what this project owns:

- **`CLAUDE.md` or a rule without `paths:` over 40,000 characters, or the total over 80,000**:
  move each section that holds for one part of the code into a rule under `.claude/rules/`
  with `paths:` naming those folders, word for word, and leave a one-line pointer in its place
  (`Fleet UI sections, kiosk detail: .claude/rules/fleet-ui.md`). It is a move, not a rewrite:
  copy the original to the scratchpad first, then prove nothing was lost:
  `context_budget.py verify-move <copy> CLAUDE.md .claude/rules/*.md`. Text that holds
  everywhere stays where it is; if that alone is over budget, say so — don't cut meaning.
- **The moved text must stay as shared as it was.** When `CLAUDE.md` is in git and the report
  says `.claude/rules/` is gitignored, replace `.claude/` in `.gitignore` with `.claude/*` and
  `!.claude/rules/`, so the rules are versioned and every clone and worktree gets them.
- **`MEMORY.md` past 25 KB or 200 lines** is cut off silently: shorten the index lines to their
  hook and merge memories that say the same thing.
- The global `~/.claude/CLAUDE.md` belongs to every project: report it, never split it here.

Leave the changes uncommitted, like everything else this skill writes, and name each file.

### Finish

**Worktrees.** Remove only a worktree this session created, and only when it is clean and its
branch is merged. A worktree from another session or another repository is never yours to
remove, even when it looks finished — list it in the summary instead.

Print the summary: one line per pass, then every file created, changed or deleted (rules, memories, knowledge docs, vault notes), then the one open question if there is one. Then tell the user:

> Done. Run `/clear` (or `/exit`) now to end the session.

A skill cannot trigger `/clear` itself — that's a CLI built-in — so the user runs it.

## Notes

- This skill replaces the old SessionEnd headless spawns. The hook now only logs token usage; all intelligence lives here.
- The four passes are independent — if one is a no-op, still run the others.
- Pass 3 needs a vault built by `/mdv-obsidian-project-scope` first — that skill creates the map, this one keeps it true.
