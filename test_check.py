"""Tests for check.py. Run with python3 -m unittest from the repository root."""
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import check

HEADER = "---\ntype: x\nstatus: active\nupdated: 2026-04-08\n{tags}\npriority: 2\n---\n# Title\n\n"
UNDATED = "start each current state bullet with its as-of date (YYYY-MM-DD)"
PROSE = "write current state as dated top-level bullets"
WIKILINK = "replace [[wikilinks]] with relative Markdown links"


def page(body="", tags="tags: []"):
    return HEADER.format(tags=tags) + body


def issues(body="", tags="tags: []", name="projects/a.md"):
    return list(check.conventions(name, page(body, tags)))


class CurrentStatus(unittest.TestCase):
    def status(self, text):
        return issues("## Current status\n\n" + text)

    def test_leading_date_passes(self):
        for bullet in ("- 2026-04-08 · Launch is 2026-05-19.", "- **2026-04-08** Live",
                       "* [2026-04-08](../notes/a.md) Live"):
            with self.subTest(bullet):
                self.assertEqual(self.status(bullet), [])

    def test_target_date_is_not_an_as_of_date(self):
        self.assertEqual(self.status("- Launch is scheduled for 2026-05-19."), [UNDATED])

    def test_undated_and_impossible_dates_fail(self):
        self.assertEqual(self.status("- Live\n- 2026-13-45 Live"), [UNDATED, UNDATED])

    def test_subheading_keeps_the_check_on(self):
        self.assertEqual(self.status("### Launch\n\n- Soon"), [UNDATED])
        self.assertEqual(self.status("### Launch\n- 2026-04-08 Soon"), [])

    def test_next_section_turns_the_check_off(self):
        self.assertEqual(self.status("- 2026-04-08 Live\n\n## Decisions\n\n- Undated\n\nProse"), [])

    def test_prose_fails(self):
        self.assertEqual(self.status("Launch is soon,\nprobably."), [PROSE])

    def test_wrapped_and_nested_lines_pass(self):
        self.assertEqual(self.status("- 2026-04-08 Launch\nis soon\n  - detail\n\n  More detail"), [])


class Obsidian(unittest.TestCase):
    def test_tag_formats(self):
        for tags in ("tags: []", "tags: [pilot]", "tags:\n  - pilot\n  - lab", "tags:\n- pilot"):
            with self.subTest(tags):
                self.assertEqual(issues(tags=tags), [])

    def test_missing_tags_fail(self):
        for tags in ("tags:", "other: x", "tags:\nother:\n  - x"):
            with self.subTest(tags):
                self.assertEqual(issues(tags=tags), ["missing tags"])

    def test_wikilinks_fail_outside_code(self):
        for text in ("[[page]]", "![[image.png]]", "[[page|Alias]]"):
            with self.subTest(text):
                self.assertEqual(issues(text), [WIKILINK])
        self.assertEqual(issues("Avoid `[[page]]`. See [a](b.md)."), [])


class Tasks(unittest.TestCase):
    def test_checkboxes(self):
        self.assertEqual(issues("- [ ] [P2] Go, due 2026-05-05", name="tasks.md"), [])
        self.assertEqual(issues("- [ ] [P2] Go, due 2026-13-45", name="tasks.md"), ["invalid due date"])
        self.assertEqual(len(issues("- [ ] Go", name="tasks.md")), 1)
        self.assertEqual(issues("- [ ] Go"), ["move checkboxes to tasks.md"])


class Repository(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        patch = mock.patch.object(check, "ROOT", self.root)
        patch.start()
        self.addCleanup(patch.stop)
        self.git("init", "-q")
        for name in ("NOW.md", "tasks.md", "log.md"):
            self.write(name, page())
        self.index()

    def git(self, *args, **kwargs):
        return subprocess.run(["git", *args], cwd=self.root, check=True,
                              stdout=subprocess.PIPE, **kwargs).stdout

    def write(self, name, text):
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")

    def index(self, *names):
        names = ("NOW.md", "tasks.md", "log.md", *names)
        self.write("INDEX.md", page("".join(f"- [Page]({n})\n" for n in names)))

    def run_check(self, staged=False, post=False):
        return list(check.check(staged, post))

    def test_both_modes_pass_and_find_broken_links(self):
        self.write("projects/zażółć.md", page("Zażółć\n[now](../NOW.md)"))
        self.write("projects/empty.md", "")
        self.index("projects/zażółć.md", "projects/empty.md")
        self.git("add", "-A")
        for staged in (False, True):
            with self.subTest(staged=staged):
                found = self.run_check(staged)
                self.assertTrue(found)
                self.assertTrue(all(i.startswith("projects/empty.md: ") for i in found), found)
        self.write("projects/empty.md", page("[gone](gone.md)"))
        self.git("add", "-A")
        for staged in (False, True):
            self.assertEqual(self.run_check(staged), ["projects/empty.md -> gone.md"])

    def test_staged_mode_reads_the_index(self):
        self.write("projects/a.md", page("[[bad]]"))
        self.index("projects/a.md")
        self.git("add", "-A")
        self.write("projects/a.md", page())
        self.assertEqual(self.run_check(staged=True), [f"projects/a.md: {WIKILINK}"])
        self.assertEqual(self.run_check(), [])

    def test_git_calls_do_not_grow_with_pages(self):
        names = [f"projects/p{i}.md" for i in range(30)]
        for i, name in enumerate(names):
            self.write(name, page(f"Page {i}"))
        self.index(*names)
        self.git("add", "-A")
        with mock.patch.object(subprocess, "Popen", side_effect=subprocess.Popen) as popen:
            self.assertEqual(self.run_check(staged=True), [])
        self.assertEqual(popen.call_count, 2)

    def test_merge_conflict_is_reported(self):
        self.git("add", "-A")
        oid = self.git("rev-parse", ":NOW.md").decode().strip()
        entries = f"0 {'0' * len(oid)}\tNOW.md\n" + "".join(
            f"100644 {oid} {stage}\tNOW.md\n" for stage in (1, 2, 3))
        self.git("update-index", "--index-info", input=entries.encode())
        self.assertEqual(self.run_check(staged=True), ["NOW.md: unresolved merge conflict"])

    def test_post_edit_checks_only_changed_files(self):
        self.write("NOW.md", page("[[old]]"))
        self.git("add", "-A")
        self.git("-c", "user.name=t", "-c", "user.email=t@example.com", "-c", "commit.gpgsign=false",
                 "-c", "core.hooksPath=/dev/null", "commit", "-qm", "x")
        self.write("projects/a.md", page("[[new]]"))
        self.assertEqual(self.run_check(post=True), [f"projects/a.md: {WIKILINK}"])


if __name__ == "__main__":
    unittest.main()
