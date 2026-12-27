# Wiki checks

Three checks help keep the wiki consistent. All are optional. They need Python 3.9+, Git and a POSIX shell (macOS, Linux or WSL). Review the files before trusting hooks. Run commands from the repository root.

## After edits

1. Open the repository as a trusted project.
2. Review and approve the project hooks in your agent. [Claude Code](https://code.claude.com/docs/en/hooks) reads .claude/settings.json and [Codex](https://developers.openai.com/codex/hooks/) reads .codex/hooks.json.
3. Restart the session.

Write, Edit, MultiEdit or apply_patch then trigger advisory checks on modified and new wiki files. Shell edits may skip this step. Warnings cover required header fields, ISO dates, dated current facts, wikilinks, priority and checkbox conventions.

Test manually with `python3 check.py --post-edit`. Silence means no warnings.

## Before commits

Enable this once per clone:

1. Run `git config --get core.hooksPath` and inspect existing Git hooks.
2. If another hook setup is active, integrate .githooks/pre-commit into it. Otherwise run `git config --local core.hooksPath .githooks`.

Git then rejects invalid staged snapshots. Preview with `python3 check.py --staged`. Stage new pages and their index links together. Use plain filenames for ignored local sources, since Markdown file links must resolve in the staged snapshot.

## On demand

Ask for a wiki health check, use `/lint` in Claude Code or `$lint` in Codex. Both use the [same review instructions](.claude/skills/lint/SKILL.md). If skill discovery or symlinks are unavailable, ask the agent to read that file directly. Review findings before approving repairs.

For the structural check alone, run `python3 check.py` on the working tree.

## Scope and customization

- To add a wiki folder, list it in `FOLDERS` in check.py. The check flags Markdown in other folders, except sources/, hidden folders and files Git ignores.
- The checker reads single-line metadata (tags may also be a YAML list), inline Markdown file links and the task format in tasks.md.
- Use English field names even when writing content in another language.
- The checker skips URL availability, heading anchors and factual accuracy. Use the agent review for meaning and evidence.
- After changing the checker, run `python3 -m unittest`.
