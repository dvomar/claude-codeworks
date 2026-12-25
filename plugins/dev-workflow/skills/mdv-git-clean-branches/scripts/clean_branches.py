#!/usr/bin/env python3
"""Find the branches whose content is already on the default branch, and delete the approved ones.

    clean_branches.py scan [--all]
    clean_branches.py delete [--all] NAME@SHA [NAME@SHA ...]

`scan` changes nothing but the remote-tracking refs (it fetches with --prune). `delete` scans again and removes a
branch only while it still points at the approved commit.

`git branch --merged` alone misses every squash merge, so a branch counts as merged on any of three proofs:
its commits are on the default branch; merging it there would change nothing; or its merge/pull request into the
default branch is merged and the branch has no commit beyond it.
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path
from urllib.parse import quote, urlparse

LONG_LIVED = {"main", "master", "devel", "develop", "development", "dev", "test", "testing", "staging", "stage",
              "production", "prod", "next", "gh-pages"}
LONG_LIVED_PREFIXES = ("release/", "releases/", "support/")

# Ignored files a build recreates. Anything else ignored (notes, .env, local docs) may be the only copy.
REBUILT_DIRS = {"node_modules", "vendor", "bin", "obj", "var", "dist", "build", "out", "target", "coverage", ".next",
                ".nuxt", ".turbo", ".cache", ".composer-cache", "__pycache__", ".pytest_cache", ".venv", "venv",
                ".gradle", ".vs", ".idea", "TestResults"}
REBUILT_FILES = {".DS_Store", "Thumbs.db", "next-env.d.ts", ".phpunit.result.cache"}

DELETE, DECIDE, OTHERS, KEEP = "delete", "decide", "others", "keep"


class Failure(Exception):
    pass


def run(*command: str, cwd: str | None = None) -> subprocess.CompletedProcess:
    try:
        return subprocess.run(command, cwd=cwd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    except FileNotFoundError as error:
        return subprocess.CompletedProcess(command, 127, "", str(error))


def git(*arguments: str, cwd: str | None = None) -> str:
    result = run("git", *arguments, cwd=cwd)
    if result.returncode != 0:
        raise Failure(f"git {' '.join(arguments)}: {result.stderr.strip()}")
    # Only the line end: a leading space and a trailing tab are data in `status` and `for-each-ref`.
    return result.stdout.rstrip("\r\n")


def git_succeeds(*arguments: str) -> bool:
    return run("git", *arguments).returncode == 0


# --- the forge ------------------------------------------------------------------------------------------------------


class Forge:
    """What GitLab or GitHub knows: requests, protected branches and who is asking."""

    def __init__(self) -> None:
        self.requests: list[dict] = []
        self.protected: set[str] = set()
        self.username = ""
        self.emails: set[str] = set()
        self.problem = ""


def json_lines(text: str) -> list[dict]:
    return [json.loads(line) for line in text.splitlines() if line.strip()]


def ask(*command: str) -> str:
    result = run(*command)
    if result.returncode != 0:
        raise Failure((result.stderr or result.stdout).strip().splitlines()[0] if (result.stderr or result.stdout).strip()
                      else f"{command[0]} failed")
    return result.stdout


def remote_location(url: str) -> tuple[str, str]:
    """Host and project path of an https, ssh:// or git@host:path remote."""
    if "://" in url:
        parsed = urlparse(url)
        host, path = parsed.hostname or "", parsed.path
    else:
        host, _, path = url.partition(":")
        host = host.rpartition("@")[2]
    return host, path.strip("/").removesuffix(".git")


def load_gitlab(forge: Forge, host: str, project: str) -> None:
    base = f"projects/{quote(project, safe='')}"
    api = ("glab", "api", "--hostname", host)
    pages = ("--paginate", "--output", "ndjson")
    user = json.loads(ask(*api, "user"))
    forge.username = user["username"]
    forge.emails |= {user.get("email") or "", user.get("commit_email") or ""}
    for request in json_lines(ask(*api, f"{base}/merge_requests?state=all&per_page=100", *pages)):
        if request["source_project_id"] == request["target_project_id"]:
            forge.requests.append({"id": f"!{request['iid']}", "state": request["state"], "sha": request["sha"],
                                   "source": request["source_branch"], "target": request["target_branch"],
                                   "author": request["author"]["username"]})
    for branch in json_lines(ask(*api, f"{base}/repository/branches?per_page=100", *pages)):
        if branch["protected"]:
            forge.protected.add(branch["name"])


