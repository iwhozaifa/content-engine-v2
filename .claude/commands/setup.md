---
description: One-time install and health check of the engine on this computer (safe to re-run; also the fix when links stop fetching)
---

The user is not technical. Say what each step does in one plain line, never paste raw logs unless asked, and end with a ✓/✗ table where every ✗ has a one-line fix.

1. Detect the OS (`uname -s`; on Windows the shell is Git Bash and reports `MINGW…`/`MSYS…`).
2. Install (takes 5–20 min the first time; tell the user before starting):
   - **Mac:** if `brew` is missing, stop and ask the user to paste the one-line install from https://brew.sh into Terminal, then run `/setup` again. Otherwise run `scripts/setup.sh`.
   - **Windows:** `powershell -ExecutionPolicy Bypass -File scripts/setup.ps1`.
3. Python from here on: `.venv/bin/python` (Mac) or `.venv/Scripts/python.exe` (Windows).
4. Checks: `cli.py ping --claude`, then `cli.py settings-check`.
   - claude CLI "isn't signed in": ask the user to open Terminal (Mac) or PowerShell (Windows), type `claude`, follow the browser login, then type `/exit` and run `/setup` again.
   - Vault missing: expected on a first install; `/onboard` (step 7) connects or creates it. Skip the other vault ✗ until then.
   - Git push asks for GitHub sign-in: that browser window is expected once; let them finish it.
5. Optional keys: if the user pastes a value (YouTube API key, Telegram token), write it into `.env` for them. Never echo secrets back.
6. Schedules (ask "Turn on the daily automatic runs on this computer?" first; they run only while the computer is on):
   - **Mac:** `scheduling/install.sh --apply`.
   - **Windows:** `powershell -ExecutionPolicy Bypass -File scheduling/windows/register-tasks.ps1 -Native -Apply`.
7. Reply: the ✓/✗ table. If no vault is connected yet, or the vault's `Engine/Brand Profile.md` still contains `[ ]`, say "Next: `/onboard` connects your Obsidian vault and asks about your brand (about 15 min)" and offer to start it now. Otherwise: "Next: paste a link with `/add-url <link>`."
