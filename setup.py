#!/usr/bin/env python3
"""
setup.py - apple-mail-skills setup wizard.

Run this once after `git clone` to produce two files:

  1. ~/.claude/preferences/apple-mail/profile.md   -- the "brain"
     (voice rules, priority rules, signature, identity)

  2. apple-mail-config.json in your workspace directory
     (workspace_id + Apple Mail account_name)

The wizard tries to auto-detect everything it can (name from git, signature
from Apple Mail's signature store, account from osascript, workspace from
the current directory). It only asks questions when detection fails or when
the user needs to review/edit something.

The voice-analysis step PAUSES the wizard and asks the parent Claude Code
session to read the user's sent mail and produce a voice profile. See
skills/apple-mail-setup-wizard/SKILL.md for what Claude does during that pause.

Usage:
    python3 setup.py
    python3 setup.py --resume-from-voice /tmp/apple-mail-wizard-voice-XXXX.md
    python3 setup.py --schedule-routine            # only re-do step 6
    python3 setup.py --refresh-voice               # re-do voice analysis only
    python3 setup.py --refresh-profile             # re-run wizard, pre-fill from existing profile

Flags:
    --resume-from-voice PATH
        Resume after the voice-analysis pause. PATH is the markdown file
        Claude wrote during the pause. The wizard re-reads its in-progress
        state, loads the voice profile, and continues from step 3.

    --schedule-routine
        Skip straight to step 6 (scheduling). Useful for users who set up
        without scheduling and want to add it later.

    --refresh-voice
        Skip identity capture; re-run voice analysis (steps 2 -> 3 -> 4) and
        splice the new voice / priority / banned-phrases sections into the
        existing profile.md. Identity, scope, reply philosophy, and any
        user-added sections are preserved. Backs up the current profile to
        profile.md.bak first. Requires an existing profile.

    --refresh-profile
        Re-run the full wizard, but pre-fill every prompt with the answer
        from your existing profile.md so you can press Enter to keep or
        type to change. The "I want to redo everything but not from scratch"
        path. Backs up the current profile to profile.md.bak first. Requires
        an existing profile.

    --workspace-dir PATH
        Where to drop apple-mail-config.json. Defaults to the current directory.

    --non-interactive
        Don't prompt; accept all detected defaults. Useful for testing.
"""

import argparse
import getpass
import json
import os
import secrets
import sys
import tempfile
from pathlib import Path
from typing import Optional

# Make scripts/ importable. setup.py lives at the repo root; the helpers live
# under skills/apple-mail-setup-wizard/scripts/.
_HERE = Path(__file__).resolve().parent
_SCRIPTS = _HERE / "skills" / "apple-mail-setup-wizard" / "scripts"
sys.path.insert(0, str(_SCRIPTS))

# pylint: disable=wrong-import-position
from wizard_common import (  # noqa: E402
    PROFILE_PATH,
    PROFILE_BACKUP_PATH,
    apply_edits,
    applescript_available,
    backup_existing_profile,
    banner,
    ensure_profile_dir,
    good,
    info,
    prompt,
    prompt_choice,
    prompt_required,
    prompt_yn,
    read_signature_from_files,
    run_capture,
    step,
    warn,
    write_config_json,
)
from mail_detect import (  # noqa: E402
    account_email,
    dump_sent_to_file,
    list_accounts,
)
from voice_profile import (  # noqa: E402
    DEFAULT_BANNED_PHRASES,
    compose_profile_markdown,
    compose_voice_sections_only,
    merge_voice_refresh,
    parse_existing_profile,
    parse_voice_file,
    strip_source,
)
from scheduling import (  # noqa: E402
    format_claude_schedule_instruction,
    has_existing_cron_entry,
    install_cron_entry,
    parse_clock_time,
)


# In-progress state lives in /tmp during the voice-analysis pause so the
# wizard can resume cleanly. The nonce gates against collisions if two users
# run the wizard at the same time on a shared machine (rare, but cheap).
TMP_DIR = Path(tempfile.gettempdir())


# =========================================================================
# Step 1: Identity (auto-detect, ask only on failure)
# =========================================================================


def detect_name() -> str:
    """Try git config, then macOS id -F, then fall back to a generic prompt."""
    for cmd in (["git", "config", "user.name"], ["id", "-F"]):
        val = run_capture(cmd)
        if val:
            # `id -F` returns the macOS Full Name; split to first name for sign-offs
            first = val.split()[0]
            return first
    # Last resort: username
    try:
        return getpass.getuser().capitalize()
    except Exception:
        return ""


def detect_signature(account_name: Optional[str], non_interactive: bool) -> str:
    """Try Apple Mail's signature store. Fall back to empty.

    We do NOT mine sent mail here - that happens during the voice-analysis
    step. If the signature file lookup fails AND voice analysis isn't run,
    the user can hand-paste in the profile.md later. The wizard explicitly
    refuses to ask the user to paste a signature inline; the friction is
    bad and the answer is almost always 'set it in Mail first.'
    """
    sig = read_signature_from_files()
    if sig:
        return sig
    return ""