def load_github(forge: Forge, project: str) -> None:
    forge.username = json.loads(ask("gh", "api", "user"))["login"]
    fields = "number,state,headRefName,headRefOid,baseRefName,author,isCrossRepository"
    for request in json.loads(ask("gh", "pr", "list", "--repo", project, "--state", "all", "--limit", "5000",
                                  "--json", fields)):
        if not request["isCrossRepository"]:
            state = "opened" if request["state"] == "OPEN" else request["state"].lower()
            forge.requests.append({"id": f"#{request['number']}", "state": state, "sha": request["headRefOid"],
                                   "source": request["headRefName"], "target": request["baseRefName"],
                                   "author": (request["author"] or {}).get("login", "")})
    names = ask("gh", "api", "--paginate", f"repos/{project}/branches?protected=true&per_page=100", "--jq", ".[].name")
    forge.protected |= set(names.split())


def load_forge() -> Forge:
    forge = Forge()
    forge.emails.add(run("git", "config", "user.email").stdout.strip())
    host, project = remote_location(git("remote", "get-url", "origin"))
    try:
        if host == "github.com":
            load_github(forge, project)
        elif "gitlab" in host:
            load_gitlab(forge, host, project)
        else:
            forge.problem = f"no merge requests known for the host '{host}'"
    except (Failure, KeyError, ValueError) as error:
        forge.problem = str(error) or type(error).__name__
    forge.emails.discard("")
    return forge


# --- the repository -------------------------------------------------------------------------------------------------


class Repository:
    def __init__(self, forge: Forge) -> None:
        self.forge = forge
        self.default = git("symbolic-ref", "--short", "refs/remotes/origin/HEAD").removeprefix("origin/")
        self.base = f"refs/remotes/origin/{self.default}"
        self.base_tree = git("rev-parse", f"{self.base}^{{tree}}")
        self.mainline = set(git("rev-list", "--first-parent", self.base).split())
        self.local: dict[str, str] = {}
        self.gone: set[str] = set()
        for line in git("for-each-ref", "--format=%(refname:lstrip=2)%09%(objectname)%09%(upstream:track)",
                        "refs/heads").splitlines():
            name, sha, track = line.split("\t")
            self.local[name] = sha
            if track == "[gone]":
                self.gone.add(name)
        self.remote: dict[str, str] = {}
        self.remote_email: dict[str, str] = {}
        self.remote_author: dict[str, str] = {}
        for line in git("for-each-ref", "--format=%(refname:lstrip=3)%09%(objectname)%09%(authoremail:trim)%09%(authorname)",
                        "refs/remotes/origin").splitlines():
            name, sha, email, author = line.split("\t", 3)
            if name != "HEAD":
                self.remote[name] = sha
                self.remote_email[name] = email
                self.remote_author[name] = author
        self.worktrees = self.read_worktrees()

    @staticmethod
    def read_worktrees() -> dict[str, dict]:
        """Branch -> its worktree. The first worktree git lists is always the main one."""
        found: dict[str, dict] = {}
        for index, block in enumerate(git("worktree", "list", "--porcelain").split("\n\n")):
            entry: dict = {"main": index == 0, "locked": False, "path": "", "branch": ""}
            for line in block.splitlines():
                key, _, value = line.partition(" ")
                if key == "worktree":
                    entry["path"] = value
                elif key == "branch":
                    entry["branch"] = value.removeprefix("refs/heads/")
                elif key == "locked":
                    entry["locked"] = True
            if entry["branch"]:
                found[entry["branch"]] = entry
        return found

    def proof(self, name: str, sha: str) -> str:
        """Why the commit's content is on the default branch, or an empty string."""
        requests = [r for r in self.forge.requests
                    if r["source"] == name and r["state"] == "merged" and r["target"] == self.default]
        for request in requests:
            if request["sha"] == sha:
                return f"{request['id']} merged"
        if git_succeeds("merge-base", "--is-ancestor", sha, self.base):
            return f"commits are on {self.default}"
        merged = run("git", "merge-tree", "--write-tree", self.base, sha)
        if merged.returncode == 0 and merged.stdout.split("\n")[0] == self.base_tree:
            return f"merging it would not change {self.default}"
        for request in requests:
            if request["sha"] and git_succeeds("merge-base", "--is-ancestor", sha, request["sha"]):
                return f"{request['id']} merged, with later commits"
        return ""

    def never_committed_to(self, name: str, sha: str) -> bool:
        """A branch just created from the default branch looks merged, and may be somebody's next task."""
        if sha not in self.mainline or any(r["source"] == name and r["state"] == "merged" for r in self.forge.requests):
            return False
        if name not in self.local:
            return True
        reflog = run("git", "reflog", "show", "--format=%gs", f"refs/heads/{name}").stdout
        return not any(entry.startswith(("commit", "rebase", "cherry-pick")) for entry in reflog.splitlines())

    def is_mine(self, name: str) -> bool:
        authors = [r["author"] for r in self.forge.requests if r["source"] == name]
        if authors and self.forge.username:
            return self.forge.username in authors
        return self.remote_email[name] in self.forge.emails

    def worktree_obstacle(self, worktree: dict) -> str:
        path = worktree["path"]
        if worktree["locked"]:
            return f"worktree {path} is locked"
        if not Path(path).is_dir():
            return ""
        if not worktree["main"] and Path.cwd().resolve().is_relative_to(Path(path).resolve()):
            return f"this session runs in its worktree {path}"
        status = git("status", "--porcelain", "--ignored", "-z", cwd=path).split("\0")
        changed, ignored, skip = [], [], False
        for entry in status:
            if skip or not entry:
                skip = False
                continue
            # A rename is followed by a second entry holding the old name.
            skip = entry[0] in "RC"
            code, file = entry[:2], entry[3:]
            parts = file.rstrip("/").split("/")
            if code == "!!":
                if not (REBUILT_DIRS & set(parts) or parts[-1] in REBUILT_FILES):
                    ignored.append(file)
            elif not (code == "??" and (worktree["main"] or parts[-1] in REBUILT_FILES)):
                changed.append(file)
        if changed:
            return f"uncommitted in {path}: {', '.join(changed[:5])}{' …' if len(changed) > 5 else ''}"
        # The main checkout stays on disk, only its branch changes, so its ignored files are safe.
        if ignored and not worktree["main"]:
            return f"ignored files only in {path}: {', '.join(ignored[:5])}{' …' if len(ignored) > 5 else ''}"
        return ""


