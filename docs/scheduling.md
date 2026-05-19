# Scheduling

How to make the toolkit run automatically — for example, "triage my inbox every weekday at 9am so it's ready when I sit down."

## Why you'd want this

Most of the value of inbox triage is that it happens before you think to ask for it. You sit down at your desk, open Claude, and there's already a clean summary waiting: high-priority items at the top, noise filtered out, autopilot replies queued.

You can absolutely just say "handle my inbox" every morning by hand — that works fine. But scheduling has two benefits:

1. **It's there when you sit down**, so you start the day with a triaged inbox instead of an overflowing one.
2. **You don't have to remember.** Mornings where you skip the manual triage because you got pulled into a meeting are exactly the mornings you most needed it.

## The two options

The setup wizard offers two ways of running the triage automatically. The trade-off comes down to whether you want full Claude-powered drafting in the scheduled run, or just a fast filter you can review on your own time.

### Option 1: Cron

**Cron** (rhymes with "John") is a tool built into every Mac for running commands on a schedule. It's been around for fifty years. It runs locally on your Mac — no Claude Code session needed, no internet required (beyond what Apple Mail itself needs to fetch new mail).

**Best for:** simple triage you can review on your own time. The cron job runs the inbox-triage skill, applies your priority rules from the profile, and writes the triaged summary to a log file you can open in any text editor when you're ready.

**Limitation:** can't do drafting. Drafting requires a running Claude Code session to call the language model. Cron is just running a Python script on your Mac, so it can sort and filter but can't write replies. If you want auto-drafted replies waiting for you, use Option 2.

**What the output looks like:** a text file (e.g., `~/Library/Logs/apple-mail-triage.log`) appended to on each run, with timestamps and the triaged list. Easy to scan, easy to grep, easy to delete.

### Option 2: Claude Code scheduled task

**Claude Code scheduled tasks** are a Claude Code feature that runs a full Claude agent on a schedule. The agent has access to your skills, your profile, and the language model — so it can do everything you'd do interactively, including drafting.

**Best for:** the full triage + drafting workflow. The scheduled agent triages your inbox, drafts replies for anything that needs one, and saves the drafts to Apple Mail's Drafts folder. You sit down, open Drafts, scan, hit send.

**Limitations:**

- **Your Mac has to be online and awake** at the scheduled time. Sleeping Macs don't run scheduled tasks.
- **Claude Code has to be available** — meaning your Claude subscription is active and the Claude Code service is reachable.
- It consumes some of your Claude usage allowance on every run, the same as any interactive task would.

**What the output looks like:** drafts in your Apple Mail Drafts folder, plus a triage summary you'll see the next time you open Claude Code.

### Which should you pick?

Honest answer: most people want **Option 2** (Claude Code scheduled task), because the whole point of the toolkit is the drafting. Cron is useful as a fallback if you want a lightweight version that doesn't depend on Claude availability, or if you want the triaged log file to feed into other tools you've built yourself.

The wizard explains the trade-off and lets you pick. You can change your mind later — just re-run the wizard with `--schedule-routine`.

## Setting it up manually (if you skipped the wizard step)

### Cron

If you want to set up cron yourself without re-running the wizard, here's the recipe.

Open the Terminal app and type:

```
crontab -e
```

`crontab` (cron table) is the list of scheduled commands cron will run. `crontab -e` opens that list in a text editor. It's usually a barebones editor called `vi` — if you haven't used it before, the survival commands are:

- Press `i` to start typing
- Type or paste your line
- Press `Esc` to stop typing
- Type `:wq` and press Enter to save and quit
- (Or `:q!` to quit without saving if you panic)

Add this line:

```
0 9 * * 1-5 /usr/bin/python3 /Users/<yourname>/.claude/skills/apple-mail-toolkit/skills/apple-mail-inbox-triage/scripts/inbox_triage.py >> /Users/<yourname>/Library/Logs/apple-mail-triage.log 2>&1
```

Replace `<yourname>` with your actual Mac username (the folder name in `/Users/`).

In plain English, this line means:

- **`0 9 * * 1-5`** — at minute 0 of hour 9 (so 9:00 AM), every day of the month, every month, on weekdays (Monday=1 through Friday=5).
- **`/usr/bin/python3 …inbox_triage.py`** — run the Python script that does the triage.
- **`>> …apple-mail-triage.log`** — append the output to a log file.
- **`2>&1`** — also capture any errors in the same log file (useful for troubleshooting).

Save, quit, and you're set. The next weekday at 9:00 AM, cron will run the triage and log the result.

**Permission gotcha.** The first time cron tries to read Apple Mail, macOS may pop up the scripting-permission dialog described in [permissions.md](permissions.md) — but pop it up on whichever screen happens to be active at 9 AM, which you may not see. Best practice: after setting up cron, manually run the script once from Terminal so the dialog appears and you can click OK. Then the cron run will work silently from then on.

### Claude Code scheduled task

In a Claude Code session, you can use the `/schedule` slash command to set up a recurring agent. The command will ask you for:

- **A schedule** — e.g., "9am every weekday" or a cron-style expression
- **A prompt** — what you want the agent to do. For inbox triage, something like: `"Run apple-mail-inbox-triage on my AscendX workspace, then draft replies for anything high-priority that needs one."`
- **A name** — for your reference, e.g., `"Morning inbox"`

Claude Code stores the schedule and runs the prompt at the scheduled times, fully autonomously. Drafts land in Apple Mail's Drafts folder; you'll see a notification in Claude Code that the run completed.

The wizard sets all this up for you if you say yes in Step 6. The manual path is here in case you skipped that step or want to add a second schedule (e.g., an end-of-day "what am I waiting on?" run).

## Changing or removing a schedule

### Changing it

The cleanest path is to re-run the wizard with the scheduling flag:

```
python3 ~/.claude/skills/apple-mail-toolkit/setup.py --schedule-routine
```

This detects what's already scheduled (cron job, Claude Code task, or nothing), shows you the current settings, and walks you through editing them.

### Removing a cron job manually

Run `crontab -e` again, delete the line you added, save, quit. The schedule is gone.

You can also blank the entire crontab with `crontab -r` (remove), but that's a sledgehammer — it deletes ALL your cron jobs, not just the triage one. Use `crontab -e` and edit by hand if you have other cron entries you want to keep.

### Removing a Claude Code scheduled task manually

In a Claude Code session, use `/schedule list` to see your scheduled tasks, then `/schedule remove <task-id>` to remove one. The exact syntax may vary slightly by Claude Code version — `/schedule help` will show you what's available.

## Troubleshooting

**"The schedule fired but nothing happened."**
Check the log file (`~/Library/Logs/apple-mail-triage.log` for cron, or the Claude Code task history for the scheduled-task version). Most failures show up there as either a permissions error (see [permissions.md](permissions.md)) or a config error (the workspace folder didn't have an `apple-mail-config.json` where the script expected it).

**"It worked yesterday but not today."**
Two common causes: (1) your Mac was asleep at the scheduled time — cron and Claude Code scheduled tasks both need the Mac awake; (2) macOS revoked the Mail scripting permission after a Mail update. Re-grant in System Settings → Privacy & Security → Automation.

**"I want to schedule different things at different times."**
You can. Add multiple cron lines (one per schedule) or create multiple Claude Code scheduled tasks. A common pattern: 9 AM triage + draft, 4 PM "what am I waiting on?" check.