def detect_workspace_id(workspace_dir: Path) -> str:
    """Detect a sensible default workspace_id.

    Order:
      1. existing apple-mail-config.json in workspace_dir or any parent
      2. workspace dir basename, lowercased + sanitized
    """
    cur = workspace_dir.resolve()
    for candidate in [cur, *cur.parents]:
        cfg = candidate / "apple-mail-config.json"
        if cfg.is_file():
            try:
                data = json.loads(cfg.read_text(encoding="utf-8"))
                wid = data.get("workspace_id")
                if wid:
                    return wid
            except (OSError, json.JSONDecodeError):
                pass
    # derive from dir name: 'Ascendx-Investment-Agent' -> 'ascendx'
    base = workspace_dir.name.lower()
    # heuristic: take the first word before a separator
    for sep in ["-", "_", "."]:
        if sep in base:
            base = base.split(sep, 1)[0]
            break
    # sanitize to alphanumerics
    base = "".join(c for c in base if c.isalnum()) or "default"
    return base


def step_identity(workspace_dir: Path, non_interactive: bool) -> dict:
    step(1, "Who are you, and which Apple Mail account?")

    # ---- name ----
    detected_name = detect_name()
    if non_interactive:
        name = detected_name or "User"
        good(f"Name: {name}")
    elif detected_name:
        edited = prompt(f"I'll sign emails as", default=detected_name)
        name = edited
    else:
        warn("I couldn't detect your name from git or your Mac account.")
        name = prompt_required("What's your first name (for email sign-offs)?")

    # ---- Apple Mail account ----
    accounts: list[dict] = []
    if applescript_available():
        accounts = list_accounts()
    else:
        warn("`osascript` is not available - skipping Apple Mail account detection.")

    if not accounts:
        warn("Couldn't find any Apple Mail accounts (Mail.app may not be running, or "
             "macOS hasn't given Terminal scripting permission yet).")
        account_name = prompt_required(
            "What's the account label in Apple Mail > Settings > Accounts? (e.g. 'Exchange')"
        )
        sender_email = ""
    elif len(accounts) == 1:
        account_name = accounts[0]["name"]
        sender_email = accounts[0].get("email", "")
        good(f"Using your only Apple Mail account: {account_name}"
             + (f" ({sender_email})" if sender_email else ""))
    else:
        info("You have multiple Apple Mail accounts:")
        for i, a in enumerate(accounts, 1):
            label = f"{a['name']}"
            if a.get("email"):
                label += f" ({a['email']})"
            if a.get("type"):
                label += f" [{a['type']}]"
            info(f"  {i}. {label}")
        # default to the first Exchange-type account if present, else first
        default_idx = 1
        for i, a in enumerate(accounts, 1):
            if "exchange" in (a.get("type") or "").lower():
                default_idx = i
                break
        if non_interactive:
            chosen = default_idx
        else:
            while True:
                raw = prompt("Pick one by number", default=str(default_idx))
                try:
                    chosen = int(raw)
                    if 1 <= chosen <= len(accounts):
                        break
                except ValueError:
                    pass
                print("  (please type a number from the list)")
        account_name = accounts[chosen - 1]["name"]
        sender_email = accounts[chosen - 1].get("email", "")

    # If we didn't get an email via list, ask Mail directly for the chosen account
    if not sender_email and applescript_available():
        sender_email = account_email(account_name) or ""

    # ---- workspace_id ----
    detected_wid = detect_workspace_id(workspace_dir)
    if non_interactive:
        workspace_id = detected_wid
        good(f"Workspace ID: {workspace_id}")
    else:
        workspace_id = prompt(
            "Short workspace ID (used for per-workspace state folders)",
            default=detected_wid,
        )

    # ---- signature (file-based only here; voice step may fill it in later) ----
    sig = detect_signature(account_name, non_interactive)
    if sig:
        good("Found your email signature in Apple Mail's signature store.")
    else:
        warn("No signature found in Apple Mail's signature store. Voice analysis "
             "(next step) will try to mine it from your sent mail.")

    return {
        "name": name,
        "account_name": account_name,
        "sender_email": sender_email,
        "workspace_id": workspace_id,
        "signature": sig,
    }


# =========================================================================
# Step 2: Voice analysis (opt-in, dumps sent mail + pauses for Claude)
# =========================================================================


