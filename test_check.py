"""Tests for check.py. Run with python3 -m unittest from the repository root."""
import os
import shutil
import subprocess
import sys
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

    def test_date_emphasis(self):
        for marker in ("_", "__"):
            self.assertEqual(self.status(f"- {marker}2026-04-08{marker} Live"), [])
        self.assertEqual(self.status("- 2026-04-08_suffix"), [UNDATED])

    def test_indented_top_level_blocks(self):
        for spaces in (" ", "  ", "   "):
            with self.subTest(spaces):
                self.assertEqual(self.status(spaces + "- Soon"), [UNDATED])
                self.assertEqual(self.status(spaces + "Soon"), [PROSE])
        self.assertEqual(self.status("  - 2026-04-08 Live\n    - detail\n  - Soon"), [UNDATED])
        self.assertEqual(self.status("- 2026-04-08 Live\n### Next\n  - Soon"), [UNDATED])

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

    def test_tag_list_with_blank_lines_and_comments(self):
        self.assertEqual(issues(tags="tags:\n\n  # group\n  - lab"), [])
        self.assertEqual(issues(tags="tags:\n  # group\nother:\n  - lab"), ["missing tags"])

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


    def test_due_dates_in_either_style(self):
        for text in (", due 2026-13-45", " (due 2026-13-45)", " due: 2026-13-45", ", due soon"):
            with self.subTest(text):
                self.assertEqual(issues("- [ ] [P1] Go" + text, name="tasks.md"), ["invalid due date"])
        for text in (" (due 2026-05-05)", " to settle rent due to the landlord", ""):
            with self.subTest(text):
                self.assertEqual(issues("- [ ] [P1] Go" + text, name="tasks.md"), [])

    def test_link_named_x_is_not_a_checkbox(self):
        self.assertEqual(issues("- [x](a.md)"), [])


