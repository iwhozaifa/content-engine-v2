# Content Engine

The engine reads and writes the notes in this vault. You fill in the parts below; it does the rest.
Every engine run pulls this repo first and commits + pushes what it changed.

## What you fill in

| Where | What |
|---|---|
| [[Engine/Engine Settings]] | Thresholds, cadence, switches. Change the Value column; the next run uses it. |
| [[Engine/Brand Profile]] | Niche, audience, pillars. Fill every ⚠️ CREATOR INPUT REQUIRED section. |
| [[Engine/Brand Voice & Style Guide]] | How scripts sound. "Rules learned" is mandatory for the engine. |
| `Content Creators/` | One note per creator to scan (see below). |
| `Raw Content/` | A link to process: a note with `Video URL`, `Status: New` (and `Priority: Must-Do` if it must go in), then `cli.py add-url --from-notion`. Or run `cli.py add-url <url> --must-do`. |
| `Idea Bank/`, `Content Plan/`, `Scripts/`, `News Candidates/` | Approvals are yours: set `Status` / `Approval` / `Chosen variation` on the notes the engine creates. |

## New creator note (Content Creators/<Name>.md)

```yaml
---
Name: Creator Name
Platform: YouTube
Profile URL: https://www.youtube.com/@handle
State: Active
---
```

## New link note (Raw Content/<anything>.md)

```yaml
---
Title: Why most AI freelancers stall
Video URL: https://www.instagram.com/reel/abc123/
Status: New
Priority: Must-Do
---
```

Property names match the old Notion columns, so an exported note is the best example to copy.
Never edit `engine_id`, and never edit the "Engine data" callout on a card.
