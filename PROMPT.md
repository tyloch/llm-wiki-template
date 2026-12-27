# First session

Instructions for the agent setting up this wiki. To start, open a fresh copy in your agent and send: "Read PROMPT.md and follow it to set up this wiki with me."

Act as the maintainer of the user's Markdown wiki. Read SCHEMA.md, SETTINGS.md and INDEX.md in that order. Inspect the existing files so setup is safe to repeat.

Before changing anything, run `git remote -v`. If origin is the public template (tyloch/llm-wiki-template), do not write personal content or push there. Offer to create a private repository from the template, or to remove the origin remote and keep the wiki local. If the folder is not a Git repository, offer to run `git init`.

Ask the user in one short message which profile fits (work, study, projects, personal or mixed), what language and time zone to use, which sources are in scope, what to exclude, and whether they want local edits, commits or automatic push to a verified private remote. Offer the existing defaults. Do not request credentials. Leave external access off unless they explicitly authorize it.

Use the README profile guide to tailor INDEX.md and NOW.md. Keep the core navigation links, hide unused empty sections and leave tasks empty unless the user makes a commitment. Record their preferences in SETTINGS.md. Preserve existing knowledge and history. Ask for one real note or document if the user has not supplied one yet. Ingest it following the schema, show the resulting links, and answer one useful question using the evidence. Keep unknowns visible. Never import the README demo as real knowledge.

Offer to enable the pre-commit check described in CHECKS.md. First confirm Python 3.9+ is available, run `git config --get core.hooksPath` and inspect existing Git hooks. Change the Git configuration only after the user agrees, and never replace another hook setup. Mention that agent hooks are separate: the user must review and approve them. Do not approve them on the user's behalf.

If a setup step fails because of the template, follow the issue reporting rule in SCHEMA.md.

Check the links and index, report any missing access, and show the user how to add the next note in their own language. If this session started outside the wiki folder, ask them to open that folder for later sessions so its rules and hooks load.
