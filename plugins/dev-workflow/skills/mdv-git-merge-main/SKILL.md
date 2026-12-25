---
name: mdv-git-merge-main
description: Merge a finished branch into the default branch — through a merge or pull request by default (GitLab or GitHub, squashed, merged when the pipeline passes), or with --no-mr straight onto main as a fast-forward push. Afterwards it removes the branch's worktree and deletes the local and remote branch. Never tags, never force-pushes.
argument-hint: "[--no-mr] [větev]  (prázdné = aktuální větev, přes MR/PR)"
disable-model-invocation: true
---

# Merge a branch into main

Lands a finished branch on the default branch and cleans up after it. Two modes:

| Mode | How it lands | History on main |
|---|---|---|
| default | merge or pull request, squashed, merged once the pipeline passes | one commit = the request title |
| `--no-mr` | `git push origin <branch>:<main>`, fast-forward only | the branch's commits as they are |

The user typing this skill is the approval to merge. It is **not** approval to tag: in many projects a
tag deploys, so this skill never creates or pushes one — it only says which tag would come next if the
project's `CLAUDE.md` describes tagging.

## 1. Resolve what is being merged

`$ARGUMENTS`: `--no-mr` switches the mode; any other word is the branch. No branch → the current one.

```bash
BRANCH=${BRANCH:-$(git branch --show-current)}
MAIN_REPO=$(dirname "$(git rev-parse --path-format=absolute --git-common-dir)")
git -C "$MAIN_REPO" fetch origin --prune --quiet
MAIN=$(git -C "$MAIN_REPO" symbolic-ref --short refs/remotes/origin/HEAD | sed 's|^origin/||')
WT_PATH=$(git -C "$MAIN_REPO" worktree list --porcelain \
  | awk -v b="refs/heads/$BRANCH" '/^worktree /{p=$2} $0=="branch "b{print p}')
```

Use `WT_PATH`, never a variable named `path` (zsh ties it to `PATH`). Stop when:

- `BRANCH` is empty (detached HEAD) or equals `MAIN` — there is nothing to merge;
- the branch's worktree has uncommitted changes (`git -C "$WT_PATH" status --porcelain`) — show them, the
  user decides whether they belong in a commit first;
- the branch is already merged — go straight to step 5. Counting its commits is not enough: a squash merge leaves
  them outside main, and a re-run after the pipeline would rebase and open a second request. Use this check:

```bash
is_merged() {
  TIP=$(git -C "$MAIN_REPO" rev-parse "refs/heads/$BRANCH") || return 1
  # Fast-forward: the commits are on main.
  git -C "$MAIN_REPO" merge-base --is-ancestor "$TIP" "origin/$MAIN" && return 0
  # Squash: merging the branch into main changes nothing.
  [ "$(git -C "$MAIN_REPO" merge-tree --write-tree "origin/$MAIN" "$TIP" 2>/dev/null | head -1)" = \
    "$(git -C "$MAIN_REPO" rev-parse "origin/$MAIN^{tree}")" ] && return 0
  # Squash, and main has changed the same lines since: a merged request into main whose head is this very commit.
  case "$(git -C "$MAIN_REPO" remote get-url origin)" in
    *github.com*) (cd "$MAIN_REPO" && gh pr list --state merged --head "$BRANCH" --base "$MAIN" \
      --json headRefOid --jq '.[].headRefOid') ;;
    *) (cd "$MAIN_REPO" && glab api -X GET "projects/:id/merge_requests" -f state=merged \
      -f source_branch="$BRANCH" -f target_branch="$MAIN" | jq -r '.[].sha') ;;
  esac | grep -qx "$TIP"
}
is_merged && echo MERGED || echo NOT-MERGED
```

## 2. Check the commits

```bash
git -C "$MAIN_REPO" log --oneline "origin/$MAIN..$BRANCH"
```

