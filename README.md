# Content Engine

An Obsidian vault (its own private GitHub repo, synced both ways) is the UI and the approval surface. Claude does the work. Notion still works as a backend (`[storage] backend = "notion"`); setting up the vault: [docs/operations.md §0](docs/operations.md). This repo holds the engine: the URL fetcher, the engine CLI, versioned prompts and the schedules.

- **Not technical? Use Claude Desktop:** [docs/START HERE.md](docs/START%20HERE.md).
- **New here / first install:** see [docs/getting-started.md](docs/getting-started.md) (install, Notion phase 0, the phase 1 done test).
- **Rules every run follows:** [CLAUDE.md](CLAUDE.md).
- **Where the build is:** [PROGRESS.md](PROGRESS.md) · [CHANGELOG.md](CHANGELOG.md).

## Your week in the vault

| When | The engine (scheduled) | You (in Obsidian) |
|---|---|---|
| Any time | | Paste a must-do link: `/add-url must-do <url>`, or add a Raw Content row (Status New, Priority Must-Do) |
| Daily 08:00 | News radar → **News Candidates** (Pending) | Set Approval = Approved on the ones worth covering |
| Daily 09:00 | Your Raw Content rows, pasted transcripts and scanned rich topics → **Idea Bank** with brand fit | Shortlist / approve ideas; paste transcripts for Needs Input |
| Thursday | Creator scan → trend scores, rich topics | Set State = Active on creators to follow |
| Friday 17:00 | **Weekly plan**: Must-Do → approved news → best creator ideas; topics locked | Review the Weekly Plans page; set Approval per slot (Approved / Postponed / Rejected) |
| Daily 09:30 | **Content cards** (A/B, captions, thumbnails) for locked topics | Pick A or B (Chosen variation), or write Feedback + Needs revision |
| Daily 07:30 | Postponed → next open slot; Approved + chosen → **Ready to Post** | Post it, set Status = Posted |

Running it on a server, schedules and notifications: [docs/operations.md](docs/operations.md).

## Layout

| Path | What |
|---|---|
| `cli.py` | The engine CLI (single entry point) |
| `commands/` | One module per CLI command |
| `services/` | Vault (Obsidian), Notion, Claude, settings, ChangeSet, Run Log, retries |
| `prompts/` | Versioned prompts (`<name>.v<N>.md` + `.schema.json`) |
| `config/` | `settings.toml` defaults, `vault.toml`, `notion_ids.example.toml` (copy to `notion_ids.toml`, gitignored, for the Notion backend) |
| `vault-template/` | Starter Obsidian vault (folders, Engine Settings, Brand pages, Home) |
| `schema/` | Notion schema target, snapshots, rollback notes |
| `tools/` | Standalone helpers: `fetch.py` (link fetcher), `engine.py` (dedupe key, similarity) |
| `scripts/` | `setup.sh`, git hooks, secret scan |
| `scheduling/` | `jobs.txt`, `run.sh`, `install.sh` (systemd/launchd/cron), Windows tasks |
| `docs/` | Getting started, brand DNA, Notion page sources, setup checklists, Cowork |
| `.claude/commands/` | Slash commands for Claude Code |
| `tests/` | `pytest` suite |
| `raw/ tmp/ cache/ logs/` | Runtime files (gitignored) |

## Setup for the engine CLI

```bash
cp .env.example .env                       # see comments in the file (NOTION_TOKEN only for export-notion)
.venv/bin/pip install -r requirements.txt
git config core.hooksPath scripts/hooks    # secret scan + tests before each commit
.venv/bin/python -m pytest                 # should end with "passed"
.venv/bin/python cli.py ping               # vault folders, pages and git remote
.venv/bin/python cli.py settings-check     # merged settings and where each came from
```

## How it runs

| Step | Command | Writes to the vault |
|---|---|---|
| Check | `cli.py ping [--claude]` | never |
| Settings | `cli.py settings-check` | never |
| Schema snapshot | `cli.py snapshot-schema --label <x>` | never (local files) |
| Schema migration | `cli.py migrate-schema [--views]` | additive schema changes |
| Add links | `cli.py add-url <url…> [--must-do]` or `--from-notion` | Raw Content + Idea Bank |
| Brand fit | `cli.py score` | Idea Bank scores |
| Creator scan | `cli.py scan-creators`, then `cli.py add-url --from-notion` turns rich topics into ideas | Creators, Raw Content |
| Weekly plan (Fridays) | `cli.py weekly-plan` | Content Plan, Weekly Plans |
| Content cards | `cli.py generate-cards --locked` | Scripts (= content cards) |
| Change a setting | `cli.py settings-set "Production extras" On` | Engine Settings |
| News radar (daily) | `cli.py news-radar` | News Candidates, approved → ideas |
| Approvals (daily) | `cli.py reschedule` | Content Plan |
| Test notifications | `cli.py notify-test` | never (sends a message with `--apply`) |

Every command is a **dry-run unless you add `--apply`**. A dry-run prints what would change and saves it to `logs/changeset-*.json`. Re-running a command never duplicates rows. Each run is logged to `logs/runs.jsonl` (and to the Notion Run Log with `--apply`).

LLM steps call headless Claude Code (`claude -p`) on your Claude subscription, so no API key is needed. The cost shown in the Run Log is the API-equivalent figure Claude Code reports, not a bill.

## Roll back a phase

1. `git revert <squash commit of the phase>` on `main`.
2. If the phase changed Notion schema, follow `schema/ROLLBACK.md` for that phase (snapshots in `schema/snapshots/`).
