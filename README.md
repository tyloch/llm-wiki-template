# LLM Wiki Template

Turn scattered documents and conversations into a linked Markdown wiki maintained by a coding agent. Ask "Who owns the pilot, and why did the date change?" and follow the answer back to the original evidence.

Inspired by Andrej Karpathy's *LLM Wiki* pattern. Works with a text editor, Git and a file-aware assistant. You can also open the folder as an Obsidian vault. In **Settings → Files and links**, turn off **Use `[[Wikilinks]]`** and set **New link format** to **Relative path to file**.

## Start a private wiki

1. On GitHub choose **Use this template → Create a new repository**. Select **Private** and clone your new repository. Alternatively, unpack a source ZIP and run `git init` in the extracted folder.
2. Open that folder in Codex or Claude Code. Paste the [setup prompt](PROMPT.md). For other agents, point them at [SCHEMA.md](SCHEMA.md).
3. Add a document you can share with your assistant to `sources/` or paste a dated note. Ask the agent to ingest it. Raw files stay local by default. **Summaries, links and names can still enter Git history.** Review changes before publishing.
4. Open [the index](INDEX.md) to browse or [the dashboard](NOW.md) to plan.

## Try it in a disposable copy

Send these messages in order. All details are fictional.

> Note from the 2026-04-02 review. We chose a limited pilot for Project Lantern to keep support manageable. Riley owns the pilot. Launch is scheduled for 2026-05-12.

> Update from the 2026-04-08 review. Riley moved the Lantern launch to 2026-05-19 because the test lab is booked. Add a P2 task for me to confirm lab access by 2026-05-05.

> When is Lantern launching, what changed and why? Cite both reviews.

Expect one project page with May 19 as the current date, both dated decisions in its history and one checkbox in [tasks](tasks.md). Ask for a lint review to check the links.

![Rendered Markdown preview of Project Lantern showing the May 19 launch, both review decisions and the open lab access task](assets/project-lantern.png)

## Everyday requests

| Say this | What the agent does |
| --- | --- |
| Ingest sources/brief.md | Connects evidence to existing pages |
| Note that the pilot was approved | Records a dated observation |
| What did we decide last month? | Answers with citations |
| Triage this request for Friday | Checks commitments and suggests dates |
| Run a daily sync | Reviews configured inputs and refreshes the dashboard |
| Lint the wiki | Reports inconsistencies before editing |

These are agent workflows. No background job, account access or external service is installed. See [settings](SETTINGS.md) and [maintenance rules](SCHEMA.md). The optional structural check runs with Python 3.9+ from the repository root using `python3 check.py`.

## Choose a profile

Profiles guide the agent during setup. Mix them freely. Only create pages you use.

| Profile | Start with | Example request |
| --- | --- | --- |
| Work | Meetings, people, projects | Which decisions still need sign-off? |
| Study | Courses, topics, notes | Compare my lecture notes with chapter 3. Cite page numbers and quiz me on the differences. |
| Projects | Projects, ideas, journal | What did we try in the prototype and why did we change direction? |
| Personal | Journal, topics, notes | Group my gardening observations by season and flag gaps in the evidence. |

For a private journal, check your assistant's data handling before sharing sensitive material. Git ignore rules do not limit what an assistant can read.

## Enable the three checks

Use Python 3.9+, Git and a POSIX shell (macOS, Linux or WSL). Review the files before trusting hooks. Run commands from the repository root.

1. **After edits**. Open the repository as a trusted project. Review and approve the project hooks in your agent, then restart the session. [Claude Code](https://code.claude.com/docs/en/hooks) reads .claude/settings.json and [Codex](https://developers.openai.com/codex/hooks/) reads .codex/hooks.json. Write, Edit, MultiEdit or apply_patch trigger advisory checks on modified and new wiki files. Shell edits may skip this step. Warnings cover required header fields, ISO dates, dated current facts, wikilinks, priority and checkbox conventions. Test manually with `python3 check.py --post-edit`. Silence means no warnings.
2. **Before commits**. Once per clone, check `git config --get core.hooksPath` and inspect existing Git hooks. If another hook setup is active, integrate .githooks/pre-commit into it. Otherwise run `git config --local core.hooksPath .githooks`. Git now rejects invalid staged snapshots. Preview with `python3 check.py --staged`. Stage new pages and their index links together. Use plain filenames for ignored local sources, since Markdown file links must resolve in the staged snapshot.
3. **On demand**. Ask for a wiki health check, use `/lint` in Claude Code or `$lint` in Codex. Both use the [same review instructions](.claude/skills/lint/SKILL.md). If skill discovery or symlinks are unavailable, ask the agent to read that file directly. Review findings before approving repairs.

Run `python3 check.py` for the working tree. To add a wiki folder, list it in `FOLDERS` in check.py. The check flags Markdown in other folders, except sources/, hidden folders and files Git ignores. The checker reads single-line metadata (tags may also be a YAML list), inline Markdown file links and the task format in tasks.md. Use English field names even when writing content in another language. It skips URL availability, heading anchors and factual accuracy. Use the agent review for meaning and evidence. After changing the checker, run `python3 -m unittest`.

## Credits

Artur Tyloch describes the workflow in [My LLM wiki started to rot, so I gave it one rule](https://tyloch.biz/posts/llm-wiki-second-brain-rot/). Keep a single dated value for a changing fact and preserve the decisions behind it. The checker flags prose and top-level bullets that do not start with an as-of date under `## Current status`, `## Current state` and `## State`. The agent reviews whether a newer fact supersedes an older one.

The review of frequently loaded instructions draws on Cole Medin’s [second-brain audit](https://github.com/coleam00/skills). This template implements its own checks and hook configuration.

## License

[MIT](LICENSE)