def judge(repository: Repository, name: str, everyone: bool) -> dict:
    forge = repository.forge
    local, remote = repository.local.get(name), repository.remote.get(name)
    verdict = {"name": name, "local": local, "remote": remote, "blocked": False,
               "worktree": repository.worktrees.get(name)}

    def result(group: str, reason: str, blocked: bool = False) -> dict:
        return {**verdict, "group": group, "reason": reason, "blocked": blocked}

    if name == repository.default or name in LONG_LIVED or name.startswith(LONG_LIVED_PREFIXES):
        return result(KEEP, "long-lived branch")
    if name in forge.protected:
        return result(KEEP, "protected branch")
    for request in forge.requests:
        if request["state"] in ("opened", "locked") and name in (request["source"], request["target"]):
            return result(KEEP, f"open request {request['id']}")

    tips = [sha for sha in dict.fromkeys((local, remote)) if sha]
    proofs = {sha: repository.proof(name, sha) for sha in tips}
    if not any(proofs.values()):
        merged = next((r["id"] for r in forge.requests if r["source"] == name and r["state"] == "merged"), "")
        if merged:
            return result(DECIDE, f"{merged} is merged, but the branch points at another commit")
        if name in repository.gone:
            return result(DECIDE, "deleted in origin, but nothing proves it was merged")
        return result(KEEP, "not merged")
    if not all(proofs.values()):
        unproven = "local" if not proofs.get(local or "", "x") else "origin"
        return result(DECIDE, f"the {unproven} side has commits that are not on {repository.default}")

    reason = proofs[tips[0]]
    if any(repository.never_committed_to(name, sha) for sha in tips):
        return result(DECIDE, "has no commit of its own, it is a new branch or a bookmark")
    if verdict["worktree"]:
        obstacle = repository.worktree_obstacle(verdict["worktree"])
        if obstacle:
            return result(DECIDE, f"{reason}; {obstacle}", blocked=True)
    if remote and forge.problem:
        return result(DECIDE, f"{reason}; open requests and protection could not be checked")
    if remote and not everyone and not repository.is_mine(name):
        return result(OTHERS, f"{reason}; by {repository.remote_author[name]}")
    return result(DELETE, reason)


def scan(everyone: bool) -> tuple[Repository, list[dict]]:
    git("fetch", "--prune", "--quiet", "origin")
    # The recorded default branch goes stale when the project renames it.
    git("remote", "set-head", "origin", "--auto")
    repository = Repository(load_forge())
    names = sorted(set(repository.local) | set(repository.remote))
    return repository, [judge(repository, name, everyone) for name in names]


# --- commands -------------------------------------------------------------------------------------------------------


