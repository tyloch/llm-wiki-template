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


def valid_date(value):
    try:
        return datetime.date.fromisoformat(value).isoformat() == value
    except ValueError:
        return False


def conventions(name, body):
    header = re.match(r"^---\n(.*?)\n---(?:\n|$)", body, re.S)
    fields = dict(re.findall(r"^(\w+):[ \t]*(.*)$", header[1] if header else "", re.M))
    for key in ("type", "status", "tags"):
        if not fields.get(key, "").strip():
            yield f"missing {key}"
    if not valid_date(fields.get("updated", "")):
        yield "expected updated: YYYY-MM-DD"
    if name.startswith(("projects/", "ideas/")) and fields.get("priority") not in ("1", "2", "3"):
        yield "expected priority: 1, 2 or 3"
    state = False
    for line in body.splitlines():
        if line.startswith("#"):
            state = line.strip().lower() in {"## current status", "## current state", "## state"}
        if state and re.match(r"^[-*+] ", line):
            if not any(valid_date(d) for d in re.findall(r"\b\d{4}-\d{2}-\d{2}\b", line)):
                yield "date each current state bullet with YYYY-MM-DD"
        if not re.match(r"^\s*[-*+] \[[ xX]\]", line):
            continue
        if name != "tasks.md":
            yield "move checkboxes to tasks.md"
            continue
        task = re.match(r"^- \[([ xX])\] \[P([123])\] \S", line)
        if not task:
            yield "expected - [ ] [P1], [P2] or [P3] followed by a description"
            continue
        due = re.search(r", due ([^,\s]+)", line)
        if due and not valid_date(due[1]):
            yield "invalid due date"
        if due and task[1] == " " and task[2] != "3" and not re.search(
            r", effort (?:pending|[1-9]\d*(?:\.\d+)?[hd])\b", line
        ):
            yield "dated P1/P2 needs effort (e.g. 2h or pending)"


def check(staged, post):
    if staged:
        files = set(git("ls-files", "--cached", "-z").split("\0"))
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
        path = ROOT / name
        if not staged and (path.is_symlink() or not path.resolve().is_relative_to(ROOT)):
            yield f"{name}: expected a regular wiki file"
            continue
        raw = git("show", ":" + name) if staged else path.read_text(encoding="utf-8")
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