Read the commit conventions (`commitlint.config.*`, the project `CLAUDE.md`). With `--no-mr` every commit
lands on main as it is, so each title must pass them; with a request only the request title has to.
A title that fails: stop and propose the fix (`git commit --amend` for the last one, a rebase for older
ones only with the user's go-ahead).

If the project's `CLAUDE.md` names a test or lint command and nothing in this session ran it on these
commits, run it now. A failure stops the merge.

## 3. Bring the branch up to date

```bash
git -C "$MAIN_REPO" merge-base --is-ancestor "origin/$MAIN" "$BRANCH" || echo behind
```

Behind → rebase the branch onto `origin/$MAIN` in its worktree (`git -C "$WT_PATH" rebase origin/$MAIN`;
no worktree → `git checkout` it first only if the main checkout is clean). A conflict: `git rebase
--abort`, list the conflicting files and stop — resolving them is the user's call. After a rebase, run the
tests again; a branch that was already pushed now needs `git push --force-with-lease origin $BRANCH` —
on the feature branch only, never on main.

## 4a. Default — through a merge or pull request

The host decides the tool: `gitlab` in `git remote get-url origin` → `glab`, `github.com` → `gh`.

Title: the single commit's title, or for several commits one Conventional Commits title for the whole
change (the highest type wins: any `feat` → `feat`). Check it against commitlint before creating the
request — a hook never sees a request title, CI does. Description: one or two sentences on what changes
and why, plus the attribution line the session asks for.

```bash
git push -u origin "$BRANCH"
# GitLab (description with -d; a file through -F does not arrive)
glab mr create --source-branch "$BRANCH" --target-branch "$MAIN" --title "$TITLE" -d "$BODY" \
  --squash-before-merge --remove-source-branch --yes
glab mr merge "$BRANCH" --squash --squash-message "$TITLE" --remove-source-branch \
  --sha "$(git rev-parse "$BRANCH")" --auto-merge --yes
# GitHub
gh pr create --base "$MAIN" --head "$BRANCH" --title "$TITLE" --body "$BODY"
gh pr merge "$BRANCH" --squash --subject "$TITLE" --delete-branch --match-head-commit "$(git rev-parse "$BRANCH")" --auto
```

`--sha` / `--match-head-commit` make sure only the commits checked in step 2 are merged. Auto-merge waits
for the pipeline; when the project has none, the merge happens at once.

- **Merged now** → step 5.
- **Waiting for the pipeline or a review** → report the request URL and stop; the cleanup runs when the
  user calls the skill again on the same branch (step 1 finds it merged).
- **Refused** (HTTP 429 / Cloudflare, no permission, protected branch) → do not retry in a loop. Give the
  request URL or the host's "new request" link and stop. Never fall back to `--no-mr` on your own.

## 4b. `--no-mr` — straight onto main

```bash
git -C "$MAIN_REPO" push origin "$BRANCH:$MAIN"
```

Fast-forward only: never `--force`, never `--force-with-lease` on main. Rejected as non-fast-forward →
someone pushed meanwhile: fetch, go back to step 3 once. Rejected because main is protected → stop and
offer the default mode; changing branch protection is not this skill's job.

## 5. Clean up

Only after the branch's changes are proven to be on `origin/$MAIN`: `git -C "$MAIN_REPO" fetch origin --prune --quiet`,
then the `is_merged` check of step 1 again.

`NOT-MERGED` → stop, delete nothing. Otherwise, in this order:

1. **Worktree** (when `WT_PATH` is set and is not `MAIN_REPO`). First list the ignored files that are not
   build output — `git -C "$WT_PATH" status --porcelain --ignored | grep '^!!'`, skipping `vendor/`,
   `node_modules/`, `bin/`, `obj/`, `var/`, `dist/`, caches. `git worktree remove` deletes them too, and
   git-ignored `docs/` or notes are often the only copy. Any left → show them and ask before removing.
   Then `git -C "$MAIN_REPO" worktree remove --force "$WT_PATH"`.
2. **Local branch**: `git -C "$MAIN_REPO" branch -D "$BRANCH"`. `-D`, because `-d` compares with the
   local main, which is usually behind and calls a merged branch unmerged — the check above is the proof.
3. **Remote branch**: if `git ls-remote --heads origin "$BRANCH"` still lists it (the request did not
   remove it, or `--no-mr` pushed it earlier), `git push origin --delete "$BRANCH"`.
4. **Local main**: when the main checkout is on `$MAIN` and `git status --porcelain` is empty,
   `git -C "$MAIN_REPO" merge --ff-only "origin/$MAIN"`. Dirty or on another branch → leave it; another
   session may be working there. Say so in the report.
5. **Manifest**: if `$MAIN_REPO/.claude/worktrees.json` has an active entry for this branch (made by
   `/mdv-worktree-new`), mark it `status: "removed"` with `removed_at` the same way `/mdv-worktree-remove`
   does (jq to a `.tmp` file, then `mv`).

## 6. Report

```
Merged:   <branch> → <main>  (<request URL> | fast-forward push, N commits)
On main:  <short sha> <title>
Cleaned:  worktree <path | none> · local branch deleted · remote branch <deleted | was not pushed>
Main checkout: <fast-forwarded | left alone: reason>
Next:     <the tag the project would release with, or "nothing deploys from main"> — not pushed
```

## Rules

- Merge only the branch the user named or is on; never several at once unless the user listed them.
- Never tag, never force-push main, never change branch protection, never merge a request someone else
  opened.
- Delete nothing until step 5 proved the changes are on `origin/$MAIN`.
- A failure stops the run with what was done and what was not — no retry loops, no switching modes.

## Examples

```
/mdv-git-merge-main                         # current branch through an MR/PR
/mdv-git-merge-main --no-mr                 # current branch straight onto main, then clean up
/mdv-git-merge-main --no-mr feat/foo        # a branch from another worktree
/mdv-git-merge-main feat/foo                # re-run after the pipeline: merged → only cleans up
```
