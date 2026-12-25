---
name: mdv-git-clean-branches
description: Clean the current repository of branches that are already on the default branch but were left behind locally or in origin, squash merges included. Lists them with the proof, deletes only after one confirmation, and leaves other people's branches alone unless called with --all.
argument-hint: "[--all]  (--all = i cizí větve v origin)"
disable-model-invocation: true
---

# Clean up merged branches

Works on the repository of the current directory, GitLab or GitHub. The script decides what is merged and does the
deleting; your part is to show the user the plan, get one confirmation and report. Never delete a branch with your own
git commands, not even one the script refused.

Script: `${CLAUDE_SKILL_DIR}/scripts/clean_branches.py` (Python 3.9+, standard library; on Windows the command may be
`python` instead of `python3`). It needs git 2.38+ and a signed-in `glab` or `gh`.

## 1. Scan

```bash
python3 "${CLAUDE_SKILL_DIR}/scripts/clean_branches.py" scan $ARGUMENTS
```

It fetches with `--prune` and sorts every local and origin branch into four groups:

| Group | Meaning |
|---|---|
| `DELETE` | the content is on the default branch, nothing would be lost |
| `DECIDE` | something is unclear; the reason is on the line |
| `OTHERS` | merged, but somebody else's branch in origin; `--all` moves these to `DELETE` |
| `KEEP` | long-lived, protected, with an open request, or not merged |

A branch is merged when one of these holds: its commits are on the default branch; merging it there would change
nothing; its merge request into the default branch is merged and it has no commit beyond that request.

`WARNING merge requests unavailable` → say so and name the cause. Squash merges are then recognised only in part and no
origin branch is offered. Signing in (`glab auth login`, `gh auth login`) is up to the user.

## 2. Show the plan and ask once

In the user's language: a table of `DELETE` (branch, where it is, why it counts as merged), then `DECIDE` with what is
unclear about each. `OTHERS` and `KEEP` only as counts, plus the open requests; the full list when the user asks. Say
which worktrees go away and whether the main checkout switches to the default branch.

Then ask for one confirmation of the whole `DELETE` group. A `DECIDE` branch needs the user to name it. Look at its
commits first (`git log --oneline origin/<default>..<branch>`) and say what would be lost.

Both groups empty → say the repository is clean and stop.

## 3. Delete what was approved

```bash
python3 "${CLAUDE_SKILL_DIR}/scripts/clean_branches.py" delete [--all] 'feat/one@1a2b3c4d5e' 'fix/two@6f7a8b9c0d'
```

Pass the commit from the scan with every name; when local and origin differ, pass the name twice, once per commit. The
script scans again and refuses a branch that moved meanwhile. It deletes the origin branch, a clean worktree and the
local branch, and it refuses a worktree with uncommitted changes or with ignored files a build would not recreate: the
user has to save those first.

A `FAILED` line is reported, not worked around: no `git push --force`, no `git worktree remove --force`, no change of
branch protection.

## 4. Report

What was deleted, with the commit of each branch: `git branch <name> <commit>` brings it back until git's garbage
collection removes the commit. Then what failed and why, and what is left for the user to decide.