def step_voice_analysis(identity: dict, non_interactive: bool) -> Optional[Path]:
    """Ask whether to run voice analysis. If yes, dump sent mail and return
    the path to the voice file Claude is expected to write.

    Returns:
        - Path to the voice file (wizard will pause - user re-runs with
          --resume-from-voice once Claude has populated it)
        - None if the user skipped, in which case the wizard continues with
          empty defaults

    The wizard does NOT block waiting for the file to appear. The cleanest
    handoff is: write a sentinel, exit, and have SKILL.md instruct Claude to
    re-invoke setup.py --resume-from-voice <file>.
    """
    step(2, "Voice analysis (strongly recommended)")
    info("")
    info("To make drafts sound like you - not like a generic AI - I want to read")
    info("your last ~30 sent emails and learn your phrasings, sign-offs, length,")
    info("punctuation, and which contacts matter to you.")
    info("")
    info("Heads up: macOS may pop up a dialog saying 'Terminal wants to control")
    info("Mail.app.' That's normal. Click OK. Without it I can't read your sent")
    info("mail and I'll skip voice analysis.")
    info("")
    info("This is the single biggest thing that makes 'handle my inbox' feel")
    info("like you wrote it.")
    info("")

    if non_interactive:
        choice = "skip-for-now"
    else:
        choice = prompt_choice(
            "Run voice analysis now?",
            ["yes", "skip-for-now", "skip-and-fill-manually"],
        )

    if choice != "yes":
        warn(f"Skipping voice analysis ({choice}). You can re-run setup.py later.")
        return None

    if not applescript_available():
        warn("Can't run voice analysis without osascript. Skipping.")
        return None

    nonce = secrets.token_hex(4)
    sent_path = TMP_DIR / f"apple-mail-wizard-sent-{nonce}.txt"
    voice_path = TMP_DIR / f"apple-mail-wizard-voice-{nonce}.md"

    info("")
    info("Reading your last 30 sent emails from Apple Mail...")
    count = dump_sent_to_file(identity["account_name"], sent_path, max_emails=30)
    if count == 0:
        warn("Couldn't read sent mail. Common causes:")
        warn("  - macOS denied Terminal scripting permission (System Settings >")
        warn("    Privacy & Security > Automation > Terminal > Mail). Re-enable")
        warn("    and re-run.")
        warn("  - The account label was wrong - re-run setup and double-check.")
        warn("  - The Sent mailbox is empty.")
        return None

    good(f"Wrote {count} sent emails to {sent_path}")

    # Persist the in-progress identity / paths so --resume-from-voice can find them.
    state_path = TMP_DIR / f"apple-mail-wizard-state-{nonce}.json"
    state_path.write_text(json.dumps({
        "identity": identity,
        "sent_path": str(sent_path),
        "voice_path": str(voice_path),
        "nonce": nonce,
    }, indent=2), encoding="utf-8")

    info("")
    banner("PAUSE - voice analysis handoff to Claude")
    info("")
    info("The wizard now pauses so the Claude Code session you're running this")
    info("inside can read the sent mail and produce a voice profile.")
    info("")
    info("Claude: please now do the following:")
    info(f"  1. Read {sent_path}")
    info(f"  2. Produce a voice profile following the structure in")
    info(f"     docs/profile-schema.md (sections: Voice patterns, High-priority")
    info(f"     senders, Priority keywords, Noise senders, Banned phrases,")
    info(f"     Keep phrases, Signature).")
    info(f"  3. Write the result to {voice_path}")
    info(f"  4. Re-invoke this wizard with:")
    info(f"        python3 {Path(__file__).resolve()} \\")
    info(f"            --resume-from-voice {voice_path}")
    info("")
    return state_path


# =========================================================================
# Step 3: Priority rules (pre-filled from voice analysis)
# =========================================================================


def step_priority_rules(voice_data: dict, non_interactive: bool) -> dict:
    step(3, "Priority rules - who/what matters most")

    high = voice_data.get("high_priority_senders", [])
    keywords = voice_data.get("priority_keywords", [])
    noise = voice_data.get("noise_senders", [])

    if not (high or keywords or noise):
        info("No voice analysis available - skipping pre-fill. You can edit")
        info("the profile by hand later to add priority rules.")
        return {"high_priority": [], "priority_keywords": [], "noise_senders": []}

    high = _review_list("High-priority senders", high, non_interactive)
    keywords = _review_list("Priority subject keywords", keywords, non_interactive)
    noise = _review_list("Noise senders (never surface)", noise, non_interactive)

    return {
        "high_priority": [strip_source(x) for x in high],
        "priority_keywords": [strip_source(x) for x in keywords],
        "noise_senders": [strip_source(x) for x in noise],
    }


def _review_list(label: str, items: list[str], non_interactive: bool) -> list[str]:
    info("")
    info(f"{label}:")
    if not items:
        info("  (none found in voice analysis)")
    else:
        for item in items:
            info(f"  - {item}")
    if non_interactive:
        return items
    info("")
    info("Press Enter to accept this list, or type edits separated by commas.")
    info("Prefix with '+' to add, '-' to remove. Example: -someone@bad.com, +friend@good.com")
    edits = prompt("Edits")
    return apply_edits(items, edits)


# =========================================================================
# Step 4: Banned phrases (baked-in + cross-checked with actual sent mail)
# =========================================================================


def step_banned_phrases(voice_data: dict, non_interactive: bool) -> dict:
    step(4, "Banned phrases - LLM filler to avoid in drafts")

    # Claude's voice file lists which baked-in phrases the user actually uses
    # (keep_phrases) vs which they don't (banned_phrases). If Claude wasn't
    # run, we fall back to the full baked-in list with no annotations.
    banned = voice_data.get("banned_phrases", [])
    keep = voice_data.get("keep_phrases", [])

    if not banned and not keep:
        info("No voice analysis available - using the baked-in starter list of")
        info("common LLM filler phrases. You can review/edit, and the next time")
        info("you re-run setup with voice analysis, the list will be calibrated")
        info("to your actual sent mail.")
        banned = list(DEFAULT_BANNED_PHRASES)

    info("")
    info("BANNED (your drafts must avoid these):")
    if banned:
        for b in banned:
            info(f"  - {b}")
    else:
        info("  (none)")

    if keep:
        info("")
        info("KEEPING (you use these in your real sent mail - drafts may use them):")
        for k in keep:
            info(f"  + {k}")

    if non_interactive:
        return {"banned_phrases": [strip_source(x) for x in banned],
                "keep_phrases":   [strip_source(x) for x in keep]}

    info("")
    info("Press Enter to accept this banned list, or edit with +/- as before.")
    edits = prompt("Edits to banned list")
    banned = apply_edits(banned, edits)

    return {
        "banned_phrases": [strip_source(x) for x in banned],
        "keep_phrases":   [strip_source(x) for x in keep],
    }


# =========================================================================
# Step 5: Scope confirmation
# =========================================================================