class Metadata(unittest.TestCase):
    def test_quoted_values(self):
        for quote in "\"'":
            text = page().replace("2026-04-08", f"{quote}2026-04-08{quote}")
            self.assertEqual(list(check.conventions("projects/a.md", text)), [])
        self.assertEqual(issues(tags='tags: ""'), ["missing tags"])

    def test_title_placeholder(self):
        self.assertEqual(issues("{Title}"), ["replace the {Title} placeholder"])
        self.assertEqual(issues("`{Title}`"), [])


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

    def both(self):
        self.git("add", "-A")
        found = self.run_check()
        self.assertEqual(self.run_check(staged=True), found)
        return found

    def test_link_forms(self):
        self.write("projects/a b.md", page())
        self.index("projects/a%20b.md")
        self.write("NOW.md", page("[a](tasks.md \"Title (x)\") [b](tasks.md 'T') `[c](gone.md)` "
                                  "[`d`](tasks.md) [e](<projects/a b.md>) [f](projects/a b.md)"))
        self.assertEqual(self.both(), [])
        self.write("NOW.md", page("[a](gone.md \"Title\") [`b`](lost.md)"))
        self.assertEqual(self.both(), ["NOW.md -> gone.md", "NOW.md -> lost.md"])

    def test_folder_links(self):
        self.write("projects/a.md", page("[here](.) [root](../) [folder](../projects/)"))
        self.index("projects/a.md")
        self.assertEqual(self.both(), [])
        self.write("projects/a.md", page("[gone](../nowhere/)"))
        self.assertEqual(self.both(), ["projects/a.md -> ../nowhere/"])

    def test_windows_line_endings(self):
        self.git("config", "core.autocrlf", "false")
        (self.root / "NOW.md").write_bytes(page("[a](tasks.md)\n").replace("\n", "\r\n").encode())
        self.assertEqual(self.both(), [])

    def test_undecodable_page_is_named(self):
        (self.root / "NOW.md").write_bytes(b"\xff\xfe")
        self.assertEqual(self.both(), ["NOW.md: expected UTF-8 text"])

    def test_pages_outside_wiki_folders(self):
        self.write(".gitignore", "ignored/\n")
        for name in ("sources/README.md", ".claude/x.md", "ignored/x.md"):
            self.write(name, "x")
        self.assertEqual(self.both(), [])
        self.write("decisions/a.md", page())
        expected = ["decisions/a.md: move to a wiki folder or add decisions to FOLDERS in check.py"]
        self.assertEqual(self.run_check(post=True), expected)
        self.assertEqual(self.both(), expected)

    def test_without_a_repository(self):
        with tempfile.TemporaryDirectory() as tmp:
            for name in ("INDEX.md", "NOW.md", "tasks.md", "log.md"):
                shutil.copy(self.root / name, tmp)
            shutil.copy(check.__file__, tmp)
            env = {**os.environ, "GIT_CEILING_DIRECTORIES": str(Path(tmp).resolve().parent)}
            for args, code, text in (([], 0, "passed"), (["--staged"], 1, "git init"),
                                     (["--post-edit"], 1, "git init")):
                with self.subTest(args):
                    done = subprocess.run([sys.executable, "check.py", *args], cwd=tmp, env=env,
                                          stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
                    self.assertEqual(done.returncode, code)
                    self.assertIn(text, done.stdout.decode())
                    self.assertNotIn("Traceback", done.stdout.decode())

    def test_bracketed_citations_still_check_destinations(self):
        self.write("NOW.md", page("[[1]](tasks.md) [[2]](missing.md)"))
        self.assertEqual(self.run_check(), ["NOW.md -> missing.md"])

    def test_code_examples_do_not_mask_real_wikilinks(self):
        for fence in ("~~~", "```"):
            example = fence + fence[0]
            sample = f"{example}text\n[[example]]\n{fence}\n[bad](missing.md)\n{example}\n"
            self.write("NOW.md", page(sample + "``[[inline]]``"))
            self.assertEqual(self.run_check(), [])
            self.write("NOW.md", page(sample + "[[real]]"))
            self.assertEqual(self.run_check(), [f"NOW.md: {WIKILINK}"])

    def test_inline_backticks_do_not_open_a_fence(self):
        self.write("NOW.md", page("```[[sample]]```\n[[real]]"))
        self.assertEqual(self.run_check(), [f"NOW.md: {WIKILINK}"])

    def test_empty_index_still_reports_missing_pages(self):
        self.write("INDEX.md", page())
        self.assertEqual(self.run_check(), [
            f"Missing from INDEX.md: {name}" for name in ("NOW.md", "log.md", "tasks.md")])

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

    def conflict(self, name):
        self.git("add", "-A")
        oid = self.git("rev-parse", ":" + name).decode().strip()
        entries = f"0 {'0' * len(oid)}\t{name}\n" + "".join(
            f"100644 {oid} {stage}\t{name}\n" for stage in (1, 2, 3))
        self.git("update-index", "--index-info", input=entries.encode())

    def test_merge_conflict_is_reported(self):
        self.conflict("NOW.md")
        self.assertEqual(self.run_check(staged=True), ["NOW.md: unresolved merge conflict"])

    def test_index_conflict_preserves_unrelated_errors(self):
        self.write("NOW.md", page("[[bad]]"))
        self.conflict("INDEX.md")
        self.assertEqual(self.run_check(staged=True), [
            "INDEX.md: unresolved merge conflict", f"NOW.md: {WIKILINK}"])

    def test_post_edit_checks_only_changed_files(self):
        self.write("NOW.md", page("[[old]]"))
        self.git("add", "-A")
        self.git("-c", "user.name=t", "-c", "user.email=t@example.com", "-c", "commit.gpgsign=false",
                 "-c", "core.hooksPath=/dev/null", "commit", "-qm", "x")
        self.write("projects/a.md", page("[[new]]"))
        self.assertEqual(self.run_check(post=True), [f"projects/a.md: {WIKILINK}"])


if __name__ == "__main__":
    unittest.main()