def describe(verdict: dict) -> str:
    places = [f"{place} {verdict[place][:10]}" for place in ("local", "remote") if verdict[place]]
    if verdict["worktree"] and not verdict["worktree"]["main"]:
        places.append(f"worktree {verdict['worktree']['path']}")
    elif verdict["worktree"]:
        places.append("checked out")
    return f"  {verdict['name']} | {' + '.join(places)} | {verdict['reason']}"


def command_scan(everyone: bool) -> int:
    repository, verdicts = scan(everyone)
    print(f"default branch: {repository.default}")
    if repository.forge.problem:
        print(f"WARNING merge requests unavailable: {repository.forge.problem}")
    titles = {DELETE: "DELETE - merged", DECIDE: "DECIDE - needs the user", OTHERS: "OTHERS - merged, by somebody else",
              KEEP: "KEEP"}
    for group, title in titles.items():
        members = [verdict for verdict in verdicts if verdict["group"] == group]
        print(f"\n{title} ({len(members)})")
        for verdict in members:
            print(describe(verdict))
    return 0


def leave_branch(repository: Repository, worktree: dict) -> None:
    """Take the branch out of its worktree: the main checkout moves to the default branch, a linked one is removed."""
    path = worktree["path"]
    if worktree["main"]:
        git("switch", repository.default, cwd=path)
        git("merge", "--ff-only", "--quiet", repository.base, cwd=path)
    elif Path(path).is_dir():
        # --force only because of build output; scan refused the worktree if anything else was in it.
        git("worktree", "remove", "--force", path)
    else:
        git("worktree", "prune")


def delete_branch(repository: Repository, verdict: dict, approved: set[str], done: list[str]) -> None:
    """Adds to `done` as it goes, so a failure half way still says what is already gone."""
    name = verdict["name"]
    local, remote = verdict["local"], verdict["remote"]
    if remote and any(remote.startswith(sha) for sha in approved):
        # The lease makes the server refuse when somebody pushed since the scan.
        git("push", "--quiet", f"--force-with-lease=refs/heads/{name}:{remote}", "origin", f":refs/heads/{name}")
        done.append("origin")
    if local and any(local.startswith(sha) for sha in approved):
        if verdict["worktree"]:
            leave_branch(repository, verdict["worktree"])
            done.append("main checkout switched" if verdict["worktree"]["main"] else "worktree")
        if git("rev-parse", f"refs/heads/{name}") != local:
            raise Failure("the local branch moved since the scan")
        # -D: git's own -d compares with the upstream or HEAD and calls a squash merge unmerged.
        git("branch", "-D", "--quiet", name)
        done.append("local")


def command_delete(everyone: bool, targets: list[str]) -> int:
    approved: dict[str, set[str]] = {}
    for target in targets:
        name, separator, sha = target.rpartition("@")
        if not separator or not name or len(sha) < 7:
            raise Failure(f"'{target}' is not NAME@SHA with at least 7 characters of the commit")
        approved.setdefault(name, set()).add(sha)

    repository, verdicts = scan(everyone)
    by_name = {verdict["name"]: verdict for verdict in verdicts}
    failures = 0
    for name, shas in approved.items():
        verdict = by_name.get(name)
        done: list[str] = []
        try:
            if verdict is None:
                raise Failure("no such branch any more")
            if verdict["group"] in (KEEP, OTHERS) or verdict["blocked"]:
                raise Failure(f"refused: {verdict['reason']}")
            delete_branch(repository, verdict, shas, done)
            if not done:
                raise Failure("it points at another commit than the approved one")
            commits = dict.fromkeys(sha for sha in (verdict["local"], verdict["remote"])
                                    if sha and any(sha.startswith(short) for short in shas))
            print(f"deleted {name} ({', '.join(done)}) | restore: "
                  + " or ".join(f"git branch {name} {sha}" for sha in commits))
        except Failure as failure:
            failures += 1
            print(f"FAILED {name}: {failure}" + (f" | already deleted: {', '.join(done)}" if done else ""))
    return 1 if failures else 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Delete branches that are already on the default branch.")
    commands = parser.add_subparsers(dest="command", required=True)
    for command in ("scan", "delete"):
        subparser = commands.add_parser(command)
        subparser.add_argument("--all", action="store_true", help="also other people's branches in origin")
        if command == "delete":
            subparser.add_argument("targets", nargs="+", metavar="NAME@SHA")
    arguments = parser.parse_args()
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8")
    try:
        if arguments.command == "scan":
            return command_scan(arguments.all)
        return command_delete(arguments.all, arguments.targets)
    except Failure as failure:
        print(f"ERROR {failure}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
