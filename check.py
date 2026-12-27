"""Check simple inline Markdown links and wiki index coverage from the repo root."""
import re
from pathlib import Path
from urllib.parse import unquote, urlsplit

root = Path(__file__).resolve().parent
folders = ("projects", "people", "ideas", "notes", "clients", "meetings", "journal")
pages = {root / name for name in ("NOW.md", "tasks.md", "log.md")}
for folder in folders:
    pages.update(p for p in (root / folder).rglob("*.md") if p.name != "_template.md")

indexed = set()
errors = []
for page in sorted(pages | set(root.glob("*.md")) | {root / "INDEX.md"}):
    if not page.is_file():
        errors.append(f"Missing file {page.name}")
        continue
    body = re.sub(r"<!--.*?-->|[\x60]{3}.*?[\x60]{3}", "", page.read_text(encoding="utf-8"), flags=re.S)
    for link in re.findall(r"\[[^\]]*\]\(([^)]+)\)", body):
        url = urlsplit(link)
        if url.scheme or url.netloc or not url.path:
            continue
        target = (page.parent / unquote(url.path)).resolve()
        if not target.is_relative_to(root) or not target.exists():
            errors.append(f"{page.relative_to(root)} -> {link}")
        if page.name == "INDEX.md" and page.parent == root:
            indexed.add(target)

errors.extend(f"Missing from INDEX.md: {p.relative_to(root)}" for p in sorted(pages - indexed))
if errors:
    raise SystemExit("\n".join(errors))
print(f"Checked links and index coverage for {len(pages)} wiki pages.")
