"""Temporary shim of strip_internal_fields so the tests can run before
Agent A finishes adding the real helper to every skill's scripts/common.py.

# TODO: replace with import from skills/<skill>/scripts/common.py once
# Agent A's stripped skills land. The canonical import will look like:
#     from skills.apple_mail_draft_reply.scripts.common import strip_internal_fields
"""


def strip_internal_fields(record):
    """Remove triage-internal fields before passing a record into any drafting context.

    Drops:
      - the literal key "priority" (the triage classification label)
      - any key starting with "_" (e.g., "_meta", "_profile", "_internal")

    Returns non-dict inputs unchanged so it is safe to call on strings, None,
    or lists without crashing the caller.
    """
    if not isinstance(record, dict):
        return record
    return {
        k: v for k, v in record.items()
        if k != "priority" and not k.startswith("_")
    }
