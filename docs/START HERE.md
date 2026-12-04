# Start here: the Content Engine in Claude Desktop

No terminal needed. You type short commands to Claude; Claude runs the engine for you. Your ideas, plans and scripts show up in Obsidian, and that's where you approve them.

## One-time setup (about 30 min, mostly downloads)

1. Install **Claude Desktop** (claude.ai/download) and sign in.
2. Install **Obsidian** (obsidian.md) and **Firefox**. In Firefox, log in to Instagram (a second account is fine).
3. Put the **Content Engine** folder somewhere easy, e.g. your Desktop.
4. In Claude Desktop, open the **Code** tab, choose **Open folder**, and pick the `engine` folder.
5. Type **`/setup`** and press Enter. Claude installs everything and checks it. If it asks you to do something (a sign-in window, one line to paste), do it, then type `/setup` again.
6. When Claude asks about **daily automatic runs**, say yes. They run while your computer is on.
7. Type **`/onboard`**. Claude asks whether you already have an Obsidian vault (then it asks for the folder) or creates a new one, and then interviews you about your brand, audience, topics and voice (about 15 min). Have 3–5 of your own scripts ready to paste. You can stop and run `/onboard` again later; it picks up where you left off.

## Your week

| When | Done for you automatically | You do |
|---|---|---|
| Any time | | Type `/add-url <link>` in Claude Desktop (add `must-do` to force it into next week) |
| Every morning | News, new ideas, content cards | In Obsidian: approve news and ideas you like |
| Friday 17:00 | Next week's plan | In Obsidian: set each slot Approved / Postponed / Rejected |
| After the plan | Cards A and B for each slot | Pick A or B, or write Feedback + "Needs revision" |
| Daily | Approved + chosen → **Ready to Post** | Post it, set Status = Posted |

Other commands: `/cards`, `/plan-week`, `/news`, `/score`, `/reschedule`. Type `/` in Claude Desktop to see them all.

## When something goes wrong

| Problem | Fix |
|---|---|
| Links stop fetching | Type `/setup` again (it updates the downloader) |
| Instagram links fail | Log in to Instagram in Firefox again |
| Anything else | Tell Claude what you saw, in your own words |
