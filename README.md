# LLM Wiki Template

Turn scattered documents and conversations into a linked Markdown wiki maintained by a coding agent. Ask "Who owns the pilot, and why did the date change?" and follow the answer back to the original evidence.

Inspired by Andrej Karpathy's *LLM Wiki* pattern. Works with a text editor, Git and a file-aware assistant. You can also open the folder as an Obsidian vault.

## Start a private wiki

1. On GitHub choose **Use this template → Create a new repository**. Select **Private** and clone your new repository. Alternatively, unpack a source ZIP and run `git init` in the extracted folder.
2. Open that folder in Codex or Claude Code. Paste the [setup prompt](PROMPT.md). For other agents, point them at [SCHEMA.md](SCHEMA.md).
3. Add a document you can share with your assistant to `sources/` or paste a dated note. Ask the agent to ingest it. Raw files stay local by default. **Summaries, links and names can still enter Git history.** Review changes before publishing.
4. Open [the index](INDEX.md) to browse or [the dashboard](NOW.md) to plan.

## Try it in a disposable copy

Send these messages in order. All details are fictional.

> Note from the 2026-04-02 review. We chose a limited pilot for Project Lantern to keep support manageable. Riley owns the pilot. Launch is scheduled for 2026-05-12.

> Update from the 2026-04-08 review. Riley moved the Lantern launch to 2026-05-19 because the test lab is booked. Add a P2 task for me to confirm lab access by 2026-05-05. My estimate is 2h.

> When is Lantern launching, what changed and why? Cite both reviews.

Expect one project page with May 19 as the current date, both dated decisions in its history and one checkbox in [tasks](tasks.md). Ask for a lint review to check the links.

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
