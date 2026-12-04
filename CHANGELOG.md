# Changelog

All notable changes. Format: [Keep a Changelog](https://keepachangelog.com), versions tagged per merged phase.

## [Unreleased]

## [0.13.0] - 2026-12-04 (P11 templates + onboarding)

### Added
- `/onboard`: connect an existing Obsidian vault (asks for its path, adds only missing folders) or create one from `vault-template/`, then an interview that fills Brand Profile, Brand Voice & Style Guide and Engine Settings.
- Engine Settings `Timezone` row (overrides `general.timezone`, validated). Rows still marked `[ ]` are skipped.
- `config/notion_ids.example.toml` (blank); used when `config/notion_ids.toml` is absent.

### Changed
- `vault-template/Engine/` notes are blank templates; every user's brand lives only in their own vault. `general.timezone` defaults to UTC; `dna_file` falls back to the blank template.
- Personal data is gitignored: `docs/brand/`, `config/notion_ids.toml`, `schema/snapshots/`. History was rewritten to remove them.

## [0.12.0] - 2026-12-04 (P10 Claude Desktop for non-technical users)

### Added
- `/setup` slash command: install + health check + schedules from Claude Desktop's Code tab, no terminal.
- `scripts/setup.ps1`: Windows-native install (winget: Python, ffmpeg, Git; Claude Code CLI).
- `register-tasks.ps1 -Native`: Windows schedules without WSL; tasks run on battery and catch up missed runs.
- `docs/START HERE.md`: one-page guide for Claude Desktop users.

### Changed
- `setup.sh` installs the Claude Code CLI on macOS if missing. `find_binary` also looks in `~/.local/bin`.
- CLAUDE.md: send new users to `/setup`; Windows Python path.

## [0.11.0] - 2026-12-04 (P9 Obsidian vault)

### Added
- `services/vault.py`: Obsidian vault backend with the Notion client's interface (one note per row, YAML properties, `[[wikilink]]` relations with two-way mirroring, Markdown bodies), plus git pull before runs and commit + push after `--apply` runs.
- `export-notion [--apply]`: one-time read-only copy of every Notion row and page into the vault (formulas and rollups are skipped).
- `vault-template/` starter vault, `config/vault.toml`, `[storage]` / `[vault]` settings (`ENGINE_BACKEND`, `ENGINE_VAULT`).
- Ponytail hard rule in CLAUDE.md.
- Notion-style vault layout: a Bases view file per database, Home dashboard, Notion CSS snippet, property types.

### Changed
- Default backend is the vault; `migrate-schema` is a no-op there. Notifications name the vault folder. GitHub Actions checks out the vault repo (`VAULT_REPO`, `VAULT_REPO_TOKEN`). `pyyaml` added. Slash commands and docs point at the vault.

## [0.10.1] - 2026-10-29 (setup fix)

### Added
- `docs/setup-guide.pdf`: 3-page setup guide.

### Fixed
- `scripts/setup.sh` finds Claude Code the same way the engine does (it wrongly said "claude CLI not found" when using the VS Code extension's binary).

## [0.10.0] - 2026-10-28 (P8 scheduling, notifications, hardening)

### Added
- `scheduling/`: jobs table, `run.sh` (locking, log rotation), `install.sh` for systemd, launchd and cron (dry-run by default), Windows Task Scheduler script, optional GitHub Actions workflow.
- Notifications via Telegram or email (`services/notify.py`, Engine Settings "Notifications", `notify-test`).
- `docs/operations.md`; README "Your week in Notion".

### Changed
- `scripts/setup.sh` supports macOS and Linux.
- Clearer error when a database ID is missing.

## [0.9.0] - 2026-10-28 (P7 approval + reschedule)

### Added
- `reschedule`: Postponed → next open slot with Original date and Date history, card kept, Approval back to Pending; Rejected → slot released; Approved + Script Chosen → Ready to Post.
- `/reschedule` slash command.

### Changed
- `weekly-plan` ignores Rejected rows when counting taken slots (shared `week_openings`).

## [0.8.0] - 2026-10-28 (P6 news radar)

### Added
- `news-radar`: RSS/Atom feeds (`config/feeds.toml`), lookback window, dedupe, `news_judge.v1`, daily cap, News Candidates with Approval Pending; Approved candidates become ideas (Origin News) with a Raw Content provenance row; Rejected never do.
- `services/news.py`; `/news` slash command.

## [0.7.0] - 2026-10-28 (P5 content cards)

### Added
- `generate-cards --locked` / `generate-card`: Variation A and B (different hook families and angles), B-roll and on-screen text, per-platform captions and titles, thumbnail concepts, originality check, Chosen variation → Script Chosen, feedback → next version with edited lines kept and history (Previous version, Superseded).
- Prompts `script_variations.v1`, `captions.v1`, `similarity_judge.v1`; `services/cards.py`.
- `settings-set` command; Engine Settings overrides for "Production extras" and "Default length (s)".
- `/cards` slash command; `/plan-week` now wraps `weekly-plan`.

### Changed
- Production extras On in Engine Settings; CLAUDE.md rule 7 follows that setting.

## [0.6.0] - 2026-10-28 (P4 weekly plan)

### Added
- `weekly-plan`: slot maths from cadence, fill order Must-Do → approved news → creator ideas, topic locking, Suggested post date (slot date + offset, configurable base), Weekly Plans page, idempotent re-runs, Must-Do overflow reporting.
- `services/slots.py`.

## [0.5.0] - 2026-10-28 (P3 creator scan)

### Added
- `scan-creators`: baselines (median of last N, respects Lock baseline), Engine trend score from configurable weights/caps/thresholds, rich topics via `trend_judge.v1`, recurrence across creators, Scan error on failure.
- `services/trend.py`, `services/sources.py` (YouTube Data API or yt-dlp; Instagram/TikTok via yt-dlp).
- `add-url --from-notion` turns scanned rich topics into ideas (Origin = Creator scan, Rich topic ticked).

### Changed
- A failed fetch for a non-Must-Do link creates the Raw Content row only (Needs Input), as the original /add-url did; Must-Do links also get a Needs Input idea.

## [0.4.0] - 2026-10-28 (P2 Must-Do URLs + brand fit)

### Added
- `add-url`: Must-Do priority, canonical-URL dedupe, Needs Input on fetch failure with resume from a pasted transcript (`--from-notion`), topic merge/flag, brand fit + fit score, outline-only idea pages.
- `score`: brand fit 0–10, reason, pass/fail (threshold from Engine Settings), transformative angle, fit score.
- Prompts `idea_extract.v1`, `brand_fit.v1`; `services/brand.py`, `services/ingest.py` (fetch cache in `raw/fetch/`), `services/props.py`.
- `tools/fetch.py` uses `ENGINE_COOKIES_FILE` (cookies.txt) when set, for servers without a browser.

### Changed
- `/add-url` and `/score` slash commands call the CLI.

## [0.3.0] - 2026-10-28 (P1 Notion schema)

### Added
- `migrate-schema`: diffs `schema/target.json` against live Notion and adds only what is missing (databases, properties, select options, Engine Settings rows, Brand Profile sections). Dry-run by default; idempotent.
- Notion databases: Run Log, News Candidates, Weekly Plans. New properties on Content Creators, Raw Content, Idea Bank, Content Plan, Scripts.
- `schema/ROLLBACK.md`, pre/post-P1 snapshots, manual view checklist (`migrate-schema --views`).

## [0.2.0] - 2026-10-28 (P0 foundation)

### Added
- `cli.py` with dry-run by default and `--apply` for writes; `ping`, `settings-check`, `snapshot-schema`.
- `services/notion.py`: Notion REST client (API 2025-09-03), rate-limited, retries with backoff and Retry-After, read-only unless `--apply`, clear error hints.
- `services/claude.py`: versioned prompt files run through `claude -p`, JSON-schema validated, cached, cost/tokens tracked.
- `services/settings.py`: `config/settings.toml` defaults + Engine Settings page overrides, with the source of each value.
- `services/plan.py` ChangeSet (dry-run table, saved JSON, conflict-safe apply); `services/runlog.py` (local JSONL + Notion Run Log row).
- Secret-scan pre-commit hook; `.env.example`; `tests/` with Notion and Claude fakes.

### Changed
- Tests moved to `tests/`; CLAUDE.md gains the CLI, conventions and git workflow.
- Files sorted into directories: `tools/` (fetch.py, engine.py), `docs/` (getting started, brand DNA, Notion page sources, setup, Cowork), `scripts/setup.sh`.

## [0.1.0] - 2026-10-28
- Baseline import of engine v2: `fetch.py`, `engine.py`, slash commands, Notion page sources.
