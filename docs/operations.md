# Running the engine on a schedule

The engine runs on whichever machine has the repo, `.env` and Claude Code: this WSL box while building, and a Mac or Linux server later. The Obsidian vault (its own private GitHub repo) is the UI and the database; Notion is optional (`[storage] backend = "notion"`).

## 0. The Obsidian vault (once)

The vault is a separate private GitHub repo. The engine pulls it before every run and commits + pushes after every `--apply` run; Obsidian syncs the same repo.

```bash
cp -r vault-template ../content-vault
cd ../content-vault && git init -b main && git add -A && git commit -m "init vault"
# GitHub: create an empty PRIVATE repo (no README), then:
git remote add origin <repo url> && git push -u origin main
cd - && .venv/bin/python cli.py export-notion           # dry-run: rows per database (needs NOTION_TOKEN)
.venv/bin/python cli.py export-notion --apply           # writes the notes, then commits + pushes the vault
.venv/bin/python cli.py ping                            # every line OK, last line "syncs with <repo url>"
```

Obsidian: **Open folder as vault** → `../content-vault`. Settings → Community plugins → install **Git** (Vinzent03): turn on "Pull on startup", set "Auto commit-and-sync interval" to 10 minutes. On a phone, clone the same repo with the Git plugin (slower, works).

What you do in the vault: see `Home.md`. In short: add creators, add links (Raw Content note with `Video URL` + `Status: New`, or `cli.py add-url <url> --must-do`), approve ideas, slots and cards by setting their properties, and change Engine Settings values. Don't edit `engine_id` or a card's "Engine data" callout.

Notion formulas and rollups (Review rank, Trend score, Hit rate…) are not copied: plain notes can't recalculate them. weekly-plan then ranks ideas by Fit score and Brand fit.

## 1. Install on a new machine (Mac or Linux)

```bash
git clone <repo> content-engine && cd content-engine     # or copy the folder
scripts/setup.sh                                          # ffmpeg, .venv, yt-dlp, Whisper, hooks, .env
git clone <vault repo url> ../content-vault               # the Obsidian vault (see section 0)
# fill .env: YOUTUBE_API_KEY (recommended), ENGINE_COOKIES_FILE (servers); NOTION_TOKEN only for export-notion
claude setup-token                                        # servers: paste the token into .env as CLAUDE_CODE_OAUTH_TOKEN
.venv/bin/python cli.py ping --claude                     # every line should say OK
```

On a server the browser login for Instagram isn't available. Export `cookies.txt` from a logged-in browser (a secondary account is safer), copy it to the server and set `ENGINE_COOKIES_FILE=/path/cookies.txt`. Cookies expire every few weeks; when Instagram links start returning Needs Input, refresh the file.

## 2. Schedules

| Job | When (local time) | Command |
|---|---|---|
| reschedule | daily 07:30 | `reschedule --apply` |
| news-radar | daily 08:00 | `news-radar --apply` |
| add-url | daily 09:00 | `add-url --from-notion --apply` (Raw Content notes you added, pasted transcripts, scanned rich topics) |
| generate-cards | daily 09:30 | `generate-cards --locked --apply` (also revisions and A/B choices) |
| scan-creators | Thu 20:00 | `scan-creators --apply` |
| weekly-plan | Fri 17:00 | `weekly-plan --apply` |

Edit `scheduling/jobs.txt` to change times or jobs. Set the machine's time zone to Asia/Karachi (`sudo timedatectl set-timezone Asia/Karachi`; on a Mac, System Settings → Date & Time), or shift the hours.

```bash
scheduling/install.sh                       # prints what it would install (systemd on Linux, launchd on Mac)
scheduling/install.sh --apply               # installs
scheduling/install.sh --apply --dry-run-commands   # rehearsal: schedules run, nothing is written to the vault
scheduling/install.sh cron --apply          # crontab instead of systemd
scheduling/install.sh --remove --apply      # uninstall
loginctl enable-linger $USER                # Linux servers: keep timers running while logged out
```

Windows (this dev box): `powershell -ExecutionPolicy Bypass -File scheduling\windows\register-tasks.ps1` prints the tasks; add `-Apply` to register them (they run `wsl.exe … scheduling/run.sh`). The PC must be on.

GitHub Actions (optional, `.github/workflows/scheduled.yml`) runs reschedule, news-radar and weekly-plan, which need no Whisper or cookies. It stays off until you set the repository variable `ENGINE_ACTIONS=on` (plus `VAULT_REPO` = `owner/name` of the vault repo) and the secrets `CLAUDE_CODE_OAUTH_TOKEN` and `VAULT_REPO_TOKEN` (a fine-grained GitHub token with Contents read/write on the vault repo only).

Every scheduled run goes through `scheduling/run.sh`, which:
- runs one copy of each command at a time;
- appends output to `logs/cron/<command>.log` (rotated at 1 MB);
- prunes changesets older than 30 days.

Each run also appends to `logs/runs.jsonl`. `--apply` runs also add a note to the vault's **Run Log** folder, then commit and push the vault (author "Content Engine").

## 3. Notifications (optional, free)

1. Telegram: message @BotFather → `/newbot` → copy the token into `.env` as `TELEGRAM_BOT_TOKEN`. Send your bot any message, then open `https://api.telegram.org/bot<token>/getUpdates` and copy `chat.id` into `TELEGRAM_CHAT_ID`.
   Email instead: set `notify.channel = "email"` in `config/settings.toml` and the `SMTP_*` / `NOTIFY_EMAIL_TO` values.
2. `cli.py settings-set "Notifications" On --apply`. If the row doesn't exist yet, add a row "Notifications | On" to the Engine Settings table.
3. `cli.py notify-test --apply`.

You get one message per `--apply` run that changed something or failed, naming the vault folder to act on.

## 4. Cost and limits

LLM steps run through `claude -p` on your Claude subscription; no API key and no per-call bill. The Run Log's "Est. cost" is the API-equivalent figure Claude Code reports, which is useful for spotting runaway runs. Caps per run are in `config/settings.toml` `[caps]`. Models per task are in `[claude.models]` (Haiku for judging, Sonnet for writing). Prompt results are cached in `cache/llm/`, so a dry-run followed by `--apply` calls Claude once.

## 5. Troubleshooting

| Symptom | Fix |
|---|---|
| `Vault: no vault at …` | Clone the vault repo to `../content-vault`, or set `ENGINE_VAULT` / `[vault] path` |
| `Vault: no note for …` | A page in `config/vault.toml` is missing: restore it from `vault-template/` |
| `git pull failed, running on the local copy` | You and the engine changed the same note. Resolve it in the vault (`git status`), then rerun |
| `git push failed (committed locally…)` | Check the vault remote / token, then `git -C ../content-vault push` |
| `Notion 401` (export-notion only) | NOTION_TOKEN missing or wrong in `.env` |
| `Claude Code isn't signed in` | Run `claude` once and `/login`, or set `CLAUDE_CODE_OAUTH_TOKEN` |
| YouTube "Sign in to confirm you're not a bot" | Log in to YouTube in the browser yt-dlp reads, or set `ENGINE_COOKIES_FILE`; the link becomes Needs Input meanwhile |
| Instagram links all fail | Same as above, for Instagram |
| A scan shows `Scan error` on a creator | The message says why; the next scan retries |
| Something looks wrong after a run | `logs/changeset-<command>-*.json` lists every change; the vault's git history restores a note (`git -C ../content-vault log -p -- "Idea Bank/<note>.md"`) |

Roll back a release: `git revert <squash commit>` on `main`. For schema, see `schema/ROLLBACK.md`.
