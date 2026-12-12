#!/usr/bin/env python3
"""Measure what Claude Code loads into every session of a project, and prove a move lost nothing.

Why this exists: a project's CLAUDE.md grew to 136,000 characters one wrap-up at a time
(WatchDog, 2026-12-12). Every session paid for all of it, while most of it described one
module. Nobody noticed, because no single addition was large.

  context_budget.py report [PROJECT_DIR]       what is always loaded, what is over budget
  context_budget.py verify-move ORIGINAL NEW...  every non-blank line of ORIGINAL is in NEW

`report` exits 1 when something is over budget, `verify-move` when a line went missing.
Standard library only.
"""
from __future__ import annotations

import re
import subprocess
import sys
from collections import Counter
from pathlib import Path

# Claude Code warns about a single memory file above 40k characters.
FILE_LIMIT = 40_000
# Everything always loaded together, global files included: about 20k tokens, a tenth of the window.
# A judgement call, not a Claude Code limit - WatchDog ran at 150k before its split (2026-12-12).
TOTAL_LIMIT = 80_000
# Claude Code loads only the first 200 lines or 25 KB of MEMORY.md and drops the rest silently.
MEMORY_INDEX_LINES = 200
MEMORY_INDEX_BYTES = 25_000

HOME_CLAUDE = Path.home() / ".claude"


def has_paths_frontmatter(text: str) -> bool:
    match = re.match(r"---\n(.*?)\n---", text, re.S)
    return bool(match and re.search(r"(?m)^paths:", match.group(1)))


def imported_files(path: Path, text: str) -> list[Path]:
    """CLAUDE.md pulls more files in with a line of its own starting with @path."""
    found = []
    for ref in re.findall(r"(?m)^@(\S+)", text):
        target = Path(ref).expanduser()
        target = target if target.is_absolute() else path.parent / target
        if target.is_file():
            found.append(target)
    return found


def instruction_files(project: Path) -> list[Path]:
    """CLAUDE.md files Claude Code reads for a session started in PROJECT."""
    files = [HOME_CLAUDE / "CLAUDE.md"]
    for directory in [project, *project.parents]:
        files += [directory / "CLAUDE.md", directory / "CLAUDE.local.md", directory / ".claude" / "CLAUDE.md"]
    return [f for f in dict.fromkeys(files) if f.is_file()]


def rule_files(project: Path) -> list[Path]:
    return sorted((project / ".claude" / "rules").rglob("*.md")) + sorted((HOME_CLAUDE / "rules").rglob("*.md"))


def memory_index(project: Path) -> Path:
    return HOME_CLAUDE / "projects" / re.sub(r"[^A-Za-z0-9]", "-", str(project)) / "memory" / "MEMORY.md"


def git_ignores(project: Path, path: str) -> bool:
    result = subprocess.run(["git", "-C", str(project), "check-ignore", "-q", path], capture_output=True)
    return result.returncode == 0


def git_tracks(project: Path, path: str) -> bool:
    result = subprocess.run(["git", "-C", str(project), "ls-files", "--error-unmatch", path], capture_output=True)
    return result.returncode == 0


def report(project: Path) -> int:
    always, scoped, problems = [], [], []
    for path in instruction_files(project):
        text = path.read_text(encoding="utf-8", errors="replace")
        always.append((path, len(text)))
        always += [(imp, len(imp.read_text(encoding="utf-8", errors="replace"))) for imp in imported_files(path, text)]
    for path in rule_files(project):
        text = path.read_text(encoding="utf-8", errors="replace")
        (scoped if has_paths_frontmatter(text) else always).append((path, len(text)))

    index = memory_index(project)
    if index.is_file():
        raw = index.read_bytes()
        always.append((index, min(len(raw), MEMORY_INDEX_BYTES)))
        lines = raw.count(b"\n") + 1
        if len(raw) > MEMORY_INDEX_BYTES or lines > MEMORY_INDEX_LINES:
            problems.append(f"{index}: {len(raw):,} B / {lines} lines - past {MEMORY_INDEX_BYTES:,} B or "
                            f"{MEMORY_INDEX_LINES} lines the rest is never loaded")

    for path, size in always:
        if size > FILE_LIMIT and path != index:
            problems.append(f"{path}: {size:,} chars > {FILE_LIMIT:,}")
    total = sum(size for _, size in always)
    if total > TOTAL_LIMIT:
        problems.append(f"always loaded together: {total:,} chars > {TOTAL_LIMIT:,}")

    print("Always loaded:")
    for path, size in sorted(always, key=lambda item: -item[1]):
        print(f"  {size:>8,}  {path}")
    print(f"  {total:>8,}  TOTAL")
    print(f"Path-scoped rules (load with their files): {len(scoped)}, {sum(s for _, s in scoped):,} chars")
    rules_ignored = git_ignores(project, ".claude/rules/x.md")
    print(f"CLAUDE.md in git: {'yes' if git_tracks(project, 'CLAUDE.md') else 'no'}; "
          f".claude/rules/ gitignored: {'yes' if rules_ignored else 'no'}")
    if problems:
        print("OVER BUDGET:")
        for problem in problems:
            print(f"  - {problem}")
        return 1
    print("Within budget.")
    return 0


def verify_move(original: Path, targets: list[Path]) -> int:
    """A split must be a move: every line still exists somewhere, as often as it did."""
    available = Counter()
    for target in targets:
        available.update(target.read_text(encoding="utf-8").splitlines())
    missing = []
    for line in original.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        if available[line]:
            available[line] -= 1
        else:
            missing.append(line)
    if missing:
        print(f"MISSING {len(missing)} line(s):")
        for line in missing[:20]:
            print(f"  {line[:160]}")
        return 1
    print("Every non-blank line is still there.")
    return 0


def main(argv: list[str]) -> int:
    if len(argv) >= 1 and argv[0] == "report":
        return report(Path(argv[1] if len(argv) > 1 else ".").resolve())
    if len(argv) >= 3 and argv[0] == "verify-move":
        return verify_move(Path(argv[1]), [Path(a) for a in argv[2:]])
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
