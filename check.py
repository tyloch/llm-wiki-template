"""Wiki checks for the working tree, Git index and agent edit hooks."""
import argparse
import datetime
import json
import os
import re
import subprocess
import sys
from pathlib import Path, PurePosixPath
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


def unfiled_pages():
    """List Markdown files Git does not ignore, to find pages outside the wiki folders."""
    try:
        out = subprocess.check_output(
            ["git", "ls-files", "-c", "-o", "--exclude-standard", "-z", "--", "*.md"],
            cwd=ROOT, stderr=subprocess.DEVNULL).decode()
    except (FileNotFoundError, subprocess.CalledProcessError):
        return set()  # The working-tree check also runs without Git.
    return {f for f in out.split("\0") if "/" in f and (ROOT / f).is_file()}


def valid_date(value):
    try:
        return datetime.date.fromisoformat(value).isoformat() == value
    except ValueError:
        return False


# Allow a bracketed citation number or label inside a Markdown link, plus an
# optional title after the destination.
LINK = re.compile(r"\[(?:[^\[\]\n]|\[[^\[\]\n]*\])*\]"
                  r"\(\s*(<[^<>\n]+>|[^)]+?)(?:\s+(?:\"[^\"\n]*\"|'[^'\n]*'))?\s*\)")


def without_code_spans(body):
    return re.sub(r"(?<!`)(`+)(?!`).*?(?<!`)\1(?!`)", "", body)


def without_fences(raw):
    closing = None
    for line in raw.splitlines(keepends=True):
        if closing:
            if closing.fullmatch(line.rstrip()):
                closing = None
        elif opening := re.match(r"^ {0,3}(`{3,}(?=[^`]*$)|~{3,})", line):
            marker = opening[1]
            closing = re.compile(r" {0,3}" + marker + marker[0] + "*")
            yield "\n"
        else:
            yield line


def conventions(name, body):
    header = re.match(r"^---\n(.*?)\n---(?:\n|$)", body, re.S)
    fields = dict(re.findall(r"^(\w+):[ \t]*(.*)$", header[1] if header else "", re.M))
    fields = {key: re.sub(r"^([\"'])(.*)\1\s*$", r"\2", value) for key, value in fields.items()}
    # Obsidian saves tags as a block list.
    if header and not fields.get("tags", "").strip():
        block = re.search(r"^tags:[ \t]*\n(?:[ \t]*(?:#.*)?\n)*[ \t]*- +(\S.*)", header[1], re.M)
        fields["tags"] = block[1] if block else ""
    for key in ("type", "status", "tags"):
        if not fields.get(key, "").strip():
            yield f"missing {key}"
    if not valid_date(fields.get("updated", "")):
        yield "expected updated: YYYY-MM-DD"
    if name.startswith(("projects/", "ideas/")) and fields.get("priority") not in ("1", "2", "3"):
        yield "expected priority: 1, 2 or 3"
    text = without_code_spans(body)
    if "{Title}" in text:
        yield "replace the {Title} placeholder"
    if re.search(r"\[\[[^\[\]\n]+\]\]", LINK.sub("", text)):
        yield "replace [[wikilinks]] with relative Markdown links"
    state, new_block = False, True
    # Up to three spaces can precede a top-level Markdown block. Inside a
    # list, the parent item's content column starts its nested details.
    content_indent = 4
    for line in body.splitlines():
        stripped = line.lstrip(" ")
        indent = len(line) - len(stripped)
        heading = indent < content_indent and re.match(r"^#{1,6}(?=\s|$)", stripped)
        if heading:
            content_indent = 4
        if heading and len(heading[0]) <= 2:
            state = line.strip().lower() in {"## current status", "## current state", "## state"}
        bullet = re.match(r"^ *[-*+] +", line)
        if state and indent < content_indent and bullet:
            content_indent = min(4, bullet.end())
            # The as-of date comes first. Other dates in the bullet may be targets.
            as_of = re.match(r"[*_\[(]*(\d{4}-\d{2}-\d{2})_{0,2}(?!\w)", line[bullet.end():])
            if not as_of or not valid_date(as_of[1]):
                yield "start each current state bullet with its as-of date (YYYY-MM-DD)"
        elif state and new_block and indent < content_indent and stripped.strip() and not heading:
            content_indent = 4
            yield "write current state as dated top-level bullets"
        new_block = bool(heading) or not line.strip()
        if not re.match(r"^\s*[-*+] \[[ xX]\](?!\()", line):
            continue
        if name != "tasks.md":
            yield "move checkboxes to tasks.md"
            continue
        if not re.match(r"^- \[[ xX]\] \[P[123]\] \S", line):
            yield "expected - [ ] [P1], [P2] or [P3] followed by a description"
            continue
        due = re.search(r", due:? ([^,\s)]+)|\bdue:? (\d{4}-[\d-]*)", line, re.I)
        if due and not valid_date(due[1] or due[2]):
            yield "invalid due date"