def step_scope_confirmation(non_interactive: bool) -> bool:
    step(5, "Scope")
    info("")
    info("This toolkit handles inbox triage + reply drafting + standard email")
    info("management (drafts, search, organize, attachments).")
    info("")
    info("Cold outbound (first-touch emails to brand-new prospects) is OUT OF")
    info("SCOPE. Most users have a separate workflow for that.")
    info("")
    if non_interactive:
        good("Scope confirmed.")
        return True
    return prompt_yn("OK to proceed with that scope?", default="y")


# =========================================================================
# Step 6: Routine scheduling
# =========================================================================


def step_scheduling(workspace_id: str, workspace_dir: Path, non_interactive: bool) -> str:
    step(6, "Schedule the morning inbox triage (optional)")

    if has_existing_cron_entry():
        warn("You already have a scheduled cron entry for inbox-triage from a")
        warn("prior run of this wizard. Re-running will replace it.")

    info("")
    info("Want to run the morning inbox triage automatically?")
    info("")
    info("  cron        - runs locally, no Claude session needed. Just dumps the")
    info("                triage to a log file. Lightweight.")
    info("  claude-task - full Claude Code agent run, can draft replies. Needs")
    info("                your Mac online + Claude Code available at that time.")
    info("  skip        - don't schedule anything (re-run later with")
    info("                --schedule-routine).")
    info("")

    if non_interactive:
        return "skip"

    choice = prompt_choice("Scheduling mode?", ["cron", "claude-task", "skip"], default="skip")

    if choice == "skip":
        info("Skipped scheduling. You can re-run later with:")
        info(f"  python3 {Path(__file__).resolve()} --schedule-routine")
        return "skip"

    while True:
        time_raw = prompt(
            "What time should it run? (e.g. '9:00 AM weekdays', '8:30', '14:00 weekdays')",
            default="9:00 AM weekdays",
        )
        parsed = parse_clock_time(time_raw)
        if parsed:
            hour, minute, weekdays_only = parsed
            break
        warn("Couldn't parse that. Try '9:00 AM weekdays' or '14:30'.")

    skills_root = _HERE / "skills"

    if choice == "cron":
        ok = install_cron_entry(
            hour=hour,
            minute=minute,
            weekdays_only=weekdays_only,
            workspace_id=workspace_id,
            workspace_dir=workspace_dir,
            skills_root=skills_root,
        )
        if ok:
            label = "weekdays" if weekdays_only else "every day"
            good(f"Cron entry installed: {hour:02d}:{minute:02d} {label}")
            good(f"Logs will go to ~/.claude/state/{workspace_id}/inbox-triage.log")
            good("Inspect with: crontab -l")
            return "cron"
        warn("Failed to install cron entry. You can install it manually - see")
        warn("docs/scheduling.md for the recipe.")
        return "cron-failed"

    if choice == "claude-task":
        info("")
        info(format_claude_schedule_instruction(hour, minute, weekdays_only, workspace_dir))
        return "claude-task"

    return "skip"


# =========================================================================
# Step 7: Write files
# =========================================================================


def step_write_files(
    identity: dict,
    voice_data: dict,
    priority: dict,
    banned: dict,
    workspace_dir: Path,
    scope_ok: bool,
    schedule_outcome: str,
) -> dict:
    step(7, "Writing files")

    # If voice analysis filled in a signature, prefer that over the (possibly
    # empty) one from the file scan.
    voice_sig = (voice_data.get("signature") or "").strip()
    final_sig = voice_sig or identity.get("signature", "")

    profile_data = {
        "identity": {
            "name": identity["name"],
            "email_account_label": identity["account_name"],
            "signature": final_sig,
        },
        "voice_patterns": voice_data.get("voice_patterns", ""),
        "high_priority": priority["high_priority"],
        "priority_keywords": priority["priority_keywords"],
        "noise_senders": priority["noise_senders"],
        "banned_phrases": banned["banned_phrases"],
        "keep_phrases": banned["keep_phrases"],
        "scope_in": scope_ok,
        "cold_outbound_out": True,
    }

    ensure_profile_dir()
    backup = backup_existing_profile()
    if backup:
        good(f"Backed up existing profile to {backup}")

    PROFILE_PATH.write_text(compose_profile_markdown(profile_data), encoding="utf-8")
    good(f"Wrote profile to {PROFILE_PATH}")

    config_path = write_config_json(
        workspace_dir,
        identity["workspace_id"],
        identity["account_name"],
    )
    good(f"Wrote workspace config to {config_path}")

    return {
        "profile_path": str(PROFILE_PATH),
        "config_path": str(config_path),
        "backup_path": str(backup) if backup else None,
        "schedule_outcome": schedule_outcome,
    }


# =========================================================================
# Re-run handling
# =========================================================================


def handle_existing_profile(non_interactive: bool) -> str:
    """If a profile.md already exists, ask what to do.

    Returns one of:
        'fresh'     - back it up and proceed (default for non-interactive)
        'cancel'    - abort the wizard
    """
    if not PROFILE_PATH.exists():
        return "fresh"
    warn(f"A profile already exists at {PROFILE_PATH}.")
    info("If you continue, it will be backed up to profile.md.bak and replaced")
    info("with the answers you give in this run.")
    if non_interactive:
        return "fresh"
    if prompt_yn("Continue?", default="n"):
        return "fresh"
    info("Cancelled. Existing profile is untouched.")
    return "cancel"


# =========================================================================
# Main flows
# =========================================================================


