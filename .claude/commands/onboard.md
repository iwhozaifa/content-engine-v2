---
description: Connect your Obsidian vault (or create one), then a short interview that fills your Brand Profile, voice and settings
---

The user is not technical. Plain words, 1–3 questions per message, offer examples, accept short answers. Python is `.venv/bin/python` (Mac) or `.venv/Scripts/python.exe` (Windows). Input: $ARGUMENTS may name one part to redo ("vault", "brand", "voice", "settings").

## Part 1: the vault (the engine's database, opened in Obsidian)

Ask: "Do you already have an Obsidian vault for the Content Engine?"

**Yes, connect it**
1. Ask for the folder path. Tell them how to find it: in Obsidian, the vault switcher (bottom left) → Manage vaults → "Show in system explorer/Finder", then copy the path. Accept Windows paths (`C:\Users\…`) as they are.
2. Check the folder exists. If not, say so and ask again.
3. Copy from `vault-template/` only what is missing (folders and notes). Never overwrite or delete anything in their vault. List what you added.

**No, create one**
1. Ask where (suggest `Documents/content-vault`). The folder must not exist yet or be empty.
2. Copy all of `vault-template/` there and run `git init` in it.
3. Optional, and only if they want sync across devices: ask for the URL of an empty **private** GitHub repo, then `git remote add origin <url>`. Skipping is fine; the engine works without it.
4. Tell them: Obsidian → "Open folder as vault" → pick that folder.

**Both:** write `ENGINE_VAULT=<path>` into `.env` (replace the existing line; keep the rest of the file), then run `cli.py ping`. Show the vault lines as ✓/✗. Fix ✗ before Part 2.

## Part 2: the interview (only notes that still contain `[ ]`)

Read `Engine/Brand Profile.md`, `Engine/Brand Voice & Style Guide.md` and `Engine/Engine Settings.md` in the vault. Skip a whole part if its note has no `[ ]` left, unless $ARGUMENTS asks to redo it. Ask in this order, one section at a time:

1. **You and your brand** → Brand Profile §1–2: name, brand name, niche, market, languages, who you are, what you want to be known for, what makes you different, what you never want to become.
2. **Your audience** → §3: who they are, their pains, their goals, how much they already know.
3. **Your topics** → §4 pillars: 3–5 topics with a % each (must add up to 100; suggest a split if they're unsure). §5 content jobs (suggest Reach 50 / Trust 35 / Conversion 15).
4. **Where you are now** → §6–7: current phase, what to post for now, how many videos a week, usual length.
5. **Look** (optional) → §9 colors and fonts. "Skip" is fine.
6. **Limits** → §10 and the end sections: topics to avoid, 3 on-brand and 3 off-brand idea examples.
7. **Your voice** → Voice guide: voice in one line, language mix, words you use and avoid, extra dos/don'ts, your DM keyword or offer for Conversion CTAs. Then ask them to paste 3–5 scripts they wrote themselves (the biggest lever on quality); "later" is fine.
8. **Settings** → timezone (offer their city's zone name, e.g. Europe/London), niches in scope (= the pillars), platforms they post on. Write each with `cli.py settings-set "<row>" "<value>"`, check the dry-run, then the same with `--apply`.

Rules:
- Write only what they said, in their words, tidied. Never invent results, numbers, stories or proof (CLAUDE.md rule 3). Leave `[ ]` where they skipped.
- Before saving each note, show the filled section(s) and ask "Save this?". On yes, edit the note in the vault (keep its frontmatter and `engine_id`), set "Last updated" to today, and add a change-log line "filled by /onboard".
- If they stop halfway, save what's confirmed; `/onboard` resumes from the first `[ ]`.

## Finish

Run `cli.py settings-check` (expect no errors for the rows they filled) and `cli.py ping`. Reply with a ✓ table of what's filled and what's still open, then: "Next: paste a link with `/add-url <link>`."
