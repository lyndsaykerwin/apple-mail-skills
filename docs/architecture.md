# Architecture

How the toolkit is put together, and why it's split the way it is. Read this if you want to understand HOW it works, not just use it.

## The three-layer model

The toolkit deliberately splits into three pieces that exist in three different places. None of them know about the others until they meet at runtime.

```
┌───────────────────────────────────────────────────────────────┐
│  Layer 1: The skills (generic, public)                        │
│  ~/.claude/skills/apple-mail-toolkit/                         │
│  ↳ Same code on everyone's Mac. Knows about Apple Mail.       │
│    Knows nothing about you.                                   │
└───────────────────────────────────────────────────────────────┘
                            +
┌───────────────────────────────────────────────────────────────┐
│  Layer 2: Your profile (personal, on your Mac only)           │
│  ~/.claude/preferences/apple-mail/profile.md                  │
│  ↳ The "brain" — your voice, priorities, signature.           │
│    Same across every project on your Mac.                     │
└───────────────────────────────────────────────────────────────┘
                            +
┌───────────────────────────────────────────────────────────────┐
│  Layer 3: Workspace config (per-project)                      │
│  apple-mail-config.json inside each project folder            │
│  ↳ Which mailbox? Just the pointer.                           │
└───────────────────────────────────────────────────────────────┘
                            ‖
                            ▼
                  Composed at runtime
        = a personalized triage or draft
```

Said in one paragraph: the skills are the body, the profile is the mind, and the workspace config is the "which inbox am I looking at right now?" pointer. None of them is useful without the others, but each lives in its right home — generic code on GitHub, personal brain on your Mac, project pointer in the project folder.

## Layer 1: The skills

**Lives at:** `~/.claude/skills/apple-mail-toolkit/skills/` (cloned from the public GitHub repo).

**What it knows:** how to talk to Apple Mail. Apple Mail doesn't have a modern API the way Gmail does, so the toolkit reaches into it through AppleScript — Apple's built-in scripting language for controlling Mac apps. The skills wrap AppleScript commands in Python so the rest of the code can read messages, list accounts, save drafts, move emails between folders, and pull attachments.

**What it knows about you:** nothing. Every skill is generic. The names of senders, the wording of subjects, the contents of bodies — those come from your live mailbox at runtime, not from anything hardcoded.

**The seven skills:**

| Skill | What it reads | What it writes |
|---|---|---|
| `apple-mail-inbox-triage` | New messages in your inbox | A summary printed back to Claude (nothing written to Mail) |
| `apple-mail-awaiting-reply` | Your sent folder + corresponding threads | A summary printed back to Claude |
| `apple-mail-draft-reply` | The message you're replying to + thread history | A new draft in Apple Mail's Drafts folder |
| `apple-mail-draft-new` | Nothing from Mail (you tell it the recipient + content) | A new draft in Drafts |
| `apple-mail-search` | Messages matching your search criteria | A summary printed back to Claude |
| `apple-mail-organize` | Messages you point it at | Moves / flags / read-status changes on those messages |
| `apple-mail-attachments` | A specific message's attachments | Saves file(s) to a folder you choose, or lists them |

**The shared bones:** all seven skills share helper code in `scripts/common.py` — the AppleScript bridge, the config-loading function, and the all-important `strip_internal_fields(record)` guardrail (more on that below).

## Layer 2: The profile (the brain)

**Lives at:** `~/.claude/preferences/apple-mail/profile.md` on your Mac.

**Format:** plain markdown. Human-readable, human-editable. No YAML, no JSON, no database.

**What it carries** (full breakdown in [profile-schema.md](profile-schema.md)):

- **Identity** — your name, signature, which Apple Mail account, what role context to assume.
- **Voice rules** — em-dash use, "&" vs "and," sign-off line, length ceiling, sentence-case-only, sample sentences mined from your real sent mail (so a drafting agent has concrete anchors), and the banned-phrases list.
- **Priority rules** — who matters (high-priority senders), what to surface first (subject patterns), what to ignore (noise senders).
- **Reply philosophy** — the meta-rule "think through to outcome, don't execute literally." This is what turns "intro X to Y" into a useful draft instead of a literal one.

**Why it's re-read on every invocation.** The toolkit deliberately has no cache and no background daemon (a "daemon" is a program that sits running in the background between tasks). Every time any skill runs, it re-opens the profile file and re-parses it. This means: edit the file, save, and the next email task picks up the change instantly. No restart, no "reload preferences" command, no chance of stale data. The trade-off is a few extra milliseconds per skill invocation — negligible against the time the actual email work takes.

**Why markdown and not a database.** You can open the file in any text editor and read it. You can hand-edit any line. You can diff it in git if you want to. You can show it to a colleague and they'll understand it. None of that is true if it's a JSON blob or a SQLite file. The cost of "the parser has to handle markdown" is paid once in the skill code; the benefit of "the user can always read and edit their own brain" is paid every time.

**Why it lives outside the toolkit folder.** The toolkit at `~/.claude/skills/apple-mail-toolkit/` gets overwritten by `git pull` when you update. The profile lives one level up at `~/.claude/preferences/apple-mail/` precisely so updates can't touch it. It's yours, and it persists across reinstalls.

## Layer 3: The workspace config

**Lives at:** `apple-mail-config.json` inside each project folder where you want to use the toolkit.

**Format:**

```json
{
  "workspace_id": "ascendx",
  "account_name": "Exchange"
}
```

That's it. Two fields.

