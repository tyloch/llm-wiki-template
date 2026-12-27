# LLM Wiki Template

Turn scattered documents and conversations into a linked Markdown wiki maintained by a coding agent. Ask "Who owns the pilot, and why did the date change?" and follow the answer back to the original evidence.

Inspired by Andrej Karpathy's *LLM Wiki* pattern. Works with a text editor, Git and a file-aware assistant.

## Start a private wiki

1. Paste this prompt into Codex, Claude Code or another agent that can run commands and edit files:

   ```text
   Set up a private wiki for me from the template https://github.com/tyloch/llm-wiki-template

   Ask me for a name and a local folder. If the GitHub CLI is signed in, create a new private repository from the template and clone it. Otherwise clone the template and remove its origin remote so the wiki stays local. Then read PROMPT.md in the new folder and follow it.
   ```

   The agent asks about your [profile](#choose-a-profile), language, sources and Git preferences, then offers to enable the commit check. See [the full instructions](PROMPT.md).

   **Prefer to copy it yourself?** Choose **Use this template → Create a new repository** on GitHub, select **Private** and clone it. Open the folder in your agent and send `Read PROMPT.md and follow it to set up this wiki with me.`
2. Open the new folder in your agent for all later sessions so it loads the wiki's rules.
3. Add a document you can share with your assistant to `sources/` or paste a dated note. Ask the agent to ingest it. Raw files stay local by default. **Summaries, links and names can still enter Git history.** Review changes before publishing.
4. Open [the index](INDEX.md) to browse or [the dashboard](NOW.md) to plan.

## Try it in a disposable copy

Send these messages in order. All details are fictional.

> Note from the 2026-04-02 review. We chose a limited pilot for Project Lantern to keep support manageable. Riley owns the pilot. Launch is scheduled for 2026-05-12.

> Update from the 2026-04-08 review. Riley moved the Lantern launch to 2026-05-19 because the test lab is booked. Add a P2 task for me to confirm lab access by 2026-05-05.

> When is Lantern launching, what changed and why? Cite both reviews.

Expect one project page with May 19 as the current date, both dated decisions in its history and one checkbox in [tasks](tasks.md). Ask for a lint review to check the links.

![Rendered Markdown preview of Project Lantern showing the May 19 launch, both review decisions and the open lab access task](assets/project-lantern.png)

## Everyday requests and skills

Ask in plain language or use one of the six skills from the wiki folder. Claude Code uses `/` and Codex uses `$`. Add your request after the skill name.

| Claude Code | Codex | What happens |
| --- | --- | --- |
| `/note Riley approved the pilot today` | `$note Riley approved the pilot today` | Records the statement and links it from today's journal |
| `/ingest sources/brief.md` | `$ingest sources/brief.md` | Summarizes the source, updates related pages and skips unchanged inputs |
| `/query Why did Lantern move?` | `$query Why did Lantern move?` | Answers with dated evidence and leaves files unchanged |
| `/triage Can I review the brief by Friday?` | `$triage Can I review the brief by Friday?` | Checks commitments and drafts a reply. Waits for approval before adding a task |
| `/daily-sync` | `$daily-sync` | Reviews new inputs once and refreshes the journal and dashboard |
| `/lint` | `$lint` | Reports wiki issues and asks before making repairs |

Daily sync runs on request and uses only sources enabled in [settings](SETTINGS.md). It may ask how far back to look on the first run.

Both agents share the [same workflows](SCHEMA.md#workflows). Codex uses relative symlinks in `.agents/skills/` to the skills in `.claude/skills/`. If your checkout or agent doesn't support skill discovery, ask in plain language, for example `Ingest sources/brief.md`.

## Choose a profile

Profiles guide the agent during setup. Mix them freely. Only create pages you use.

| Profile | Start with | Example request |
| --- | --- | --- |
| Work | Meetings, people, projects | Which decisions still need sign-off? |
| Study | Courses, topics, notes | Compare my lecture notes with chapter 3. Cite page numbers and quiz me on the differences. |
| Projects | Projects, ideas, journal | What did we try in the prototype and why did we change direction? |
| Personal | Journal, topics, notes | Group my gardening observations by season and flag gaps in the evidence. |

For a private journal, check your assistant's data handling before sharing sensitive material. Git ignore rules do not limit what an assistant can read.

## Use with Obsidian

You can open the folder as an Obsidian vault. In **Settings → Files and links**, turn off **Use `[[Wikilinks]]`** and set **New link format** to **Relative path to file**.

## Optional checks

| When | What it does | How to enable |
| --- | --- | --- |
| After edits | Warns about formatting and undated facts | Approve the project hooks in Claude Code or Codex |
| Before commits | Rejects commits with structural errors | Accept the offer during setup or enable it manually |
| On demand | Reviews contradictions, stale facts and evidence | Ask for a wiki health check |

The first two need Python 3.9+. See [setup, limits and customization](CHECKS.md).

## Report a problem

If the setup, checks or instructions misbehave, ask your agent to report it or [open an issue](https://github.com/tyloch/llm-wiki-template/issues). Issues are public. The agent is told to leave out your wiki content and show you the text before submitting.

## Credits

Artur Tyloch describes the workflow in [My LLM wiki started to rot, so I gave it one rule](https://tyloch.biz/posts/llm-wiki-second-brain-rot/). Keep a single dated value for a changing fact and preserve the decisions behind it. The checker flags prose and top-level bullets that do not start with an as-of date under `## Current status`, `## Current state` and `## State`. The agent reviews whether a newer fact supersedes an older one.

The review of frequently loaded instructions draws on Cole Medin’s [second-brain audit](https://github.com/coleam00/skills). This template implements its own checks and hook configuration.

## License

[MIT](LICENSE)
