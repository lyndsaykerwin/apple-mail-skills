"""
scheduling.py - optionally schedule the morning inbox triage.

Two paths:

  cron:
    - Edits the user's crontab via `crontab -l` / `crontab -`.
    - The job runs python3 against the inbox-triage skill and pipes output to
      a log file under ~/.claude/state/<workspace>/inbox-triage.log
    - Detection: look for the wizard's marker line in the existing crontab.
    - Pros: runs locally, no Claude Code session needed.
    - Cons: just runs the triage and logs - no drafting, no human-readable
      morning brief in chat.

  Claude Code scheduled task:
    - We do NOT auto-create this from Python because Claude Code's scheduled-
      task system is registered via tool calls in the parent session.
    - Instead we emit a one-line instruction the wizard prints, telling the
      parent Claude to set it up using the schedule skill.
    - Pros: full agent run with drafting, runs in a real Claude Code session.
    - Cons: requires Mac online + Claude Code available at the scheduled time.

The wizard hands the user a clear trade-off and they pick.
"""

import re
import subprocess
import sys
from pathlib import Path
from typing import Optional

CRON_MARKER = "# apple-mail-skills: inbox-triage (managed by setup.py)"


def parse_clock_time(answer: str) -> Optional[tuple[int, int, bool]]:
    """Parse '9:00 AM weekdays', '9am', '14:30', etc. -> (hour, minute, weekdays_only).

    Returns None if we can't parse. The caller can re-prompt with a clearer
    example. We only need hour/minute/weekday-or-daily - this is not a full
    cron expression parser.
    """
    a = answer.strip().lower()
    weekdays_only = bool(re.search(r"weekday", a))
    # strip weekday/weekend hints to make time parsing easier
    a = re.sub(r"(weekdays?|weekends?|only|every\s+day|daily)", "", a).strip()

    # 24-hour: '14:30', '9:00'
    m = re.match(r"^(\d{1,2}):(\d{2})\s*(am|pm)?\s*$", a)
    if m:
        hour = int(m.group(1))
        minute = int(m.group(2))
        meridian = m.group(3)
        if meridian == "pm" and hour < 12:
            hour += 12
        elif meridian == "am" and hour == 12:
            hour = 0
        if 0 <= hour <= 23 and 0 <= minute <= 59:
            return (hour, minute, weekdays_only)

    # '9am', '9 am', '9:30am'
    m = re.match(r"^(\d{1,2})(?::(\d{2}))?\s*(am|pm)\s*$", a)
    if m:
        hour = int(m.group(1))
        minute = int(m.group(2) or 0)
        meridian = m.group(3)
        if meridian == "pm" and hour < 12:
            hour += 12
        elif meridian == "am" and hour == 12:
            hour = 0
        if 0 <= hour <= 23 and 0 <= minute <= 59:
            return (hour, minute, weekdays_only)

    return None


def read_crontab() -> str:
    """Return current crontab text, or '' if none / command unavailable."""
    try:
        r = subprocess.run(["crontab", "-l"], capture_output=True, timeout=10)
    except (FileNotFoundError, subprocess.TimeoutExpired):
        return ""
    if r.returncode != 0:
        return ""
    return r.stdout.decode("utf-8", errors="replace")


def has_existing_cron_entry() -> bool:
    return CRON_MARKER in read_crontab()


def install_cron_entry(
    hour: int,
    minute: int,
    weekdays_only: bool,
    workspace_id: str,
    workspace_dir: Path,
    skills_root: Path,
) -> bool:
    """Add (or replace) the wizard's cron entry. Returns True on success."""
    triage_script = skills_root / "apple-mail-inbox-triage" / "scripts" / "inbox_triage.py"
    log_path = Path.home() / ".claude" / "state" / workspace_id / "inbox-triage.log"
    config_path = workspace_dir / "apple-mail-config.json"

    dow = "1-5" if weekdays_only else "*"
    py = sys.executable or "python3"

    # log_path's parent is created lazily by inbox-triage anyway, but make sure
    log_path.parent.mkdir(parents=True, exist_ok=True)

    cron_line = (
        f"{minute} {hour} * * {dow} "
        f"{py} {triage_script} --config {config_path} "
        f">> {log_path} 2>&1"
    )

    existing = read_crontab()
    lines = existing.splitlines()
    out: list[str] = []
    skip_next = False
    for line in lines:
        if line.strip() == CRON_MARKER:
            skip_next = True
            continue
        if skip_next:
            skip_next = False
            continue
        out.append(line)
    out.append(CRON_MARKER)
    out.append(cron_line)
    new_crontab = "\n".join(out).rstrip() + "\n"

    try:
        r = subprocess.run(
            ["crontab", "-"],
            input=new_crontab.encode("utf-8"),
            capture_output=True,
            timeout=10,
        )
    except (FileNotFoundError, subprocess.TimeoutExpired):
        return False
    return r.returncode == 0


def format_claude_schedule_instruction(
    hour: int,
    minute: int,
    weekdays_only: bool,
    workspace_dir: Path,
) -> str:
    """Return the instruction text the wizard should print for the user to hand
    to Claude Code's /schedule skill.

    We don't try to programmatically create a scheduled task from Python -
    that's a Claude-side tool call, and the user is likely running setup.py
    from a Claude Code session that can handle the follow-up.
    """
    when = f"{hour:02d}:{minute:02d}"
    days = "weekdays" if weekdays_only else "every day"
    return (
        f'In your Claude Code session, run:\n'
        f'    /schedule create "Morning inbox triage" '
        f'--cron "{minute} {hour} * * {"1-5" if weekdays_only else "*"}" '
        f'--prompt "cd {workspace_dir} && triage my inbox and draft replies"\n'
        f'(That runs at {when} {days} - it kicks off a full Claude Code agent run.)'
    )