- **`workspace_id`** — a label for the project (e.g., `"ascendx"`, `"personal"`, `"client-acme"`). The skills use it as a tag in logs and outputs so you can tell which workspace produced what. It does NOT have to match anything in Apple Mail.
- **`account_name`** — the exact label Apple Mail uses for the account you want this workspace to read. Open Apple Mail → Mail menu → Settings → Accounts, and the "Description" field for an account is its label. Common values are `"Exchange"`, `"Google"`, `"iCloud"`. Case-sensitive.

**Why this layer exists at all.** Different projects often want different mailboxes. AscendX work uses the Exchange/work account; a personal project might use your Gmail account. If "which mailbox" lived in the profile, you'd have to edit the profile every time you switched contexts. Putting it in a per-project file means the skill picks up the right mailbox just by you being in the right folder.

## How they compose at runtime

When you say "handle my inbox this morning" in Claude Code:

1. Claude routes the request to the `apple-mail-inbox-triage` skill.
2. The skill reads `apple-mail-config.json` from the current directory (or walks up parent folders until it finds one). It now knows which Apple Mail account to look at.
3. The skill reads `~/.claude/preferences/apple-mail/profile.md`. It now knows your priority rules, your voice rules, and your noise-sender list.
4. The skill talks to Apple Mail via AppleScript: "give me the new messages in account X since the last triage run."
5. For each message, the skill checks it against the priority rules in the profile and tags it with `high`, `standard`, `autopilot-ack`, or `noise`.
6. The skill returns the triaged list to Claude, which presents it to you — high-priority first, autopilot stuff bundled, noise filtered out.
7. If you then say "draft a reply to the Sam thread," Claude routes to `apple-mail-draft-reply`. That skill ALSO reads the same profile, applies the voice rules and banned-phrases list, follows the reply philosophy, and saves a draft into Apple Mail's Drafts folder. You open Drafts, scan it, and hit send.

The skill code didn't know your name, your voice, or your priorities before step 3. It knows them now because the profile told it. Next user runs the same skill on their Mac and the same code reads THEIR profile and produces a personalized result for them.

## The priority-never-leaks guardrail

Here's a thing the architecture cares about a lot.

The triage skill tags every message with a `priority` field — `high`, `standard`, `autopilot-ack`, or `noise`. That label is for you to read in the morning triage summary. It is **NEVER** allowed to end up in an outgoing email. No recipient should ever see "[HIGH]" tacked onto a subject line, no body should ever start with "Priority: standard," nothing.

The temptation to leak this is real. Once a piece of data is in the skill's context, the LLM that does the drafting can grab it. If the drafting prompt says "here's the message you're replying to, with all its triage metadata," nothing stops the LLM from saying "[Replying to high-priority thread] Hi Sam…"

So the toolkit doesn't rely on a documentation rule that says "don't leak priority." It enforces the rule in code.

**`strip_internal_fields(record)`** is a small helper in `scripts/common.py`. It takes a message record (a dict-like object holding everything the toolkit knows about a message) and removes:

- The `priority` field
- Any field whose name starts with an underscore (`_meta`, `_profile`, etc.)

Every drafting skill — `draft-reply` and `draft-new` — MUST call `strip_internal_fields` on the record before passing it into any drafting context. The drafting LLM never sees the priority field. It can't leak what it doesn't have.

**The test.** Under `tests/` there's a unit test (`test_priority_never_leaks.py`) that constructs a fake message with `priority: "high"`, runs it through `strip_internal_fields` and a mock drafting pass, and FAILS if the literal strings `"priority"`, `"HIGH"`, or `"[high"` appear anywhere in the output. The test runs in continuous integration (the automated check that runs on every change to the toolkit). If someone removes the guardrail or forgets to call it in a new skill, the test breaks and the change can't ship.

This is the difference between "we asked nicely" and "the code physically can't do the wrong thing." Documentation is a wish. Code is a guarantee.

## What's NOT in the toolkit (yet)

A few things people sometimes expect that aren't here:

- **Cold outbound** — fresh first-touch emails to prospects who don't know you. That's a different workflow (templates, sender warmup, sequencing, reply tracking against a CRM) and lives in separate AscendX tooling. The toolkit is for inbox triage + reply drafting on existing threads.
- **iCloud, IMAP, or Gmail as a direct backend** — the toolkit only talks to Apple Mail (the Mac app). If Apple Mail is configured to read your iCloud or Gmail account, the toolkit reads it through Apple Mail. There's no direct connection to those services.
- **A learning loop** — drafts you edit don't (yet) feed back into the profile automatically. The plan for V2+ is: when you edit a draft before sending, the toolkit diffs your edits against the original and proposes profile updates for you to accept or reject. Today, you keep the profile current by re-running the wizard with `--refresh-voice` every few months or by hand-editing the file when something feels off.
- **Cross-device sync** — the profile lives on the one Mac where you ran setup. If you set up the toolkit on a second Mac, you'd re-run the wizard there (or copy the profile file across yourself). There's no cloud sync.

## Updates and backwards compatibility

The toolkit is designed so a `git pull` never breaks an existing install.

- **If no profile exists**, every skill falls back to generic mode — the same behavior as a fresh install with no personalization. So someone who never runs the wizard still gets functional skills.
- **If the profile schema changes** in a new toolkit version (new sections added, etc.), the parser ignores unknown sections it doesn't recognize and uses defaults for sections it expected but didn't find. Re-running the wizard with `--refresh-profile` migrates the old profile to the new schema, saving the previous version as `profile.md.bak`.
- **The workspace config is two fields and is unlikely to change.** If it ever does, the same `.bak` backup pattern applies.

This means you can update the toolkit aggressively without worrying that your personal setup will break.
