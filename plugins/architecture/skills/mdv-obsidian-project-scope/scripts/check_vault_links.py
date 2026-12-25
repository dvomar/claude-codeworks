#!/usr/bin/env python3
"""Report broken [[wikilinks]] in one project's notes, resolved against the whole vault.

Usage: check_vault_links.py <vault> <project-folder>

A broken link in a fresh vault is invisible until someone clicks it. Links are resolved
against the whole vault, so one into another project's folder, or one written with a
path ([[Sekce/Note]]), is fine. [[...]] inside code (log excerpts, JSON) is text, not a
link. [[#Heading]] resolves against the note itself, and a linked heading must exist.
Exit 1 when anything is broken.
"""
import glob
import os
import re
import sys
import unicodedata


def nfc(text):
    # macOS may return file names with decomposed diacritics (NFD) while links are typed composed (NFC).
    return unicodedata.normalize("NFC", text)


def body(path):
    text = nfc(open(path, encoding="utf-8").read())
    return re.sub(r"`[^`\n]*`", "", re.sub(r"```.*?```", "", text, flags=re.S))


def headings(text):
    return {re.sub(r"^#+\s+", "", line).strip() for line in text.splitlines() if re.match(r"#+\s", line)}


def main(vault, project):
    root = os.path.join(vault, project)
    paths = {nfc(os.path.splitext(os.path.relpath(f, vault))[0]): f
             for f in glob.glob(os.path.join(vault, "**", "*.md"), recursive=True)}

    def resolve(target):
        # Obsidian accepts a bare note name or any trailing part of its path.
        return next((f for p, f in paths.items() if p == target or p.endswith("/" + target)), None)

    files = [f for f in paths.values() if f.startswith(root + os.sep)]
    broken = []
    for f in files:
        name = os.path.splitext(os.path.basename(f))[0]
        for raw in re.findall(r"\[\[(.+?)\]\]", body(f)):
            target, _, anchor = re.split(r"\\?\|", raw)[0].partition("#")  # tables escape the alias bar as \|
            target = target.strip().rstrip("\\").strip()
            linked = resolve(target) if target else f
            anchor = anchor.split("#")[-1].strip()  # [[Note#H1#H2]] names the last heading
            if not linked or (anchor and not anchor.startswith("^") and anchor not in headings(body(linked))):
                broken.append((name, raw))
    print(f"notes: {len(files)} | broken: {broken or 'none'}")
    return 1 if broken else 0


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    sys.exit(main(sys.argv[1], sys.argv[2]))
