---
description: Remove a git worktree managed by `/mdv-worktree-new`. Performs safety checks for a dirty working tree and unmerged commits before destructive operations, and updates the manifest atomically.
argument-hint: "<TASK-ID> [--force] [--keep-branch] [--prune]"
disable-model-invocation: true
---

Remove a git worktree managed by `/mdv-worktree-new`. Performs safety checks (dirty working tree, unmerged commits) before destructive operations. Updates the manifest atomically.

## Input

`$ARGUMENTS`:

- **TASK_ID** — required (e.g., `CF-42`). If missing, ask the user.
- `--force` — bypass dirty / unmerged-commit checks. It counts only when the user typed it; never add it yourself.
- `--keep-branch` — do not delete the local branch
- `--prune` — fully delete the manifest entry (default: mark `status: "removed"`)

## Steps

### 1. Resolve main repo and manifest

```bash
MAIN_REPO=$(dirname "$(git rev-parse --path-format=absolute --git-common-dir)")
MANIFEST="$MAIN_REPO/.claude/worktrees.json"
```

If `$MANIFEST` does not exist, fail with: `No worktrees registered. Nothing to remove.`

### 2. Lookup entry

Find the entry where `task_id == TASK_ID` and `status` is `active` OR `init_failed`:

```bash
ENTRY=$(jq --arg id "$TASK_ID" \
  '.worktrees[] | select(.task_id == $id and (.status == "active" or .status == "init_failed"))' \
  "$MANIFEST")
```

If empty:

- If an entry exists with `status == "removed"`, tell the user it's already removed and offer `--prune` to delete the record entirely.
- Otherwise fail: `No active worktree for TASK_ID '<id>'. Run /mdv-worktree-list.`

Extract `path` into `WT_PATH` (never a shell variable named `path`: in zsh it is tied to `PATH`, and assigning it breaks every command after it), plus `branch` and `base_branch`.

### 3. Check the path and whether the branch is merged

```bash
PATH_EXISTS=$( [ -d "$WT_PATH" ] && echo 1 || echo 0 )

git -C "$MAIN_REPO" fetch origin "$base_branch" --quiet 2>/dev/null || true

if git -C "$MAIN_REPO" rev-parse --verify --quiet "origin/$base_branch" >/dev/null; then
  CMP="origin/$base_branch"
else
  CMP="$base_branch"
fi

# A squash merge leaves the branch's commits outside the base, so "ahead" alone calls
# every merged MR unmerged. Merged = merging the branch into the base changes nothing.
MERGED=0
[ "$(git -C "$MAIN_REPO" merge-tree --write-tree "$CMP" "$branch" 2>/dev/null | head -1)" = \
  "$(git -C "$MAIN_REPO" rev-parse "$CMP^{tree}")" ] && MERGED=1

# Once the base changes the same lines again, that check fails for a squashed branch too. The request still
# proves it: merged into the base, with this very commit as its head (a later commit is not covered).
if [ "$MERGED" -eq 0 ]; then
  case "$(git -C "$MAIN_REPO" remote get-url origin 2>/dev/null)" in
    *github.com*) (cd "$MAIN_REPO" && gh pr list --state merged --head "$branch" --base "$base_branch" \
      --json headRefOid --jq '.[].headRefOid') ;;
    *gitlab*) (cd "$MAIN_REPO" && glab api -X GET "projects/:id/merge_requests" -f state=merged \
      -f source_branch="$branch" -f target_branch="$base_branch" | jq -r '.[].sha') ;;
  esac 2>/dev/null | grep -qx "$(git -C "$MAIN_REPO" rev-parse "refs/heads/$branch")" && MERGED=1
fi
```

Steps 4 and 6 both use `CMP` and `MERGED`, so compute them even when step 4 is skipped.

If the path is gone, skip the safety checks (there is nothing to lose locally) and jump straight to step 5 — but still confirm with the user before deleting the branch.

### 4. Safety checks (skip if `--force` or path missing)

**Dirty working tree:**