def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(
        description="Set up apple-mail-skills: produce profile.md + apple-mail-config.json.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    p.add_argument("--resume-from-voice", type=str, default=None,
                   help="Path to the voice-analysis markdown Claude wrote during the pause.")
    # The four entry-mode flags are mutually exclusive: --resume-from-voice,
    # --schedule-routine, --refresh-voice, --refresh-profile. (--resume-from-voice
    # is its own argument with a value, so we group the boolean ones together and
    # add a runtime check below for the mix with --resume-from-voice.)
    mode_group = p.add_mutually_exclusive_group()
    mode_group.add_argument("--schedule-routine", action="store_true",
                            help="Skip straight to scheduling step (step 6) for an existing setup.")
    mode_group.add_argument("--refresh-voice", action="store_true",
                            help="Re-run voice analysis only; splice fresh voice / priority / banned "
                                 "sections into the existing profile.md. Backs up profile.md.bak first.")
    mode_group.add_argument("--refresh-profile", action="store_true",
                            help="Re-run the full wizard, pre-filling prompts from the existing "
                                 "profile.md. Backs up profile.md.bak first.")
    p.add_argument("--workspace-dir", type=str, default=None,
                   help="Workspace directory (where apple-mail-config.json goes). Default: CWD.")
    p.add_argument("--non-interactive", action="store_true",
                   help="Accept all defaults; don't prompt. Useful for testing.")
    args = p.parse_args()

    # --resume-from-voice doesn't combine with any of the other mode flags.
    if args.resume_from_voice and (args.schedule_routine or args.refresh_voice or args.refresh_profile):
        p.error("--resume-from-voice can't be combined with --schedule-routine, "
                "--refresh-voice, or --refresh-profile.")
    return args


def _find_state_file_for_voice(voice_path: Path) -> Optional[Path]:
    """Given a voice file path, find the matching state file by shared nonce."""
    # The nonce is the last hex chunk before .md
    stem = voice_path.stem  # apple-mail-wizard-voice-XXXX
    if "-" not in stem:
        return None
    nonce = stem.rsplit("-", 1)[-1]
    candidate = TMP_DIR / f"apple-mail-wizard-state-{nonce}.json"
    if candidate.is_file():
        return candidate
    return None


