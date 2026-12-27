"""Wiki checks for the working tree, Git index and agent edit hooks."""
import argparse
import datetime
import json
import os
import re
import subprocess
import sys
from pathlib import Path
from urllib.parse import unquote, urlsplit

ROOT = Path(__file__).resolve().parent
FOLDERS = ("courses", "topics", "projects", "people", "ideas", "notes", "clients", "meetings", "journal")
CORE = {"INDEX.md", "NOW.md", "tasks.md", "log.md"}


def git(*args):
    return subprocess.check_output(["git", *args], cwd=ROOT).decode()


def staged_blobs():
    """Map staged Markdown paths to blob IDs, and blob IDs to content, using two Git calls."""
    oids, conflicts = {}, set()
    for entry in filter(None, git("ls-files", "--stage", "-z").split("\0")):
        meta, name = entry.split("\t", 1)
        _, oid, stage = meta.split()
        oids[name] = oid
        if stage != "0":
            conflicts.add(name)
    wanted = sorted({oid for name, oid in oids.items() if name.endswith(".md")})
    out = subprocess.run(["git", "cat-file", "--batch"], cwd=ROOT, check=True,
                         input="".join(oid + "\n" for oid in wanted).encode(),
                         stdout=subprocess.PIPE).stdout
    blobs, start = {}, 0
    for oid in wanted:
        end = out.index(b"\n", start)
        size = int(out[start:end].split()[2])
        blobs[oid] = out[end + 1:end + 1 + size]
        start = end + size + 2
    return oids, blobs, conflicts


def valid_date(value):
    try:
        return datetime.date.fromisoformat(value).isoformat() == value
    except ValueError:
        return False


def conventions(name, body):
    header = re.match(r"^---\n(.*?)\n---(?:\n|$)", body, re.S)
    fields = dict(re.findall(r"^(\w+):[ \t]*(.*)$", header[1] if header else "", re.M))
    # Obsidian saves tags as a block list.
    if header and not fields.get("tags", "").strip():
        block = re.search(r"^tags:[ \t]*\n[ \t]*- +(\S.*)", header[1], re.M)
        fields["tags"] = block[1] if block else ""
    for key in ("type", "status", "tags"):
        if not fields.get(key, "").strip():
            yield f"missing {key}"
    if not valid_date(fields.get("updated", "")):
        yield "expected updated: YYYY-MM-DD"
    if name.startswith(("projects/", "ideas/")) and fields.get("priority") not in ("1", "2", "3"):
        yield "expected priority: 1, 2 or 3"
    if re.search(r"\[\[[^\[\]\n]+\]\]", re.sub(r"`[^`\n]*`", "", body)):
        yield "replace [[wikilinks]] with relative Markdown links"
    state, new_block = False, True
    for line in body.splitlines():
        heading = re.match(r"^#{1,6}(?=\s|$)", line)
        if heading and len(heading[0]) <= 2:
            state = line.strip().lower() in {"## current status", "## current state", "## state"}
        if state and re.match(r"^[-*+] ", line):
            # The as-of date comes first. Other dates in the bullet may be targets.
            as_of = re.match(r"^[-*+] +[*_\[(]*(\d{4}-\d{2}-\d{2})\b", line)
            if not as_of or not valid_date(as_of[1]):
                yield "start each current state bullet with its as-of date (YYYY-MM-DD)"
        elif state and new_block and re.match(r"^\S", line) and not heading:
            yield "write current state as dated top-level bullets"
        new_block = bool(heading) or not line.strip()
        if not re.match(r"^\s*[-*+] \[[ xX]\]", line):
            continue
        if name != "tasks.md":
            yield "move checkboxes to tasks.md"
            continue
        if not re.match(r"^- \[[ xX]\] \[P[123]\] \S", line):
            yield "expected - [ ] [P1], [P2] or [P3] followed by a description"
            continue
        due = re.search(r", due ([^,\s]+)", line)
        if due and not valid_date(due[1]):
            yield "invalid due date"


def check(staged, post):
    if staged:
        oids, blobs, conflicts = staged_blobs()
        files = set(oids)
    else:
        files = {p.name for p in ROOT.glob("*.md")}
        for folder in FOLDERS:
            files.update(str(p.relative_to(ROOT)) for p in (ROOT / folder).rglob("*.md"))
    pages = {f for f in files if f.endswith(".md") and f.split("/")[0] in FOLDERS
             and not f.endswith("/_template.md")}
    targets = CORE | pages | {f for f in files if "/" not in f and f.endswith(".md")}
    if post:
        dirty = git("ls-files", "-m", "-o", "--exclude-standard", "-z")
        targets &= set((dirty + git("diff", "--cached", "--name-only", "-z")).split("\0"))
    indexed = set()
    for name in sorted(targets):
        if name not in files:
            yield f"Missing file {name}"
            continue
        if staged and name in conflicts:
            yield f"{name}: unresolved merge conflict"
            continue
        path = ROOT / name
        if not staged and (path.is_symlink() or not path.resolve().is_relative_to(ROOT)):
            yield f"{name}: expected a regular wiki file"
            continue
        raw = blobs[oids[name]].decode() if staged else path.read_text(encoding="utf-8")
        body = re.sub(r"<!--.*?-->|[\x60]{3}.*?[\x60]{3}", "", raw, flags=re.S)
        if name in pages | CORE:
            for issue in conventions(name, body):
                yield f"{name}: {issue}"
        if post:
            continue
        for link in re.findall(r"\[[^\]]*\]\(([^)]+)\)", body):
            url = urlsplit(link)
            if url.scheme or url.netloc or not url.path:
                continue
            dest = os.path.normpath(os.path.join(os.path.dirname(name), unquote(url.path)))
            inside = not (os.path.isabs(dest) or dest == ".." or dest.startswith("../"))
            exists = dest in files if staged else (ROOT / dest).exists()
            if not inside or not exists:
                yield f"{name} -> {link}"
            if name == "INDEX.md":
                indexed.add(dest)
    if not post:
        for name in sorted((pages | CORE) - indexed - {"INDEX.md"}):
            yield f"Missing from INDEX.md: {name}"


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--staged", action="store_true")
    mode.add_argument("--post-edit", action="store_true")
    args = parser.parse_args()
    errors = list(check(args.staged, args.post_edit))
    if args.post_edit:
        if errors:
            print(json.dumps({"hookSpecificOutput": {
                "hookEventName": "PostToolUse",
                "additionalContext": "Wiki warnings from changed files:\n" + "\n".join(errors[:15])
            }}))
    elif errors:
        sys.exit("\n".join(errors))
    else:
        print("Wiki checks passed.")
