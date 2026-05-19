# Apple Mail Skills

## What this is

A toolkit that lets Claude handle your email. Installable on your Mac. Reads your inbox, surfaces what matters, drafts replies in your voice.

Once installed, you can say things in Claude Code like:

- "Handle my inbox this morning"
- "Who am I waiting on a reply from?"
- "Draft a reply to Sam's email saying yes to Tuesday"
- "Find me that email from the banker about the auto-parts deal"
- "Move all the marketing newsletters to Archive"

…and it actually works — in your voice, on your inbox, without you re-explaining yourself every session.

## Who this is for

AscendX colleagues with Macs running Apple Mail. You don't need to be a coder — the install is one block of commands, and the rest is a guided setup that asks you a few questions and writes the answers down for Claude to read later.

**Shared internally with the team — please don't redistribute outside without checking first.** There's no formal license file by design; this is shared inside the team, not published to the world.

## Prerequisites

You need these four things on your Mac before you start:

1. **macOS 13 (Ventura) or newer.** Check by clicking the Apple menu → "About This Mac."
2. **Apple Mail.app, configured with at least one account.** This is the built-in Mail app — the white envelope icon. If you read your email in a browser or in Outlook, this toolkit won't do anything for you until you also set Mail.app up to receive your email.
3. **Python 3.9 or newer.** Python is a programming language. To check what you have, open the Terminal app (it's in Applications → Utilities) and type `python3 --version` then Enter. If it prints a number starting with `3.9` or higher, you're set. If it's older or you get an error, install the latest Python from [python.org/downloads](https://www.python.org/downloads/).
4. **Claude Code installed.** That's the desktop app you're probably reading this in. If not, get it from [claude.com/code](https://claude.com/code).

## Install

Open the Terminal app and paste this block in. Hit Enter after each line.

```
git clone https://github.com/lyndsaykerwin/apple-mail-skills ~/.claude/skills/apple-mail-toolkit
cd <your-workspace-dir>   # e.g., ~/Documents/your-project/
python3 ~/.claude/skills/apple-mail-toolkit/setup.py
```

In plain English, here's what each line does:

1. **`git clone …`** — `git` is a tool for copying code from the internet. This line downloads the toolkit from GitHub and saves it into a hidden folder on your Mac at `~/.claude/skills/apple-mail-toolkit`. The `~` is shorthand for your home folder (the one with your name on it). The folder starts with a dot, which makes it hidden in Finder by default — that's normal. Claude Code looks in this exact spot for skills it can use.

2. **`cd <your-workspace-dir>`** — `cd` means "change directory" (move to a different folder). Replace `<your-workspace-dir>` with the actual folder where you do your work — for example `cd ~/Documents/Ascendx-Investment-Agent`. This matters because the setup wizard saves a little configuration file (`apple-mail-config.json`) into whatever folder you're standing in when you run it, and that file tells Claude which mailbox to look at when you're working in this project.

3. **`python3 ~/.claude/skills/apple-mail-toolkit/setup.py`** — runs the setup wizard. It's a guided walkthrough that asks you a few questions, learns your writing voice from your sent mail, and saves everything Claude needs into two files on your Mac.

## What happens when you run setup

The wizard walks you through seven steps. Most of them auto-fill — you'll mostly be hitting Enter to accept what it found.

1. **Identity capture.** The wizard tries to figure out your name, email signature, which Apple Mail account to use, and what workspace you're in — all without asking. It pulls your name from your Mac's user account, your signature from Apple Mail's settings, your account label from Mail itself, and your workspace name from the folder you're standing in. It shows you what it found and asks you to confirm.

2. **Voice analysis.** This is the most important step. The wizard reads your last 30 sent emails and learns how you actually write — your greetings, your sign-offs, your sentence length, whether you use em-dashes, whether you say "&" or "and." This is what makes drafts sound like you instead of like a generic AI. **This step triggers a macOS permission dialog — see the next section.** It's opt-in: you have to actively say yes.

3. **Priority rules.** The wizard suggests a list of people who should be high-priority (mostly the people you email back fastest) and a list of "noise" senders to ignore (marketing emails, no-reply addresses, anyone you've never responded to). It shows you each suggestion with the reasoning behind it ("Sam — you replied within 1 hour eight times in the last month") so you can spot any bad guesses fast. You accept the list or tweak it.

4. **Banned phrases.** The wizard starts with a list of common AI-sounding filler phrases ("I wanted to reach out," "hope this finds you well," "circle back," etc.) and checks them against your actual sent mail. If you legitimately use one of those phrases, it gets removed from the ban list — your voice wins. The final list is what Claude will avoid when drafting in your voice.

5. **Scope.** A quick confirmation that this toolkit handles inbox triage and reply drafting — not cold outbound (fresh first emails to people who don't know you). Cold outbound has its own workflow and isn't part of this.

6. **Scheduling (optional).** The wizard offers to set up a recurring routine — for example, "run inbox triage every weekday at 9am." You can choose between two ways of running it (cron or a Claude Code scheduled task) — see [docs/scheduling.md](docs/scheduling.md) for the trade-offs. You can skip this step and set it up later.

7. **File write.** The wizard saves two files: your personal profile at `~/.claude/preferences/apple-mail/profile.md` (the "brain" Claude reads on every email task), and a small config file in your workspace folder telling Claude which mailbox to look at.

## The macOS permission dialog

During Step 2 (voice analysis), macOS will pop up a dialog asking permission. **You need to click OK** or the wizard can't read your sent mail.

The dialog will say something close to:

> **"Terminal" wants to control "Mail"**
>
> Allowing control will provide access to documents and data in "Mail," and to perform actions within that app.
>
> **Don't Allow** | **OK**

Click **OK**.

This is macOS's normal safety check — it asks any program that wants to read or write Apple Mail to get your explicit permission first. The toolkit only uses this to read your sent mail (for voice analysis) and save drafts to your Drafts folder (when you ask Claude to draft a reply). It never sends mail without you reviewing it.

If you accidentally clicked Don't Allow, or if the dialog never appeared, see [docs/permissions.md](docs/permissions.md) for how to fix it in System Settings. There's also a screenshot of the dialog there so you know what to expect.

## What you can do once it's installed

Seven skills come with the toolkit. Each one is something you can say to Claude in plain English — Claude picks the right skill based on what you ask.

- **`apple-mail-inbox-triage`** — a morning sort of what's new. "Handle my inbox" or "what's in my inbox this morning."
- **`apple-mail-awaiting-reply`** — who haven't I heard back from. "Who am I waiting on?" or "show me emails I sent that didn't get a response."
- **`apple-mail-draft-reply`** — draft a reply in your voice. "Reply to Sam saying Tuesday works."
- **`apple-mail-draft-new`** — draft a fresh email in your voice. "Draft an email to Alex thanking them for the financials."
- **`apple-mail-search`** — find an old email. "Find that email from the banker about the auto-parts deal."
- **`apple-mail-organize`** — move, flag, or mark emails read. "Move all the marketing newsletters to Archive" or "flag the Alex thread for follow-up."
- **`apple-mail-attachments`** — list or save the files attached to an email. "Save the attachment from the NDA email to my desktop."

## The 3 layers

The toolkit has three pieces that fit together at runtime. You don't need to think about this to use it, but it helps to know what's where.

**1. The skills code.** Generic, public, the same on everyone's Mac. Lives in `~/.claude/skills/apple-mail-toolkit/`. It knows how to talk to Apple Mail (read messages, save drafts, list accounts) but knows nothing about you personally. This is the part on GitHub.

**2. Your profile.** Personal, lives on your Mac only at `~/.claude/preferences/apple-mail/profile.md`. This is the "brain" — your voice rules, your priority list, your signature, your banned phrases. Re-read by every skill every time it runs, so any edits you make take effect on the next run. Never leaves your machine.

**3. Your workspace config.** Per-project, lives as `apple-mail-config.json` inside each project folder. It's tiny — just `workspace_id` (a label for the project) and `account_name` (which Apple Mail account to use). This is what lets you have one mailbox for AscendX work and a different one for personal projects, with the same brain shared across both.

For a deeper explanation of how these compose at runtime, see [docs/architecture.md](docs/architecture.md).

## How to update

When there's a new version of the toolkit:

```
cd ~/.claude/skills/apple-mail-toolkit
git pull
```

`git pull` downloads the latest changes from GitHub on top of your local copy. Your personal profile at `~/.claude/preferences/apple-mail/profile.md` is NOT touched by this — it lives outside the toolkit folder for exactly this reason.

If the update changes what the setup wizard asks for (new questions, new sections in the profile), re-run `python3 ~/.claude/skills/apple-mail-toolkit/setup.py`. The wizard will detect your existing profile, save a backup copy as `profile.md.bak` in case you want to revert, and walk you through any new questions while keeping your existing answers.

## Troubleshooting

**"macOS never asked for permission, so voice analysis is failing."**
Open System Settings → Privacy & Security → Automation. Find your terminal app (Terminal, or iTerm, or whichever one you used to run the wizard) in the list. Check the box next to "Mail" underneath it. If your terminal app isn't in the list at all, the permission was never requested — re-run the wizard from inside the terminal and accept the dialog when it pops up. Full walkthrough in [docs/permissions.md](docs/permissions.md).

**"The wizard says it can't find my sent mail."**
This usually means the account label in `apple-mail-config.json` doesn't match what Apple Mail actually calls your account. Open Apple Mail → Mail menu → Settings → Accounts. The "Description" field for your account is the label the toolkit needs. Edit `apple-mail-config.json` in your workspace folder so the `account_name` field matches exactly (capitalization counts).

**"Drafts don't sound like me anymore."**
Your writing voice probably drifted since the last voice analysis, or you're working with a new kind of correspondent (e.g., more bankers, less internal). Re-run the wizard with the `--refresh-voice` flag:
```
python3 ~/.claude/skills/apple-mail-toolkit/setup.py --refresh-voice
```
This re-mines your last 30 sent emails and updates the voice section of your profile, keeping everything else as-is.

**"I want to change my schedule."**
Re-run the wizard with `--schedule-routine` to add, change, or remove the recurring triage routine. Or follow the manual instructions in [docs/scheduling.md](docs/scheduling.md).

**"Where's my profile so I can edit it by hand?"**
`~/.claude/preferences/apple-mail/profile.md`. It's a plain markdown file — open it in any text editor, edit, save, done. Claude re-reads it on the next email task.