def run_resume_from_voice(voice_path: Path, non_interactive: bool) -> int:
    """Resume after voice analysis: continue from step 3.

    Branches on the state file's 'mode':
      - 'refresh-voice': splice fresh voice/priority/banned sections into the
        existing profile; skip scope + scheduling.
      - 'refresh-profile' or missing: full wizard from step 3 onward (this is
        the original behavior; --refresh-profile also pre-fills priority +
        banned with the existing answers carried in state).
    """
    if not voice_path.is_file():
        print(f"ERROR: voice file not found: {voice_path}")
        return 2

    state_file = _find_state_file_for_voice(voice_path)
    if not state_file:
        print(f"ERROR: couldn't find the wizard state file matching {voice_path}.")
        print("       Re-run setup.py from scratch.")
        return 2

    try:
        state = json.loads(state_file.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as e:
        print(f"ERROR: couldn't read wizard state: {e}")
        return 2

    mode = state.get("mode", "full")
    identity = state["identity"]
    workspace_dir = Path.cwd().resolve()

    banner(f"Resuming setup wizard (voice analysis complete)")
    info(f"Loading voice profile from {voice_path}...")
    voice_data = parse_voice_file(voice_path)

    # If Claude's voice file produced a signature and the original detection
    # missed one, fill it in.
    if not identity.get("signature") and voice_data.get("signature"):
        identity["signature"] = voice_data["signature"]
        good("Picked up signature from voice analysis.")

    if mode == "refresh-voice":
        rc = _resume_refresh_voice(state, state_file, identity, voice_data, non_interactive)
        return rc

    # Modes 'full' and 'refresh-profile' both walk steps 3-7. The only
    # difference is that 'refresh-profile' pre-merges the carried existing
    # priority/banned answers into voice_data so they show up as defaults.
    if mode == "refresh-profile":
        existing_prio = state.get("existing_priority", {}) or {}
        existing_banned = state.get("existing_banned", {}) or {}
        # Voice-analysis output takes precedence (it's fresh data) BUT if a
        # category came back empty, fall back to the existing list so the
        # user doesn't lose their hand-curated entries on a slim re-mine.
        if not voice_data.get("high_priority_senders"):
            voice_data["high_priority_senders"] = existing_prio.get("high_priority", [])
        if not voice_data.get("priority_keywords"):
            voice_data["priority_keywords"] = existing_prio.get("priority_keywords", [])
        if not voice_data.get("noise_senders"):
            voice_data["noise_senders"] = existing_prio.get("noise_senders", [])
        if not voice_data.get("banned_phrases"):
            voice_data["banned_phrases"] = existing_banned.get("banned_phrases", [])
        if not voice_data.get("keep_phrases"):
            voice_data["keep_phrases"] = existing_banned.get("keep_phrases", [])

    priority = step_priority_rules(voice_data, non_interactive)
    banned = step_banned_phrases(voice_data, non_interactive)
    scope_ok = step_scope_confirmation(non_interactive)
    schedule_outcome = step_scheduling(identity["workspace_id"], workspace_dir, non_interactive)
    summary = step_write_files(
        identity=identity,
        voice_data=voice_data,
        priority=priority,
        banned=banned,
        workspace_dir=workspace_dir,
        scope_ok=scope_ok,
        schedule_outcome=schedule_outcome,
    )

    # Clean up temp state/sent files - leave the voice file for the user to
    # inspect if they want.
    try:
        state_file.unlink()
        sent_path = Path(state.get("sent_path", ""))
        if sent_path.is_file():
            sent_path.unlink()
    except OSError:
        pass

    print_final_summary(summary)
    return 0


def _resume_refresh_voice(
    state: dict,
    state_file: Path,
    identity: dict,
    voice_data: dict,
    non_interactive: bool,
) -> int:
    """Splice newly-computed voice/priority/banned sections into the existing profile.

    This is the resume-side of --refresh-voice. We:
      1. Walk steps 3 (priority) and 4 (banned) so the user can review/edit.
      2. Compose the three replacement sections.
      3. Merge into the existing profile.md (which we already backed up
         before the pause).
      4. Write the merged file.
      5. Skip steps 5 (scope) and 6 (scheduling) - this is a voice-only refresh.
    """
    if not PROFILE_PATH.exists():
        # Should not happen - the refresh-voice entry point checked - but
        # be defensive if profile.md got deleted between the pause and resume.
        print(f"ERROR: profile {PROFILE_PATH} disappeared between the pause and resume.")
        print(f"       Backup (if any): {PROFILE_BACKUP_PATH}")
        return 2

    info("")
    info("Refresh-voice resume: reviewing the fresh voice analysis...")
    priority = step_priority_rules(voice_data, non_interactive)
    banned = step_banned_phrases(voice_data, non_interactive)

    profile_data_for_voice = {
        "voice_patterns": voice_data.get("voice_patterns", ""),
        "high_priority": priority["high_priority"],
        "priority_keywords": priority["priority_keywords"],
        "noise_senders": priority["noise_senders"],
        "banned_phrases": banned["banned_phrases"],
        "keep_phrases": banned["keep_phrases"],
    }
    fresh_md = compose_voice_sections_only(profile_data_for_voice)

    existing_md = PROFILE_PATH.read_text(encoding="utf-8")
    merged_md = merge_voice_refresh(existing_md, fresh_md)

    ensure_profile_dir()
    PROFILE_PATH.write_text(merged_md, encoding="utf-8")
    good(f"Updated profile (voice / priority / banned sections only): {PROFILE_PATH}")
    good(f"Previous version was backed up to: {PROFILE_BACKUP_PATH}")

    # Clean up temp state + sent files. Leave the voice file for inspection.
    try:
        state_file.unlink()
        sent_path = Path(state.get("sent_path", ""))
        if sent_path.is_file():
            sent_path.unlink()
    except OSError:
        pass

    print()
    banner("Voice refresh complete")
    info("")
    info("Identity, scope, reply philosophy, and any other custom sections were")
    info("preserved. The Voice / Priority / Banned-phrases sections were rebuilt.")
    info(f"If you want to revert, restore from {PROFILE_BACKUP_PATH}.")
    info("")
    return 0


def run_full_wizard(workspace_dir: Path, non_interactive: bool) -> int:
    """Run steps 1-7. Pauses after step 2 if voice analysis runs."""
    banner("apple-mail-skills setup wizard")
    info("")
    info("This will produce two files:")
    info(f"  1. {PROFILE_PATH}")
    info(f"     (your 'brain' - voice rules, priority rules, signature)")
    info(f"  2. {workspace_dir / 'apple-mail-config.json'}")
    info(f"     (workspace ID + Apple Mail account name)")
    info("")
    info("It tries to auto-detect everything it can. Press Ctrl+C to bail out.")

    if handle_existing_profile(non_interactive) == "cancel":
        return 0

    identity = step_identity(workspace_dir, non_interactive)
    state_path = step_voice_analysis(identity, non_interactive)

    if state_path is not None:
        # Voice analysis was kicked off; exit and wait for Claude to resume.
        info("")
        info("Wizard exiting cleanly. Claude will resume it once voice analysis")
        info("is complete.")
        return 7  # sentinel exit code: "pause for voice analysis"

    # User skipped voice analysis - keep going with empty defaults.
    voice_data = {
        "voice_patterns": "",
        "high_priority_senders": [],
        "priority_keywords": [],
        "noise_senders": [],
        "banned_phrases": [],
        "keep_phrases": [],
        "signature": "",
    }
    priority = step_priority_rules(voice_data, non_interactive)
    banned = step_banned_phrases(voice_data, non_interactive)
    scope_ok = step_scope_confirmation(non_interactive)
    schedule_outcome = step_scheduling(identity["workspace_id"], workspace_dir, non_interactive)
    summary = step_write_files(
        identity=identity,
        voice_data=voice_data,
        priority=priority,
        banned=banned,
        workspace_dir=workspace_dir,
        scope_ok=scope_ok,
        schedule_outcome=schedule_outcome,
    )
    print_final_summary(summary)
    return 0


def run_schedule_only(workspace_dir: Path, non_interactive: bool) -> int:
    """Re-run just step 6 against an existing config."""
    cfg = workspace_dir / "apple-mail-config.json"
    if not cfg.is_file():
        print(f"ERROR: no apple-mail-config.json in {workspace_dir}.")
        print("       Run the full wizard first: python3 setup.py")
        return 2
    try:
        data = json.loads(cfg.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as e:
        print(f"ERROR: couldn't read {cfg}: {e}")
        return 2
    workspace_id = data.get("workspace_id")
    if not workspace_id:
        print(f"ERROR: {cfg} is missing 'workspace_id'.")
        return 2
    schedule_outcome = step_scheduling(workspace_id, workspace_dir, non_interactive)
    print()
    good(f"Scheduling outcome: {schedule_outcome}")
    return 0


# =========================================================================
# Refresh flows
# =========================================================================


def _require_existing_profile_or_die() -> int:
    """Return 0 if a profile exists, or 2 (after printing a friendly error) if not."""
    if PROFILE_PATH.exists():
        return 0
    print(f"ERROR: no existing profile at {PROFILE_PATH}.")
    print("       There's nothing to refresh yet.")
    print("       Run the full wizard first:  python3 setup.py")
    return 2


def run_refresh_voice(workspace_dir: Path, non_interactive: bool) -> int:
    """Re-run voice analysis only; splice fresh sections into the existing profile.

    Flow:
      1. Verify a profile exists; back it up to profile.md.bak.
      2. Read the saved profile so we have the account_name + workspace_id +
         identity to drive the voice step.
      3. Run step 2 (voice analysis). If it pauses for Claude, exit with code 7
         just like the full wizard; --resume-from-voice picks up from there.
      4. (If voice ran inline / was skipped) keep going - the resume path
         handles the merge.

    Most callers will hit the pause-and-resume branch in step 3. The actual
    splice into profile.md happens in run_resume_from_voice, which checks the
    state file's 'mode' field.
    """
    if _require_existing_profile_or_die() != 0:
        return 2

    banner("apple-mail-skills - refresh voice analysis")
    info("")
    info("This will re-run the voice-analysis pass and update the Voice /")
    info("Priority / Banned-phrases sections of your existing profile.")
    info("Everything else (identity, scope, reply philosophy) stays as-is.")
    info("")

    backup = backup_existing_profile()
    if backup:
        good(f"Backed up existing profile to {backup}")

    # Reconstruct identity from the saved profile so step_voice_analysis has
    # what it needs. The workspace_id comes from apple-mail-config.json if
    # present; otherwise from the directory heuristic.
    existing = parse_existing_profile(PROFILE_PATH)
    name = existing["identity"].get("name", "") or detect_name() or "User"
    account_name = existing["identity"].get("email_account_label", "")
    if not account_name:
        warn("Couldn't read your Apple Mail account label from the existing profile.")
        if applescript_available():
            accounts = list_accounts()
            if accounts:
                account_name = accounts[0]["name"]
                good(f"Falling back to first detected account: {account_name}")
        if not account_name:
            account_name = prompt_required(
                "What's the account label in Apple Mail > Settings > Accounts?"
            )

    workspace_id = detect_workspace_id(workspace_dir)
    sender_email = account_email(account_name) if applescript_available() else ""

    identity = {
        "name": name,
        "account_name": account_name,
        "sender_email": sender_email or "",
        "workspace_id": workspace_id,
        "signature": existing["identity"].get("signature", ""),
    }

    state_path = step_voice_analysis(identity, non_interactive)
    if state_path is None:
        # User skipped voice analysis - nothing to refresh. Don't overwrite
        # the existing profile.
        info("")
        warn("Voice analysis was skipped, so there's nothing to refresh.")
        warn(f"Your existing profile at {PROFILE_PATH} is unchanged.")
        return 0

    # Tag the state file so --resume-from-voice knows this is a refresh.
    try:
        state = json.loads(state_path.read_text(encoding="utf-8"))
        state["mode"] = "refresh-voice"
        state_path.write_text(json.dumps(state, indent=2), encoding="utf-8")
    except (OSError, json.JSONDecodeError):
        pass

    info("")
    info("(Refresh mode: when Claude resumes, the wizard will splice the new")
    info("voice / priority / banned-phrases sections into your existing")
    info("profile and leave the rest alone.)")
    return 7  # same sentinel as the full wizard's pause


def run_refresh_profile(workspace_dir: Path, non_interactive: bool) -> int:
    """Re-run the full wizard, pre-filling every prompt from the existing profile.

    Behaviorally similar to run_full_wizard, but the identity / priority /
    banned-phrases steps start with the user's existing answers as defaults
    rather than empty.
    """
    if _require_existing_profile_or_die() != 0:
        return 2

    banner("apple-mail-skills - refresh profile (pre-fill from existing)")
    info("")
    info("This re-runs the full wizard. Every question is pre-filled with the")
    info("answer from your existing profile - press Enter to keep, or type a")
    info("new value to change.")
    info("")

    backup = backup_existing_profile()
    if backup:
        good(f"Backed up existing profile to {backup}")

    existing = parse_existing_profile(PROFILE_PATH)

    # ---- Step 1: identity, with existing values as defaults ---------------
    step(1, "Who are you, and which Apple Mail account?")
    prev_name = existing["identity"].get("name", "")
    detected_name = prev_name or detect_name()
    if non_interactive:
        name = detected_name or "User"
        good(f"Name: {name}")
    else:
        name = prompt("I'll sign emails as", default=detected_name) or "User"

    # Account label: prefer existing; offer detected accounts as a hint.
    prev_account = existing["identity"].get("email_account_label", "")
    accounts: list[dict] = []
    if applescript_available():
        accounts = list_accounts()
    if accounts and not non_interactive:
        info("Detected Apple Mail accounts:")
        for i, a in enumerate(accounts, 1):
            label = a["name"] + (f" ({a['email']})" if a.get("email") else "")
            info(f"  {i}. {label}")
    if non_interactive:
        account_name = prev_account or (accounts[0]["name"] if accounts else "")
        good(f"Account: {account_name}")
    else:
        account_name = prompt("Apple Mail account label", default=prev_account) or prev_account

    sender_email = account_email(account_name) if applescript_available() else ""

    # Workspace ID
    prev_wid = detect_workspace_id(workspace_dir)
    if non_interactive:
        workspace_id = prev_wid
        good(f"Workspace ID: {workspace_id}")
    else:
        workspace_id = prompt(
            "Short workspace ID (used for per-workspace state folders)",
            default=prev_wid,
        )

    # Signature: prefer existing; offer to re-detect from file if missing.
    sig = existing["identity"].get("signature", "")
    if not sig:
        sig = detect_signature(account_name, non_interactive)
    if sig:
        good("Carrying forward your existing signature.")
    else:
        warn("No signature on file. Voice analysis (next) will try to mine it.")

    identity = {
        "name": name,
        "account_name": account_name,
        "sender_email": sender_email or "",
        "workspace_id": workspace_id,
        "signature": sig,
    }

    # ---- Step 2: voice analysis (same as full wizard) ---------------------
    state_path = step_voice_analysis(identity, non_interactive)
    if state_path is not None:
        # Tag the state so the resume path knows to do a full overwrite (the
        # backup is already made; the resume path's normal flow handles it).
        try:
            state = json.loads(state_path.read_text(encoding="utf-8"))
            state["mode"] = "refresh-profile"
            # Carry the existing answers forward so the resume path can pre-fill
            # priority + banned with them on top of whatever voice analysis adds.
            state["existing_priority"] = {
                "high_priority": existing["high_priority"],
                "priority_keywords": existing["priority_keywords"],
                "noise_senders": existing["noise_senders"],
            }
            state["existing_banned"] = {
                "banned_phrases": existing["banned_phrases"],
                "keep_phrases": existing["keep_phrases"],
            }
            state_path.write_text(json.dumps(state, indent=2), encoding="utf-8")
        except (OSError, json.JSONDecodeError):
            pass
        info("")
        info("Wizard exiting cleanly. Claude will resume it once voice analysis")
        info("is complete.")
        return 7

    # Voice analysis skipped - carry existing voice data forward as defaults.
    voice_data = {
        "voice_patterns": existing["voice_patterns"],
        "high_priority_senders": existing["high_priority"],
        "priority_keywords": existing["priority_keywords"],
        "noise_senders": existing["noise_senders"],
        "banned_phrases": existing["banned_phrases"],
        "keep_phrases": existing["keep_phrases"],
        "signature": sig,
    }
    priority = step_priority_rules(voice_data, non_interactive)
    banned = step_banned_phrases(voice_data, non_interactive)
    scope_ok = step_scope_confirmation(non_interactive)
    schedule_outcome = step_scheduling(identity["workspace_id"], workspace_dir, non_interactive)
    summary = step_write_files(
        identity=identity,
        voice_data=voice_data,
        priority=priority,
        banned=banned,
        workspace_dir=workspace_dir,
        scope_ok=scope_ok,
        schedule_outcome=schedule_outcome,
    )
    print_final_summary(summary)
    return 0


# =========================================================================
# Final summary
# =========================================================================


def print_final_summary(summary: dict) -> None:
    print()
    banner("Setup complete")
    info("")
    good(f"Profile (your 'brain'): {summary['profile_path']}")
    if summary.get("backup_path"):
        good(f"Backup of previous profile: {summary['backup_path']}")
    good(f"Workspace config:       {summary['config_path']}")
    info("")
    outcome = summary.get("schedule_outcome", "skip")
    if outcome == "cron":
        good("Morning triage scheduled via cron (check `crontab -l`).")
    elif outcome == "claude-task":
        good("Morning triage instructions printed above - run the /schedule command in Claude Code.")
    elif outcome == "cron-failed":
        warn("Cron install failed - see docs/scheduling.md to set it up by hand.")
    else:
        info("No routine scheduled. Run `python3 setup.py --schedule-routine` later to add one.")
    info("")
    info("Next: open a Claude Code session in this workspace and say something like")
    info("  'handle my inbox this morning'")
    info("Claude will read your profile + workspace config and triage your inbox.")
    info("")


# =========================================================================
# Entry point
# =========================================================================


def main() -> int:
    args = parse_args()
    workspace_dir = Path(args.workspace_dir).resolve() if args.workspace_dir else Path.cwd().resolve()

    if not workspace_dir.is_dir():
        print(f"ERROR: workspace directory does not exist: {workspace_dir}")
        return 2

    # Quick sanity check: macOS only.
    if sys.platform != "darwin":
        print("ERROR: apple-mail-skills only works on macOS (Apple Mail is Mac-only).")
        print(f"       Detected platform: {sys.platform}")
        return 2

    if args.resume_from_voice:
        return run_resume_from_voice(Path(args.resume_from_voice).resolve(), args.non_interactive)

    if args.schedule_routine:
        return run_schedule_only(workspace_dir, args.non_interactive)

    if args.refresh_voice:
        return run_refresh_voice(workspace_dir, args.non_interactive)

    if args.refresh_profile:
        return run_refresh_profile(workspace_dir, args.non_interactive)

    return run_full_wizard(workspace_dir, args.non_interactive)


if __name__ == "__main__":
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        print("\nCancelled.")
        sys.exit(130)