def check(staged, post):
    if staged:
        oids, blobs, conflicts = staged_blobs()
        files = set(oids)
    else:
        files = {p.name for p in ROOT.glob("*.md")}
        for folder in FOLDERS:
            files.update(str(p.relative_to(ROOT)) for p in (ROOT / folder).rglob("*.md"))
        files.update(unfiled_pages())
    pages = {f for f in files if f.endswith(".md") and f.split("/")[0] in FOLDERS
             and not f.endswith("/_template.md")}
    unfiled = {f for f in files if f.endswith(".md") and "/" in f and not f.startswith(".")
               and f.split("/")[0] not in (*FOLDERS, "sources")}
    folders = {"."} | {str(parent) for f in files for parent in PurePosixPath(f).parents}
    targets = CORE | pages | unfiled | {f for f in files if "/" not in f and f.endswith(".md")}
    if post:
        dirty = git("ls-files", "-m", "-o", "--exclude-standard", "-z")
        targets &= set((dirty + git("diff", "--cached", "--name-only", "-z")).split("\0"))
    indexed = None
    for name in sorted(targets):
        if name not in files:
            yield f"Missing file {name}"
            continue
        if staged and name in conflicts:
            yield f"{name}: unresolved merge conflict"
            continue
        if name in unfiled:
            yield f"{name}: move to a wiki folder or add {name.split('/')[0]} to FOLDERS in check.py"
            continue
        path = ROOT / name
        if not staged and (path.is_symlink() or not path.resolve().is_relative_to(ROOT)):
            yield f"{name}: expected a regular wiki file"
            continue
        try:
            raw = (blobs[oids[name]] if staged else path.read_bytes()).decode()
        except UnicodeDecodeError:
            yield f"{name}: expected UTF-8 text"
            continue
        raw = raw.replace("\r\n", "\n").replace("\r", "\n")
        body = re.sub(r"<!--.*?-->", "", "".join(without_fences(raw)), flags=re.S)
        if name in pages | CORE:
            for issue in conventions(name, body):
                yield f"{name}: {issue}"
        if post:
            continue
        if name == "INDEX.md":
            indexed = set()
        for link in LINK.findall(without_code_spans(body)):
            url = urlsplit(link.strip("<>"))
            if url.scheme or url.netloc or not url.path:
                continue
            dest = os.path.normpath(os.path.join(os.path.dirname(name), unquote(url.path)))
            inside = not (os.path.isabs(dest) or dest == ".." or dest.startswith("../"))
            exists = (dest in files or dest in folders) if staged else (ROOT / dest).exists()
            if not inside or not exists:
                yield f"{name} -> {link}"
            if name == "INDEX.md":
                indexed.add(dest)
    if indexed is not None:
        for name in sorted((pages | CORE) - indexed - {"INDEX.md"}):
            yield f"Missing from INDEX.md: {name}"


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--staged", action="store_true")
    mode.add_argument("--post-edit", action="store_true")
    args = parser.parse_args()
    try:
        errors = list(check(args.staged, args.post_edit))
    except (FileNotFoundError, subprocess.CalledProcessError):
        sys.exit("Git could not read this folder. If it is not a repository yet, run git init.")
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
