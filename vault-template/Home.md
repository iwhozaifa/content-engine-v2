---
cssclasses:
  - wide
---
# Content Engine

> [!note] How this works
> The engine reads and writes the notes in this vault; approvals are yours. Every engine run pulls this vault from GitHub first, and every `--apply` run commits and pushes what it changed.

**Engine** · [[Engine/Engine Settings|⚙️ Engine Settings]] · [[Engine/Brand Profile|🧬 Brand Profile]] · [[Engine/Brand Voice & Style Guide|🎙️ Brand Voice & Style Guide]]

## 📅 Content Plan

![[Content Plan/Content Plan.base#Awaiting approval]]

![[Content Plan/Content Plan.base#Calendar]]

## 🎬 Content cards

![[Scripts/Scripts.base#Cards]]

## 💡 Idea Bank

![[Idea Bank/Idea Bank.base#Slot pool]]

## 📰 News

![[News Candidates/News Candidates.base#Pending]]

## 📥 Inbox

![[Raw Content/Raw Content.base#Inbox]]

## 🧑‍💻 Creators

![[Content Creators/Content Creators.base#Active]]

## 📚 Libraries

[[Hook Library/Hook Library.base|🪝 Hook Library]] · [[CTA Bank/CTA Bank.base|📣 CTA Bank]] · [[Weekly Plans/Weekly Plans.base|🗓️ Weekly Plans]] · [[Run Log/Run Log.base|🧾 Run Log]]

---

> [!tip]- Add a link to process
> New note in `Raw Content/` with these properties, then run `cli.py add-url --from-notion --apply` (or wait for the 09:00 run). Faster: `cli.py add-url <url> --must-do --apply`.
> ```yaml
> Title: Why most AI freelancers stall
> Video URL: https://www.instagram.com/reel/abc123/
> Status: New
> Priority: Must-Do
> ```

> [!tip]- Add a creator to scan
> New note in `Content Creators/`:
> ```yaml
> Name: Creator Name
> Platforms: [YouTube]
> Profile URL: https://www.youtube.com/@handle
> State: Active
> ```

> [!tip]- Approve things
> | Where | Set |
> |---|---|
> | Idea Bank | `Status` → Approved |
> | Content Plan | `Approval` → Approved / Postponed / Rejected |
> | Scripts (cards) | `Chosen variation` → A or B; or `Feedback` + `Status` → Needs revision |
> | News Candidates | `Approval` → Approved |

> [!warning]- Don't edit
> `engine_id` (hidden) and a card's "Engine data" block. Property names match the old Notion columns; copy an existing note when in doubt.