```bash
# The files /mdv-worktree-new itself put there (overlay, copied env files, .claude
# symlinks into the main repo) are not work; counting them made --force routine.
SCAFFOLD='^\?\? (CLAUDE(\.local)?\.md|\.env(\.local|\.development)?|\.claude/.*)$'
DIRTY=$(git -C "$WT_PATH" status --porcelain | grep -vE "$SCAFFOLD" | wc -l | tr -d ' ')
if [ "$DIRTY" -gt 0 ]; then
  echo "Worktree has $DIRTY uncommitted change(s). Re-run with --force to discard them."
  exit 1
fi
```

**Unmerged commits:**

```bash
AHEAD=$(git -C "$MAIN_REPO" rev-list --count "$CMP..$branch" 2>/dev/null || echo 0)
if [ "$AHEAD" -gt 0 ] && [ "$MERGED" -eq 0 ]; then
  echo "Branch '$branch' has $AHEAD commit(s) not in $CMP. Re-run with --force to discard them."
  exit 1
fi
```

**Stash entries (informational, not blocking):**

```bash
STASH_COUNT=$(git -C "$WT_PATH" stash list 2>/dev/null | wc -l | tr -d ' ')
[ "$STASH_COUNT" -gt 0 ] && echo "Warning: $STASH_COUNT stash entries on this branch will be lost."
```

### 5. Remove worktree

If `$PATH_EXISTS == 1`:

```bash
# Step 4 already proved nothing but scaffolding is left (or the user typed --force),
# and git refuses an untracked overlay without --force.
git -C "$MAIN_REPO" worktree remove --force "$WT_PATH"
```

If `$PATH_EXISTS == 0`:

```bash
git -C "$MAIN_REPO" worktree prune
```

### 6. Delete branch (skip if `--keep-branch`)

```bash
if git -C "$MAIN_REPO" show-ref --verify --quiet "refs/heads/$branch"; then
  if [ -n "$FORCE" ] || [ "${MERGED:-0}" -eq 1 ]; then
    git -C "$MAIN_REPO" branch -D "$branch"
  else
    if ! git -C "$MAIN_REPO" branch -d "$branch" 2>/dev/null; then
      echo "Branch '$branch' is not fully merged. Re-run with --force to delete, or use --keep-branch to keep it."
      exit 1
    fi
  fi
fi
```

### 7. Update manifest (atomic)

If `--prune` (or the entry is already `status: "removed"`):

```bash
jq --arg id "$TASK_ID" '.worktrees |= map(select(.task_id != $id))' "$MANIFEST" > "$MANIFEST.tmp"
```

Otherwise mark removed:

```bash
NOW=$(date -u +%Y-%m-%dT%H:%M:%SZ)
jq --arg id "$TASK_ID" --arg now "$NOW" \
  '.worktrees |= map(if .task_id == $id then .status = "removed" | .removed_at = $now else . end)' \
  "$MANIFEST" > "$MANIFEST.tmp"
```

Then atomically:

```bash
mv "$MANIFEST.tmp" "$MANIFEST"
```

### 8. Print summary

```
Removed worktree:
  task:     {TASK_ID}
  branch:   {branch}  ({deleted | kept})
  path:     {path}    ({removed | already missing})
  manifest: {marked removed | pruned}
```

## Rules

- Never delete uncommitted work without `--force`.
- Never delete unmerged commits without `--force`.
- When a safety check fails, stop: show what would be lost (`git -C "$WT_PATH" status --short`, the unmerged commits) and let the user decide. The "Re-run with --force" messages are for the user, not an instruction to you.
- Manifest writes are atomic (`tmp` + `mv`).
- If the worktree path is already missing, run `git worktree prune` instead of `git worktree remove`.
- The main repo itself is never in the manifest, but defensively refuse to operate on `$MAIN_REPO` if somehow targeted.
- After a successful remove, the branch is deleted by default. Use `--keep-branch` to preserve it (e.g., for an in-flight PR that should stay reviewable).

## Examples

```
/mdv-worktree-remove CF-42                           # safe remove if clean
/mdv-worktree-remove CF-42 --force                   # discard uncommitted changes / unmerged commits
/mdv-worktree-remove CF-42 --keep-branch             # keep the branch (e.g., open PR)
/mdv-worktree-remove CF-42 --prune                   # remove + delete manifest entry entirely
/mdv-worktree-remove CF-42 --force --keep-branch     # combine flags
```
